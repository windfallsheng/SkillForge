#!/usr/bin/env python3
# memory-keeper 查看器：静态托管数据目录 + /api/list 列举 warm/cold。
# 用法：python3 scripts/serve.py <DIR> <PORT>   （DIR 默认 ~/.skill-forge/memory，PORT 默认 8766 顺延）
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

SCRIPT_DIR = Path(__file__).resolve().parent
VIEWER = SCRIPT_DIR.parent / "resources" / "memory-viewer.html"

CTYPES = {".html": "text/html; charset=utf-8", ".json": "application/json; charset=utf-8",
          ".md": "text/markdown; charset=utf-8", ".txt": "text/plain; charset=utf-8"}


def pick_port(port):
    while True:
        try:
            ThreadingHTTPServer(("127.0.0.1", port), BaseHTTPRequestHandler).server_close()
            return port
        except OSError:
            port += 1


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    data_dir = Path(args[0]).expanduser() if len(args) > 0 else Path.home() / ".skill-forge" / "memory"
    port = int(args[1]) if len(args) > 1 else 8766
    port = pick_port(port)

    class H(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _err(self, code, msg):
            self._send(code, msg.encode("utf-8"), "text/plain; charset=utf-8")

        def do_GET(self):
            rel = unquote(self.path.lstrip("/").split("?")[0])
            if rel in ("", "index.html", "memory-viewer.html"):
                self._send(200, VIEWER.read_bytes(), CTYPES[".html"])
                return
            if rel == "api/list":
                self._serve_list()
                return
            # 其余路径一律落在数据目录下（防穿越）
            p = (data_dir / rel).resolve()
            root = data_dir.resolve()
            if root not in p.parents and p != root:
                self._err(403, "forbidden"); return
            if not p.is_file():
                self._err(404, "not found"); return
            self._send(200, p.read_bytes(), CTYPES.get(p.suffix.lower(), "application/octet-stream"))

        def _serve_list(self):
            def names(sub):
                d = data_dir / sub
                if not d.is_dir():
                    return []
                return sorted([p.name for p in d.iterdir() if p.is_file() and p.suffix == ".json"])
            body = json.dumps({"warm": names("warm"), "cold": names("cold")}, ensure_ascii=False).encode("utf-8")
            self._send(200, body, CTYPES[".json"])

        def log_message(self, fmt, *args):
            pass  # 静默

    print(f"memory-keeper 查看器 → http://127.0.0.1:{port}/memory-viewer.html  （数据目录 {data_dir}）")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    main()
