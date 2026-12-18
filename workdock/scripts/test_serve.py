# -*- coding: utf-8 -*-
"""船坞服务端最小回归（标准库 unittest，零依赖）

用法：python3 scripts/test_serve.py
覆盖：写入/越界、写守卫、鉴权 cookie、ETag、静态白名单、
      单台导出、整包导出含 serve.py、导入 409/replace/new、备份滚动、导入体积上限。
"""
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVE = HERE / "serve.py"


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def call(port, path, method="GET", obj=None, headers=None, raw=None):
    h = dict(headers or {})
    data = raw
    if obj is not None:
        data = json.dumps(obj).encode()
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method, data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            body = r.read()
            try:
                return r.status, json.loads(body.decode() or "{}"), dict(r.headers), body
            except Exception:
                return r.status, {}, dict(r.headers), body
    except urllib.error.HTTPError as e:
        body = e.read()
        try:
            return e.code, json.loads(body.decode() or "{}"), dict(e.headers), body
        except Exception:
            return e.code, {}, dict(e.headers), body


def seed(root: Path):
    (root / "data/workbenches/k1").mkdir(parents=True)
    (root / "data/workbenches/k2").mkdir(parents=True)
    (root / "modules").mkdir()
    (root / "assets").mkdir()
    (root / "dock.html").write_text('<meta name="sf-template" content="dock@10">')
    (root / "data/dock.json").write_text(json.dumps({"workbenches": [{"key": "k1", "name": "A"}, {"key": "k2", "name": "B"}], "active_workbench": "k1"}))
    (root / "data/workbenches/k1.json").write_text(json.dumps({"name": "A", "theme": "gold"}))
    (root / "data/workbenches/k2.json").write_text(json.dumps({"name": "B", "theme": "mint"}))
    (root / "data/workbenches/k1/todo.json").write_text(json.dumps({"items": ["a"]}))
    (root / "data/workbenches/k2/todo.json").write_text(json.dumps({"items": ["b"]}))
    (root / "data/custom-themes.json").write_text("{}")


class Base(unittest.TestCase):
    env_extra = {}

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="dock-test-")
        self.root = Path(self.tmp) / "inst"
        seed(self.root)
        self.port = free_port()
        env = {**os.environ, **self.env_extra}
        env.pop("DOCK_TOKEN", None)
        if "DOCK_TOKEN" in self.env_extra:
            env["DOCK_TOKEN"] = self.env_extra["DOCK_TOKEN"]
        self.proc = subprocess.Popen([sys.executable, str(SERVE), str(self.root), str(self.port), "127.0.0.1"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        for _ in range(50):
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)

    def tearDown(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        shutil.rmtree(self.tmp, ignore_errors=True)


class NoToken(Base):
    def test_put_ok_and_readback(self):
        s, j, _, _ = call(self.port, "/data/workbenches/k1/todo.json", "PUT", {"items": ["a", "c"]})
        self.assertEqual(s, 200)
        self.assertTrue(j.get("ok"))
        self.assertEqual(json.loads((self.root / "data/workbenches/k1/todo.json").read_text())["items"], ["a", "c"])

    def test_put_traversal_blocked(self):
        s, _, _, _ = call(self.port, "/data/%2e%2e/data2.json", "PUT", {"x": 1})
        self.assertEqual(s, 403)
        self.assertFalse((self.root / "data2.json").exists())

    def test_put_wrong_prefix(self):
        s, _, _, _ = call(self.port, "/scripts/serve.py", "PUT", {"x": 1})
        self.assertEqual(s, 405)

    def test_put_scalar_rejected(self):
        s, _, _, _ = call(self.port, "/data/workbenches/k1/todo.json", "PUT", raw=b'"just a string"',
                          headers={"Content-Type": "application/json"})
        self.assertEqual(s, 400)

    def test_guard(self):
        s1, _, _, _ = call(self.port, "/data/workbenches/k1/todo.json", "PUT", {"x": 1}, {"Content-Type": "text/plain"})
        s2, _, _, _ = call(self.port, "/data/workbenches/k1/todo.json", "PUT", {"x": 1}, {"Origin": "http://evil.com"})
        s3, _, _, _ = call(self.port, "/data/workbenches/k1/todo.json", "PUT", {"x": 1}, {"Host": "evil.com"})
        self.assertEqual((s1, s2, s3), (400, 403, 403))

    def test_etag_304(self):
        s, _, hd, _ = call(self.port, "/dock.html")
        self.assertEqual(s, 200)
        s2, _, _, _ = call(self.port, "/dock.html", headers={"If-None-Match": hd.get("ETag", "")})
        self.assertEqual(s2, 304)

    def test_static_whitelist(self):
        self.assertEqual(call(self.port, "/scripts/serve.py")[0], 404)
        self.assertEqual(call(self.port, "/backup/x.json")[0], 404)

    def test_export_workbench(self):
        s, _, _, body = call(self.port, "/export?workbench=k1")
        self.assertEqual(s, 200)
        names = zipfile.ZipFile(io.BytesIO(body)).namelist()
        self.assertIn("k1.json", names)
        self.assertIn("k1/todo.json", names)
        self.assertFalse(any("k2" in n for n in names))

    def test_export_all_includes_serve(self):
        s, _, _, body = call(self.port, "/export-all")
        self.assertEqual(s, 200)
        names = zipfile.ZipFile(io.BytesIO(body)).namelist()
        self.assertIn("scripts/serve.py", names)

    def _zip_one(self, key="k1", items=("imported",)):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr(f"{key}.json", json.dumps({"name": "导入台"}))
            z.writestr(f"{key}/todo.json", json.dumps({"items": list(items)}))
        return buf.getvalue()

    def test_import_conflict_and_new(self):
        raw = self._zip_one()
        s, j, _, _ = call(self.port, "/import", "POST", raw=raw, headers={"Content-Type": "application/zip"})
        self.assertEqual(s, 409)
        self.assertTrue(j.get("conflict"))
        self.assertEqual(json.loads((self.root / "data/workbenches/k1/todo.json").read_text())["items"], ["a"])
        s2, j2, _, _ = call(self.port, "/import?conflict=new", "POST", raw=raw, headers={"Content-Type": "application/zip"})
        self.assertEqual(s2, 200)
        self.assertTrue(j2.get("ok"))
        self.assertNotEqual(j2.get("key"), "k1")
        s3, _, _, _ = call(self.port, "/import?conflict=replace", "POST", raw=raw, headers={"Content-Type": "application/zip"})
        self.assertEqual(s3, 200)
        self.assertEqual(json.loads((self.root / "data/workbenches/k1/todo.json").read_text())["items"], ["imported"])

    def test_backup_rolling(self):
        for i in range(4):
            call(self.port, "/data/workbenches/k1/todo.json", "PUT", {"items": [f"v{i}"]})
            time.sleep(0.01)
        files = list((self.root / "backup/k1").glob("todo.json.*"))
        self.assertTrue(0 < len(files) <= 3, f"备份数 {len(files)}")

    def test_instance_backup_dir(self):
        call(self.port, "/data/dock.json", "PUT", {"workbenches": [], "active_workbench": ""})
        self.assertTrue(list((self.root / "backup/_instance").glob("dock.json.*")))

    def test_restore_instance(self):
        # W1 回归：backup/_instance/dock.json.<ts> 必须恢复到 data/dock.json
        # （旧逻辑误落到 data/workbenches/_instance/dock.json，页面读不到，恢复静默无效）
        call(self.port, "/data/dock.json", "PUT", {"workbenches": [{"key": "k1", "name": "A"}], "active_workbench": "k1"})
        time.sleep(0.01)
        backups = sorted((self.root / "backup/_instance").glob("dock.json.*"))
        self.assertTrue(backups, "应有实例级备份")
        s, j, _, _ = call(self.port, "/restore", "POST", {"path": f"_instance/{backups[0].name}"})
        self.assertEqual(s, 200)
        self.assertEqual(j.get("restored"), "data/dock.json")
        self.assertFalse((self.root / "data/workbenches/_instance").exists(), "不得产生 workbenches/_instance")
        restored = json.loads((self.root / "data/dock.json").read_text())
        self.assertEqual(len(restored.get("workbenches", [])), 2, "恢复出的是种子期双台原值")


class WithToken(Base):
    env_extra = {"DOCK_TOKEN": "t1"}

    def test_auth(self):
        self.assertEqual(call(self.port, "/data/dock.json")[0], 401)
        self.assertEqual(call(self.port, "/data/dock.json", headers={"Cookie": "dock_auth=t1"})[0], 200)
        self.assertEqual(call(self.port, "/data/dock.json", headers={"Cookie": "dock_auth=t11"})[0], 401)
        self.assertEqual(call(self.port, "/data/dock.json", headers={"X-Dock-Token": "t1"})[0], 200)


class ImportLimit(Base):
    env_extra = {"DOCK_MAX_IMPORT_MB": "1"}

    def test_too_large(self):
        big = b"\x00" * (2 * 1024 * 1024)
        s, _, _, _ = call(self.port, "/import", "POST", raw=big, headers={"Content-Type": "application/zip"})
        self.assertEqual(s, 413)


if __name__ == "__main__":
    unittest.main(verbosity=2)
