#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dock 个人工作台（船坞）· 本地 HTTP 服务
静态托管 <DIR> 下 dock.html / modules/* / assets/*，PUT 写 <DIR>/data/*.json（写前自动备份 backup/）。
用法：python serve.py [DIR] [PORT] [HOST]
  DIR  默认 ~/dock；PORT 默认 8777，占用则顺延；HOST 默认 127.0.0.1 仅本机，局域网共享传 0.0.0.0。
  局域网共享建议设环境变量 DOCK_TOKEN=<令牌> 开启鉴权（浏览器访问 /login?token=<令牌> 一次后 cookie 自动放行）。"""
import io
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
import uuid
import zipfile
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

MIME = {
    ".html": "text/html; charset=utf-8", ".js": "application/javascript",
    ".css": "text/css", ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon",
}


def _root() -> Path:
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).expanduser().resolve()
    return (Path.home() / "dock").resolve()


ROOT = _root()
BACKUP = ROOT / "backup"
DATA = ROOT / "data"
# 工作台（workbench）是本服务的最小数据单元：一台 = data/workbenches/<key>.json（元信息）
# + data/workbenches/<key>/（该台各模块业务数据）。实例级的 dock.json / custom-themes.json /
# registry.json 只是索引与目录，跨台共享，所以备份、导出、导入都以「台」为颗粒度操作，
# 避免整目录覆盖时把别的台一起冲掉。
WORKBENCHES = DATA / "workbenches"
_KEY_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")
TOKEN = os.environ.get("DOCK_TOKEN", "")  # 空 = 不鉴权（仅本机/可信网）；设了 = 全请求须带 token

# 防护上限：本地服务也会被局域网访问，避免超大包/压缩炸弹打爆内存与磁盘
MAX_IMPORT_BYTES = int(os.environ.get("DOCK_MAX_IMPORT_MB", "200")) * 1024 * 1024
MAX_ZIP_ENTRIES = 5000
MAX_ZIP_TOTAL = int(os.environ.get("DOCK_MAX_UNZIP_MB", "1024")) * 1024 * 1024
MAX_PUT_BYTES = 5 * 1024 * 1024  # 单个模块数据文件上限


def _valid_key(key: str) -> bool:
    """工作台 key 合法性：[A-Za-z0-9._-]{1,64}，且不许是 . / ..（防越界）"""
    return (bool(key) and len(key) <= 64 and key not in (".", "..")
            and all(c in _KEY_CHARS for c in key))


def _stamp_ms() -> str:
    """毫秒级时间戳 YYYYMMDD-HHMMSS-mmm（同秒连续写不会互相覆盖）"""
    t = time.time()
    return time.strftime("%Y%m%d-%H%M%S", time.localtime(t)) + f"-{int(t * 1000) % 1000:03d}"


def _unit_of(path: Path) -> str:
    """判断文件属于哪个工作台：data/workbenches/<key>.json → key；data/workbenches/<key>/x.json → key；其余 → "" """
    try:
        rel = path.resolve().relative_to(WORKBENCHES.resolve())
    except Exception:
        return ""
    parts = rel.parts
    if not parts:
        return ""
    if len(parts) == 1:
        name = parts[0]
        return name[:-5] if name.endswith(".json") else name
    return parts[0]


def _prune_series(d: Path, name: str, keep: int = 3) -> None:
    """同目录下 <name>.* 只留最近 keep 份（按 mtime 倒序删旧），用于写前备份滚动"""
    items = sorted(d.glob(f"{name}.*"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in items[keep:]:
        try:
            old.unlink()
        except OSError:
            pass


def _backup(path: Path) -> None:
    """写前备份（按工作台分目录 + 毫秒时间戳 + 每个文件名滚动留 3 份）
    data/workbenches/<key>/... → backup/<key>/<文件名>.<YYYYMMDD-HHMMSS-mmm>
    其它（实例级文件）      → backup/_instance/<文件名>.<YYYYMMDD-HHMMSS-mmm>
    文件不存在则不备份（保持原语义）。"""
    if not path.exists():
        return
    unit = _unit_of(path) or "_instance"
    target = (BACKUP / unit) if unit else BACKUP
    target.mkdir(parents=True, exist_ok=True)
    ts = _stamp_ms()
    while (target / f"{path.name}.{ts}").exists():  # 同毫秒极端情况下顺延，保证不覆盖
        time.sleep(0.001)
        ts = _stamp_ms()
    shutil.copy2(path, target / f"{path.name}.{ts}")
    _prune_series(target, path.name, keep=3)



_LAN_CACHE = {"t": 0.0, "ip": ""}  # 局域网 IP 缓存（60 秒）


def _lan_ip() -> str:
    """探测本机局域网 IP（不实际发包；结果缓存 60 秒）"""
    now = time.time()
    if _LAN_CACHE["ip"] and now - _LAN_CACHE["t"] < 60:
        return _LAN_CACHE["ip"]
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    _LAN_CACHE["ip"] = ip
    _LAN_CACHE["t"] = now
    return ip


def _host_name(value: str) -> str:
    """取 Host 头里的主机名：去端口、去掉 [::1] 的方括号"""
    v = (value or "").strip()
    if not v:
        return ""
    if v.startswith("["):
        end = v.find("]")
        return v[1:end].lower() if end > 0 else ""
    if ":" in v:
        v = v.rsplit(":", 1)[0]
    return v.lower()


def _atomic_write(path: Path, data: bytes) -> None:
    """原子写：同目录临时文件 → os.replace 覆盖，异常时清理（不留半截 JSON）"""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f".{path.name}.tmp-{os.getpid()}-{threading.get_ident()}"
    try:
        tmp.write_bytes(data)
        os.replace(str(tmp), str(path))
    except Exception:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


class Handler(BaseHTTPRequestHandler):
    server_version = "Dock/0.1"

    def log_message(self, fmt, *args):  # 静默访问日志
        pass

    # ── 响应工具 ──
    def _send_bytes(self, code, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, code, obj):
        self._send_bytes(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"),
                         "application/json; charset=utf-8")

    def _err(self, code, msg):
        self._send_json(code, {"ok": False, "error": msg})

    # ── token 鉴权（未设 DOCK_TOKEN 放行；设了则 cookie/header/query 任一匹配） ──
    def _auth_ok(self) -> bool:
        if not TOKEN:
            return True
        jar = SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie") or "")
        except Exception:
            jar = SimpleCookie()
        morsel = jar.get("dock_auth")
        if morsel is not None and morsel.value == TOKEN:  # cookie 全等比较，防 abcd 命中 abc
            return True
        if self.headers.get("X-Dock-Token") == TOKEN:
            return True
        q = parse_qs(urlparse(self.path).query)
        if q.get("token", [""])[0] == TOKEN:
            return True
        return False

    # ── 写请求守卫（鉴权前）：Content-Type 白名单 + Host/Origin 必须本机，防跨站驱动与 DNS rebinding ──
    def _guard_write(self) -> bool:
        rel = unquote(self.path.lstrip("/").split("?")[0])
        ctype = (self.headers.get("Content-Type") or "").strip().lower()
        # import（curl --data-binary 默认表单类型）/ login 豁免类型检查
        if rel not in ("import", "login") and not ctype.startswith("application/json"):
            self._err(400, "Content-Type 必须为 application/json")
            return False
        allowed = {"127.0.0.1", "localhost", "::1", _lan_ip()}
        if _host_name(self.headers.get("Host")) not in allowed:
            self._err(403, "Host 不被允许")
            return False
        origin = self.headers.get("Origin")
        if origin is not None and (urlparse(origin).hostname or "").lower() not in allowed:
            self._err(403, "Origin 不被允许")
            return False
        return True

    # ── 统一文件响应：弱 ETag + Last-Modified + no-cache；命中 If-None-Match → 304 ──
    def _send_file(self, p: Path, body: bool = True):
        st = p.stat()
        etag = f'W/"{st.st_mtime_ns}-{st.st_size}"'
        not_modified = self.headers.get("If-None-Match") == etag
        self.send_response(304 if not_modified else 200)
        self.send_header("ETag", etag)
        self.send_header("Last-Modified", self.date_time_string(st.st_mtime))
        self.send_header("Cache-Control", "no-cache")
        if not not_modified:
            self.send_header("Content-Type", MIME.get(p.suffix, "application/octet-stream"))
            self.send_header("Content-Length", str(st.st_size))
        self.end_headers()
        if body and not not_modified:
            self.wfile.write(p.read_bytes())

    @staticmethod
    def _blocked(rel: str) -> bool:
        """静态白名单：备份/脚本目录、隐藏文件、.bak- 残留一律 404"""
        parts = rel.split("/")
        if parts and parts[0] in ("backup", "scripts"):
            return True
        return any(part.startswith(".") or ".bak-" in part for part in parts)

    # ── 静态文件（GET/HEAD 共用）──
    def _serve_static(self, rel: str, body: bool = True):
        if self._blocked(rel):
            self._err(404, "文件不存在")
            return
        p = (ROOT / rel).resolve()
        if ROOT not in p.parents and p != ROOT:  # 防目录穿越
            self._err(403, "越界路径")
            return
        if not p.is_file():
            self._err(404, "文件不存在")
            return
        self._send_file(p, body=body)

    # ── GET ──
    def do_GET(self):
        rel = unquote(self.path.lstrip("/").split("?")[0])
        if rel == "login":
            self._do_login(); return
        if not self._auth_ok():
            self._err(401, "未授权：请先访问 /login?token=<你的令牌>"); return
        if rel == "":
            rel = "dock.html"
        if rel == "export":
            self._do_export(); return
        if rel == "export-all":
            self._do_export_all(); return
        if rel == "backups":
            self._list_backups(); return
        self._serve_static(rel)

    # ── HEAD：与 GET 相同的状态与头，不写 body ──
    def do_HEAD(self):
        rel = unquote(self.path.lstrip("/").split("?")[0])
        if not self._auth_ok():
            self._err(401, "未授权：请先访问 /login?token=<你的令牌>"); return
        if rel == "":
            rel = "dock.html"
        if rel in ("login", "export", "export-all"):
            self._err(405, "HEAD 仅支持静态文件"); return
        self._serve_static(rel, body=False)

    # ── 登录：校验 token → Set-Cookie → 跳转工作台（页面 fetch 同源自动带 cookie） ──
    def _do_login(self):
        if not TOKEN:
            self.send_response(302)
            self.send_header("Location", "/dock.html")
            self.end_headers()
            return
        q = parse_qs(urlparse(self.path).query)
        if q.get("token", [""])[0] != TOKEN:
            self._err(401, "token 错误"); return
        self.send_response(302)
        self.send_header("Set-Cookie", f"dock_auth={TOKEN}; Path=/; SameSite=Lax")
        self.send_header("Location", "/dock.html")
        self.end_headers()

    # ── PUT（模块数据写回；写前备份）──
    def _drain(self, n, cap=16 * 1024 * 1024):
        """超限请求先把 body 读掉（有上限），让客户端能正常收到 413 而不是 broken pipe"""
        left = min(max(0, n), cap)
        try:
            while left > 0:
                chunk = self.rfile.read(min(65536, left))
                if not chunk:
                    break
                left -= len(chunk)
        except Exception:
            pass

    def do_PUT(self):
        rel = unquote(self.path.lstrip("/").split("?")[0])
        if not self._guard_write():
            return
        if not self._auth_ok():
            self._err(401, "未授权：请先访问 /login?token=<你的令牌>"); return
        if not rel.startswith("data/") or not rel.endswith(".json"):
            self._err(405, "仅允许 PUT data/*.json"); return
        if ".." in Path(rel).parts:
            # 先拦 .. 再做 resolve：否则 data/%2e%2e/x.json 会被解析成 ROOT/x.json 写出去
            self._err(403, "越界路径"); return
        p = (ROOT / rel).resolve()
        if ROOT not in p.parents:
            self._err(403, "越界路径"); return
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length > MAX_PUT_BYTES:
            self._drain(length)
            self._err(413, f"单文件过大（上限 {MAX_PUT_BYTES // 1048576}MB）"); return
        raw = self.rfile.read(length) if length else b""
        try:
            obj = json.loads(raw.decode("utf-8"))
        except Exception as e:
            self._err(400, f"JSON 校验失败：{e}"); return
        if not isinstance(obj, (dict, list)):
            self._err(400, "顶层须为 JSON 对象或数组"); return
        _backup(p)
        _atomic_write(p, raw)
        self._send_json(200, {"ok": True})

    # ── 导出：?workbench=<key> 单台导出；无参 → 保持原行为，打包整个 data/ ──
    def _send_zip(self, build, filename):
        """流式发 zip：先写临时文件（不占内存），再分块写出"""
        with tempfile.TemporaryFile() as tmp:
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
                build(zf)
            size = tmp.tell()
            tmp.seek(0)
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(size))
            self.end_headers()
            shutil.copyfileobj(tmp, self.wfile, 256 * 1024)

    def _do_export(self):
        q = parse_qs(urlparse(self.path).query)
        key = (q.get("workbench", [""])[0] or "").strip()
        if key:
            self._do_export_workbench(key); return
        data_dir = ROOT / "data"
        if not data_dir.is_dir():
            self._err(404, "data/ 目录不存在"); return

        def build(zf):
            for p in sorted(data_dir.rglob("*")):
                if not p.is_file():
                    continue
                rel = p.relative_to(ROOT)
                if any(".bak-" in part for part in rel.parts):
                    continue
                zf.write(p, rel.as_posix())

        ts = time.strftime("%Y%m%d-%H%M%S")
        self._send_zip(build, f"dock-data-{ts}.zip")

    # ── 单台导出：<key>.json + <key>/... +（可选）_theme.json ──
    def _do_export_workbench(self, key: str):
        if not _valid_key(key):
            self._err(400, "工作台 key 不合法（仅允许字母数字 . _ -，最长 64）"); return
        meta_p = WORKBENCHES / f"{key}.json"
        dir_p = WORKBENCHES / key
        if not meta_p.is_file() and not dir_p.is_dir():
            self._err(404, "未找到该工作台"); return
        meta = {}
        if meta_p.is_file():
            try:
                meta = json.loads(meta_p.read_text("utf-8"))
            except Exception:
                meta = {}
        if not isinstance(meta, dict):
            meta = {}
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            if meta_p.is_file():
                zf.write(meta_p, f"{key}.json")
            if dir_p.is_dir():
                for p in sorted(dir_p.rglob("*")):
                    if not p.is_file():
                        continue
                    rel = p.relative_to(dir_p)
                    if any(".bak-" in part for part in rel.parts):
                        continue
                    zf.write(p, f"{key}/{rel.as_posix()}")
            # 主题随台走：meta.theme 命中实例级 custom-themes.json 才带上（否则只带 key 无意义）
            tkey = meta.get("theme")
            if isinstance(tkey, str) and tkey:
                themes = {}
                themes_p = DATA / "custom-themes.json"
                if themes_p.is_file():
                    try:
                        themes = json.loads(themes_p.read_text("utf-8"))
                    except Exception:
                        themes = {}
                if isinstance(themes, dict) and tkey in themes:
                    zf.writestr("_theme.json", json.dumps(
                        {"key": tkey, "value": themes[tkey]}, ensure_ascii=False))
        body = buf.getvalue()
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", f'attachment; filename="dock-{key[:8]}.zip"')
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # ── 整目录打包：跨设备迁移（壳 + 模块 + 资产 + 数据 + 服务脚本） ──
    def _do_export_all(self):
        def build(zf):
            for p in sorted(ROOT.rglob("*")):
                if not p.is_file():
                    continue
                rel = p.relative_to(ROOT)
                parts = rel.parts
                if parts[0] == "backup":
                    continue
                if any(".bak-" in part for part in parts):
                    continue
                zf.write(p, rel.as_posix())
            # 服务脚本随包走：DIR 内不存第二份，导出时从当前运行的 serve.py 读入，
            # 这样「解压即跑」，且升级后不会有两份代码漂移
            if not (ROOT / "scripts" / "serve.py").is_file():
                src = Path(__file__).resolve()
                if src.is_file():
                    zf.write(src, "scripts/serve.py")

        ts = time.strftime("%Y%m%d-%H%M%S")
        self._send_zip(build, f"workdock-{ts}.zip")

    # ── 备份列表：backup/ 下最近 60 个文件（时间倒序），供壳的「备份与恢复」弹框 ──
    def _list_backups(self):
        items = []
        if BACKUP.is_dir():
            for p in BACKUP.rglob("*"):
                if not p.is_file():
                    continue
                st = p.stat()
                items.append({
                    "path": p.relative_to(BACKUP).as_posix(),
                    "size": st.st_size,
                    "mtime": int(st.st_mtime),
                })
        items.sort(key=lambda x: x["mtime"], reverse=True)
        self._send_json(200, {"backups": items[:60]})

    # ── 恢复单个备份文件：backup/<unit>/<name>.json.<ts> → data/workbenches/<unit>/<name>.json ──
    def _do_restore(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            rel = str(json.loads(raw.decode("utf-8")).get("path") or "")
        except Exception as e:
            self._err(400, f"JSON 校验失败：{e}"); return
        if not rel or ".." in Path(rel).parts:
            self._err(400, "非法备份路径"); return
        src = (BACKUP / rel).resolve()
        if BACKUP not in src.parents or not src.is_file():
            self._err(404, "备份不存在"); return
        parts = Path(rel).parts
        name = parts[-1]
        if ".json." not in name:
            self._err(400, "无法识别的备份文件"); return
        target_name = name.split(".json.")[0] + ".json"
        if len(parts) == 1:
            target = (ROOT / "data" / target_name).resolve()
        else:
            target = (ROOT / "data" / "workbenches" / parts[0] / target_name).resolve()
        if ROOT not in target.parents:
            self._err(403, "越界路径"); return
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            _backup(target)  # 恢复前也备份当前版本，避免二次误操作无退路
        shutil.copy2(src, target)
        self._send_json(200, {"ok": True, "restored": target.relative_to(ROOT).as_posix()})

    # ── 导入：整包（含 data/ 条目，行为不变）或单台包（根上有 <key>.json / <key>/）──
    def do_POST(self):
        rel = unquote(self.path.lstrip("/").split("?")[0])
        if not self._guard_write():
            return
        if not self._auth_ok():
            self._err(401, "未授权：请先访问 /login?token=<你的令牌>"); return
        if rel == "restore":
            self._do_restore(); return
        if rel != "import":
            self._err(405, "仅允许 POST /import、/restore"); return
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length > MAX_IMPORT_BYTES:
            self._drain(length)
            self._err(413, f"导入包过大（上限 {MAX_IMPORT_BYTES // 1048576}MB）"); return
        raw = self.rfile.read(length) if length else b""
        if not raw:
            self._err(400, "空请求体"); return
        try:
            zf = zipfile.ZipFile(io.BytesIO(raw))
        except Exception as e:
            self._err(400, f"ZIP 解析失败：{e}"); return
        names = zf.namelist()
        if len(names) > MAX_ZIP_ENTRIES:
            zf.close(); self._err(400, f"包内文件过多（上限 {MAX_ZIP_ENTRIES} 个）"); return
        total = sum(max(0, int(i.file_size)) for i in zf.infolist())
        if total > MAX_ZIP_TOTAL:
            zf.close(); self._err(400, f"解压后体积过大（上限 {MAX_ZIP_TOTAL // 1048576}MB）"); return
        data_entries = [n for n in names if n.startswith("data/") and not n.endswith("/")]
        if data_entries:
            self._import_full(zf, data_entries)  # legacy：整包覆盖 data/，语义保持不变
        else:
            self._import_workbench(zf, names)

    # ── legacy 整包导入：上传 zip 还原 data/（还原前整体备份）──
    def _import_full(self, zf, data_entries):
        # 备份现有 data/ 整目录（滚动上限 3 份）
        data_dir = ROOT / "data"
        BACKUP.mkdir(parents=True, exist_ok=True)
        if data_dir.is_dir():
            ts = time.strftime("%Y%m%d-%H%M%S")
            shutil.move(str(data_dir), str(BACKUP / f"data.{ts}"))
            self._prune_backups()
        # 解压还原（防 zip 路径穿越）
        data_dir.mkdir(parents=True, exist_ok=True)
        count = 0
        for n in data_entries:
            relp = n[len("data/"):]
            if ".." in relp.split("/") or relp.startswith("/"):
                continue
            dest = (data_dir / relp).resolve()
            if data_dir.resolve() not in dest.parents and dest != data_dir.resolve():
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            _atomic_write(dest, zf.read(n))
            count += 1
        zf.close()
        self._send_json(200, {"ok": True, "restored": count})

    # ── 单台导入：_do_export_workbench 产出的包，冲突必须显式选择 replace/new ──
    def _import_workbench(self, zf, names):
        q = parse_qs(urlparse(self.path).query)
        conflict = (q.get("conflict", [""])[0] or "").strip().lower()
        if conflict not in ("", "replace", "new"):
            zf.close()
            self._err(400, "conflict 仅支持 replace（覆盖同名台）或 new（另存为新台）"); return
        files = [n for n in names if not n.endswith("/")]
        # 从根条目推断台 key：k1.json → k1；k1/todo.json → k1（_theme.json 是附带主题，不算台）
        keys = []
        for n in files:
            head = n.split("/", 1)[0]
            if head == "_theme.json":
                continue
            if "/" in n:
                k = head
            elif head.endswith(".json"):
                k = head[:-5]
            else:
                continue
            if k not in keys:
                keys.append(k)
        if not keys:
            zf.close()
            self._err(400, "ZIP 内未找到 data/ 结构，也没有可识别的工作台"); return
        if len(keys) > 1:
            zf.close()
            self._err(400, "一次只能导入一个工作台"); return
        key = keys[0]
        if not _valid_key(key):
            zf.close()
            self._err(400, f"工作台 key 不合法：{key}"); return
        # 元信息（可缺：只有目录没有 meta 也允许，name 用空）
        meta = {}
        if f"{key}.json" in names:
            try:
                meta = json.loads(zf.read(f"{key}.json").decode("utf-8"))
            except Exception:
                meta = {}
        if not isinstance(meta, dict):
            meta = {}
        meta_name = meta.get("name") if isinstance(meta.get("name"), str) else ""
        exists = (WORKBENCHES / f"{key}.json").exists() or (WORKBENCHES / key).is_dir()
        if exists and not conflict:
            # 静默覆盖会让用户丢掉整台数据，必须让调用方显式选：不做任何写入直接 409
            zf.close()
            self._send_json(409, {"ok": False, "conflict": True, "key": key,
                                  "name": meta_name or "",
                                  "error": "同名工作台已存在，请选择覆盖(replace)或作为新台(new)导入"})
            return
        final_key = key
        if exists:
            if conflict == "replace":
                self._move_unit_to_preimport(key)  # 整体挪进 backup/<key>/preimport.<ts>/
            else:  # new：换 key 并存，原台不动
                final_key = uuid.uuid4().hex
                while (WORKBENCHES / f"{final_key}.json").exists() or (WORKBENCHES / final_key).is_dir():
                    final_key = uuid.uuid4().hex
        WORKBENCHES.mkdir(parents=True, exist_ok=True)
        count = 0
        for n in files:
            if n == "_theme.json":
                continue  # 主题单独合并，不落盘
            if n == f"{key}.json":
                dest = WORKBENCHES / f"{final_key}.json"
            elif n.startswith(f"{key}/"):
                relp = n[len(key) + 1:]
                if "\\" in relp or relp.startswith("/") or ".." in relp.split("/"):
                    continue  # 防 zip 路径穿越（绝对路径/反斜杠/上跳一律丢弃）
                dest = WORKBENCHES / final_key / relp
                base = (WORKBENCHES / final_key).resolve()
                if base not in dest.resolve().parents:
                    continue
            else:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            _atomic_write(dest, zf.read(n))
            count += 1
        # 主题合并：只在实例里没有同 key 主题时才并入，绝不覆盖用户已有主题
        theme_added = theme_skipped = False
        if "_theme.json" in names:
            try:
                t = json.loads(zf.read("_theme.json").decode("utf-8"))
            except Exception:
                t = {}
            tkey = t.get("key") if isinstance(t, dict) else ""
            tval = t.get("value") if isinstance(t, dict) else None
            if isinstance(tkey, str) and tkey and tval is not None:
                themes_p = DATA / "custom-themes.json"
                themes = {}
                if themes_p.is_file():
                    try:
                        themes = json.loads(themes_p.read_text("utf-8"))
                    except Exception:
                        themes = {}
                if not isinstance(themes, dict):
                    themes = {}
                if tkey in themes:
                    theme_skipped = True
                else:
                    themes[tkey] = tval
                    themes_p.parent.mkdir(parents=True, exist_ok=True)
                    _atomic_write(themes_p, json.dumps(
                        themes, ensure_ascii=False, indent=2).encode("utf-8"))
                    theme_added = True
        # 索引更新：只增/改本台那一行，绝不改 active_workbench、绝不动其它行
        self._update_dock_index(final_key, meta_name or "导入的工作台")
        zf.close()
        # registry 校验（只提示，不改数据）：meta.installed 里实例模块目录没有的项
        missing = []
        reg_p = DATA / "registry.json"
        reg_keys = set()
        if reg_p.is_file():
            try:
                reg = json.loads(reg_p.read_text("utf-8"))
                if isinstance(reg, dict):
                    reg_keys = set(reg.keys())
            except Exception:
                reg_keys = set()
        if reg_keys:
            installed = meta.get("installed") or []
            if isinstance(installed, list):
                missing = [m for m in installed if isinstance(m, str) and m not in reg_keys]
        self._send_json(200, {"ok": True, "key": final_key, "restored": count,
                              "theme_added": theme_added, "theme_skipped": theme_skipped,
                              "missing": missing})

    def _update_dock_index(self, key: str, name: str):
        """data/dock.json 的 workbenches 里补/改本台一行，其它字段原样保留"""
        dock_p = DATA / "dock.json"
        dock = {}
        if dock_p.is_file():
            try:
                dock = json.loads(dock_p.read_text("utf-8"))
            except Exception:
                dock = {}
        if not isinstance(dock, dict):
            dock = {}
        rows = dock.get("workbenches")
        if not isinstance(rows, list):
            rows = []
            dock["workbenches"] = rows
        hit = None
        for row in rows:
            if isinstance(row, dict) and row.get("key") == key:
                hit = row
                break
        if hit is None:
            rows.append({"key": key, "name": name})
        else:
            hit["name"] = name
        dock_p.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write(dock_p, json.dumps(dock, ensure_ascii=False, indent=2).encode("utf-8"))

    def _move_unit_to_preimport(self, key: str):
        """覆盖导入前把整台（meta + 目录）挪到 backup/<key>/preimport.<ts>/，只留最近 3 份"""
        d = BACKUP / key
        d.mkdir(parents=True, exist_ok=True)
        ts = _stamp_ms()
        while (d / f"preimport.{ts}").exists():
            time.sleep(0.001)
            ts = _stamp_ms()
        dest = d / f"preimport.{ts}"
        dest.mkdir(parents=True, exist_ok=True)
        meta_p = WORKBENCHES / f"{key}.json"
        if meta_p.exists():
            shutil.move(str(meta_p), str(dest / meta_p.name))
        src_dir = WORKBENCHES / key
        if src_dir.is_dir():
            shutil.move(str(src_dir), str(dest / key))
        olds = sorted((p for p in d.glob("preimport.*") if p.is_dir()),
                      key=lambda p: p.stat().st_mtime, reverse=True)
        for old in olds[3:]:
            shutil.rmtree(old, ignore_errors=True)

    def _prune_backups(self):
        """backup/ 下 data.<ts> 目录只留最近 3 份"""
        items = sorted(BACKUP.glob("data.*"), key=lambda p: p.stat().st_mtime)
        for old in items[:-3]:
            shutil.rmtree(old, ignore_errors=True)

    # ── 其余方法 ──
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "GET,PUT,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


def main():
    base = int(sys.argv[2]) if len(sys.argv) > 2 else 8777
    host = sys.argv[3] if len(sys.argv) > 3 else "127.0.0.1"
    srv = None
    port = base
    while port < base + 20:
        try:
            srv = ThreadingHTTPServer((host, port), Handler)
            break
        except OSError:
            port += 1
    if srv is None:
        print(f"[Dock] 起航失败：端口 {base}–{base + 19} 均被占用。")
        sys.exit(1)
    print(f"[Dock] 船坞已起航 → http://127.0.0.1:{port}/dock.html", flush=True)
    if host not in ("127.0.0.1", "localhost"):
        lan = _lan_ip()
        if TOKEN:
            print(f"[Dock] 局域网访问 → http://{lan}:{port}/login?token=<你的令牌>（已开启鉴权）", flush=True)
        else:
            print(f"[Dock] 局域网访问 → http://{lan}:{port}/dock.html（⚠ 未设 DOCK_TOKEN，局域网内均可读写）", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[Dock] 靠岸。")


if __name__ == "__main__":
    main()
