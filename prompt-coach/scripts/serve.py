#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""提示词教练台 · 本地 HTTP 服务
静态托管 <DIR> 下 coach.html / resources/*，PUT 写 <DIR>/data/*.json（写前自动备份 .bak-时间戳滚动留 3 份）。
用法：python3 serve.py [DIR] [PORT]
  DIR 默认 ~/forge-pages/prompt-coach；PORT 默认 8966，占用则顺延。仅本机 127.0.0.1。"""
import json
import os
import shutil
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

MIME = {
    ".html": "text/html; charset=utf-8", ".js": "application/javascript",
    ".css": "text/css", ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon",
}

MAX_PUT_BYTES = 5 * 1024 * 1024  # 单个数据文件上限


def _root() -> Path:
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).expanduser().resolve()
    return (Path.home() / "forge-pages" / "prompt-coach").resolve()


ROOT = _root()
DATA = ROOT / "data"


def _stamp() -> str:
    """毫秒级时间戳 YYYYMMDD-HHMMSS-mmm（同秒连续写不覆盖）"""
    t = time.time()
    return time.strftime("%Y%m%d-%H%M%S", time.localtime(t)) + f"-{int(t * 1000) % 1000:03d}"


def _backup(path: Path) -> None:
    """写前备份：data/<name>.json → data/<name>.json.bak-时间戳，同文件名滚动留 3 份"""
    if not path.exists():
        return
    ts = _stamp()
    while (path.parent / f"{path.name}.bak-{ts}").exists():
        time.sleep(0.001)
        ts = _stamp()
    shutil.copy2(path, path.parent / f"{path.name}.bak-{ts}")
    items = sorted(path.parent.glob(f"{path.name}.bak-*"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    for old in items[3:]:
        try:
            old.unlink()
        except OSError:
            pass


def _atomic_write(path: Path, data: bytes) -> None:
    """原子写：同目录临时文件 → os.replace 覆盖（不留半截 JSON）"""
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
    server_version = "PromptCoach/0.1"

    def log_message(self, fmt, *args):  # 静默访问日志
        pass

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
        """静态白名单：scripts/ 目录、隐藏文件、.bak- 残留一律 404"""
        parts = rel.split("/")
        if parts and parts[0] == "scripts":
            return True
        return any(part.startswith(".") or ".bak-" in part for part in parts)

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

    def do_GET(self):
        rel = unquote(self.path.lstrip("/").split("?")[0])
        if rel == "":
            rel = "coach.html"
        self._serve_static(rel)

    def do_HEAD(self):
        rel = unquote(self.path.lstrip("/").split("?")[0])
        if rel == "":
            rel = "coach.html"
        self._serve_static(rel, body=False)

    def _drain(self, n, cap=16 * 1024 * 1024):
        """超限请求先读掉 body（有上限），让客户端能收到 413 而不是 broken pipe"""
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
        ctype = (self.headers.get("Content-Type") or "").strip().lower()
        if not ctype.startswith("application/json"):
            self._err(400, "Content-Type 必须为 application/json")
            return
        if not rel.startswith("data/") or not rel.endswith(".json"):
            self._err(405, "仅允许 PUT data/*.json")
            return
        if ".." in Path(rel).parts:
            self._err(403, "越界路径")
            return
        p = (ROOT / rel).resolve()
        if ROOT not in p.parents:
            self._err(403, "越界路径")
            return
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length > MAX_PUT_BYTES:
            self._drain(length)
            self._err(413, f"单文件过大（上限 {MAX_PUT_BYTES // 1048576}MB）")
            return
        raw = self.rfile.read(length) if length else b""
        try:
            obj = json.loads(raw.decode("utf-8"))
        except Exception as e:
            self._err(400, f"JSON 校验失败：{e}")
            return
        if not isinstance(obj, (dict, list)):
            self._err(400, "顶层须为 JSON 对象或数组")
            return
        _backup(p)
        _atomic_write(p, raw)
        self._send_json(200, {"ok": True})

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "GET,PUT,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


def main():
    base = int(sys.argv[2]) if len(sys.argv) > 2 else 8966
    srv = None
    port = base
    while port < base + 20:
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            port += 1
    if srv is None:
        print(f"[Coach] 起航失败：端口 {base}–{base + 19} 均被占用。")
        sys.exit(1)
    print(f"[Coach] 教练台已起航 → http://127.0.0.1:{port}/coach.html", flush=True)
    print(f"[Coach] 数据目录 → {DATA}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[Coach] 收工。")


if __name__ == "__main__":
    main()
