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
import time
import zipfile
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
TOKEN = os.environ.get("DOCK_TOKEN", "")  # 空 = 不鉴权（仅本机/可信网）；设了 = 全请求须带 token


def _lan_ip() -> str:
    """探测本机局域网 IP（不实际发包）"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def _backup(path: Path) -> None:
    """写前备份：backup/<name>.<YYYYMMDD-HHMMSS>"""
    if not path.exists():
        return
    BACKUP.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(path, BACKUP / f"{path.name}.{ts}")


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
        if f"dock_auth={TOKEN}" in (self.headers.get("Cookie") or ""):
            return True
        if self.headers.get("X-Dock-Token") == TOKEN:
            return True
        q = parse_qs(urlparse(self.path).query)
        if q.get("token", [""])[0] == TOKEN:
            return True
        return False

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
        p = (ROOT / rel).resolve()
        if ROOT not in p.parents and p != ROOT:  # 防目录穿越
            self._err(403, "越界路径"); return
        if not p.is_file():
            self._err(404, "文件不存在"); return
        self._send_bytes(200, p.read_bytes(), MIME.get(p.suffix, "application/octet-stream"))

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
    def do_PUT(self):
        rel = unquote(self.path.lstrip("/").split("?")[0])
        if not self._auth_ok():
            self._err(401, "未授权：请先访问 /login?token=<你的令牌>"); return
        if not rel.startswith("data/") or not rel.endswith(".json"):
            self._err(405, "仅允许 PUT data/*.json"); return
        p = (ROOT / rel).resolve()
        if ROOT not in p.parents:
            self._err(403, "越界路径"); return
        length = int(self.headers.get("Content-Length", 0) or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            json.loads(raw.decode("utf-8"))
        except Exception as e:
            self._err(400, f"JSON 校验失败：{e}"); return
        _backup(p)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw)
        self._send_json(200, {"ok": True})

    # ── 导出：打包 data/ 为 zip 下载 ──
    def _do_export(self):
        data_dir = ROOT / "data"
        if not data_dir.is_dir():
            self._err(404, "data/ 目录不存在"); return
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(data_dir.rglob("*")):
                if not p.is_file():
                    continue
                rel = p.relative_to(ROOT)
                if any(".bak-" in part for part in rel.parts):
                    continue
                zf.write(p, rel.as_posix())
        body = buf.getvalue()
        ts = time.strftime("%Y%m%d-%H%M%S")
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", f'attachment; filename="dock-data-{ts}.zip"')
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # ── 整目录打包：跨设备迁移（壳 + 模块 + 资产 + 数据 + 服务脚本） ──
    def _do_export_all(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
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
        body = buf.getvalue()
        ts = time.strftime("%Y%m%d-%H%M%S")
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", f'attachment; filename="workdock-{ts}.zip"')
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # ── 导入：上传 zip 还原 data/（还原前整体备份）──
    def do_POST(self):
        rel = unquote(self.path.lstrip("/").split("?")[0])
        if not self._auth_ok():
            self._err(401, "未授权：请先访问 /login?token=<你的令牌>"); return
        if rel != "import":
            self._err(405, "仅允许 POST /import"); return
        length = int(self.headers.get("Content-Length", 0) or 0)
        raw = self.rfile.read(length) if length else b""
        if not raw:
            self._err(400, "空请求体"); return
        try:
            zf = zipfile.ZipFile(io.BytesIO(raw))
        except Exception as e:
            self._err(400, f"ZIP 解析失败：{e}"); return
        names = zf.namelist()
        data_entries = [n for n in names if n.startswith("data/") and not n.endswith("/")]
        if not data_entries:
            self._err(400, "ZIP 内未找到 data/ 结构"); return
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
            dest.write_bytes(zf.read(n))
            count += 1
        zf.close()
        self._send_json(200, {"ok": True, "restored": count})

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
