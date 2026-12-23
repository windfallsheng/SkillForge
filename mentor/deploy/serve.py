#!/usr/bin/env python3
"""谋定 · 部署版 HTTP 服务：认证外壳 + 统一页面 + 数据桥 + 刷新链。

页面与本地版（skill 版 serve.py）共享同一份 mentor.html 与 signals.json 数据契约；
部署版独有：登录（主密码 admin / 访客通行码 guest 只读）、防爆破锁、单槽互踢、
管理页（通行码 / 登录历史 / 会话）、config.yaml + holdings.csv 数据桥、一键刷新。

用法：<venv>/python serve.py [端口，默认 8511]
刷新链：POST api/refresh 立即返回 202 后台跑，GET api/refresh-status 查询状态（admin）
依赖：PyYAML（pip install pyyaml）
"""
import base64
import csv
import hashlib
import json
import math
import os
import random
import re
import secrets
import shutil
import ssl
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
try:
    import yaml
except ImportError:
    print("[serve] 缺少 PyYAML，请先安装：pip install pyyaml", file=sys.stderr)
    sys.exit(1)

import core.auth as auth
import core.geoip as geoip

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8511
WEB_DIR = ROOT / "web"                 # 页面源 mentor.html（与本地版同源）
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "outputs"
BACKUP_KEEP = 3
BT_HISTORY_KEEP = 20  # 回测历史快照上限（outputs/backtest-history/，清单 outputs/backtest-history.json）
ALLOWED_PUT = {"data/config.json", "data/holdings.json", "data/presets.json",
               "data/watchlist.json", "data/simulations.json", "data/risk-presets.json",
               "outputs/signals.json"}

# ── 滑动拼图验证（防机刷：本地 SVG 缺口拼图 + 轨迹启发式，通过后签发一次性 pass token 供登录消费） ──
_SLIDERS: dict = {}             # slider_id -> (gap_x, expires)   gap_x = 缺口槽中心 x（SVG 坐标）
_SLIDER_PASS: dict = {}         # pass_token -> (ip, expires)     登录时消费，防重放/跨机复用
_SLIDER_MAX = 500
_SLIDER_TTL = 300
_SLIDER_PASS_TTL = 120
_SLIDER_TOL = 6                 # 缺口中心对齐容差（SVG 坐标）
_BG_W, _BG_H, _PIECE = 320, 160, 44

_STAR = ("M0,-10 L2.9,-3.1 L10,-3.1 L4.7,1.2 L6.8,9.5 L0,4.8 L-6.8,9.5 L-4.7,1.2 "
         "L-10,-3.1 L-2.9,-3.1 Z")

# @109 拼图多形状（业内极验/阿里云盾风格）：每次随机一种轮廓 + 随机旋转角，
# 缺口与拖动块同形状同角度，对齐时星形吻合；round 为圆角方块（旧版唯一形态）。
_SHAPES = ("round", "circle", "triangle", "pentagon", "hexagon", "star5", "diamond")


def _poly_path(pts) -> str:
    return "M" + " ".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"


def _shape_path_d(shape: str) -> str:
    """形状轮廓 path（中心 0,0、外接半径 20，随 44×44 画布任意旋转不越界）。"""
    r = 20.0
    if shape == "circle":
        return f"M0,{-r:.1f} A{r:.1f},{r:.1f} 0 1 1 0,{r:.1f} A{r:.1f},{r:.1f} 0 1 1 0,{-r:.1f} Z"
    if shape == "triangle":
        return _poly_path([(0, -r), (r * .866, r * .5), (-r * .866, r * .5)])
    if shape == "pentagon":
        return _poly_path([(r * math.cos(math.radians(90 + 72 * i)), -r * math.sin(math.radians(90 + 72 * i)))
                           for i in range(5)])
    if shape == "hexagon":
        return _poly_path([(r * math.cos(math.radians(90 + 60 * i)), -r * math.sin(math.radians(90 + 60 * i)))
                           for i in range(6)])
    if shape == "star5":
        pts = []
        for i in range(10):
            rad = r if i % 2 == 0 else r * .41
            a = math.radians(90 + 36 * i)
            pts.append((rad * math.cos(a), -rad * math.sin(a)))
        return _poly_path(pts)
    if shape == "diamond":
        return _poly_path([(0, -r), (r * .82, 0), (0, r), (-r * .82, 0)])
    return (f"M{-r + 5:.1f},{-r:.1f} H{r - 5:.1f} Q{r:.1f},{-r:.1f} {r:.1f},{-r + 5:.1f} "
            f"V{r - 5:.1f} Q{r:.1f},{r:.1f} {r - 5:.1f},{r:.1f} H{-r + 5:.1f} "
            f"Q{-r:.1f},{r:.1f} {-r:.1f},{r - 5:.1f} V{-r + 5:.1f} Q{-r:.1f},{-r:.1f} {-r + 5:.1f},{-r:.1f} Z")


def _slider_bg_svg(gap_x: float, gap_y: float, shape: str = "round", rot: float = 0.0) -> str:
    """拼图背景 320×160（业内滑块验证风格）：深色纹理 + 明显缺口凹槽。

    SVG 经 <img> 加载为独立文档，宿主 CSS 变量不可见（var() 会失效变黑），
    故配色全部硬编码进 SVG 内嵌 <style>；缺口 = 凹陷阴影 + 金色高光边 + 全周轮廓 + 槽内暗星，
    与拖动块同形状同大小，对齐时星形吻合；背景装饰避开缺口区域形成挖空感。"""
    gx = gap_x - _PIECE / 2
    gy = gap_y - _PIECE / 2

    def in_slot(cx: float, cy: float) -> bool:
        return (cx - gap_x) ** 2 + (cy - gap_y) ** 2 < 27 ** 2

    deco = []
    for _ in range(10):
        cx, cy = random.uniform(8, 312), random.uniform(8, 152)
        if in_slot(cx, cy):
            continue
        deco.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{random.uniform(2.5, 7):.1f}" fill="var(--deco)"/>')
    for _ in range(4):
        cx = random.uniform(44, 276)
        cy = random.uniform(18, 142)
        r = random.uniform(13, 26)
        if in_slot(cx, cy) or in_slot(cx + r, cy):
            continue
        deco.append(f'<path d="M {cx - r:.1f} {cy:.1f} A {r:.1f} {r:.1f} 0 0 1 {cx + r:.1f} {cy:.1f}" '
                    f'stroke="var(--line)" stroke-width="1.6" fill="none" opacity=".75"/>')
    d = _shape_path_d(shape)
    slot = (
        f'<g transform="translate({gap_x:.1f} {gap_y:.1f}) rotate({rot:.1f})">'
        # 凹陷投影：同形状暗块向下错位 2.2px，形成槽口内阴影
        f'<path d="{d}" transform="translate(0 2.2)" fill="rgba(0,0,0,.55)"/>'
        # 槽底：明显深于背景
        f'<path d="{d}" fill="var(--slot)"/>'
        # 左上金色高光（受光边，视觉凸出缺口边界）
        f'<path d="{d}" transform="translate(-1.2 -1.2)" fill="none" stroke="var(--hi)" stroke-width="2" opacity=".9"/>'
        # 右下暗边（背光边）
        f'<path d="{d}" transform="translate(1.5 1.5)" fill="none" stroke="rgba(0,0,0,.65)" stroke-width="1.6"/>'
        # 全周细描边：缺口形状轮廓一目了然
        f'<path d="{d}" fill="none" stroke="var(--edge)" stroke-width="1.3"/>'
        # 槽内暗星：与拖动块金星同位同角度，对齐时图案吻合
        f'<path d="{_STAR}" fill="var(--accent)" fill-opacity=".32"/>'
        '</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{_BG_W}" height="{_BG_H}" '
            f'viewBox="0 0 {_BG_W} {_BG_H}">'
            '<style>:root{--bg:#16223f;--slot:#04070f;--accent:#f0b90b;--hi:#f9dd7d;'
            '--deco:#26365a;--line:#33446a;--edge:rgba(249,221,125,.45)}</style>'
            f'<rect width="{_BG_W}" height="{_BG_H}" fill="var(--bg)"/>'
            + "".join(deco) + slot + "</svg>")


def _slider_piece_svg(shape: str = "round", rot: float = 0.0) -> str:
    """拼图块 44×44：亮底 + 金色实线框 + 金星（与背景缺口同形状同角度，内嵌配色不依赖宿主变量）。"""
    d = _shape_path_d(shape)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{_PIECE}" height="{_PIECE}" '
            f'viewBox="0 0 {_PIECE} {_PIECE}">'
            '<style>:root{--card:#2a3d68;--accent:#f0b90b;--star:#f9dd7d}</style>'
            f'<g transform="translate(22 22) rotate({rot:.1f})">'
            f'<path d="{d}" fill="var(--card)" stroke="var(--accent)" stroke-width="1.5"/>'
            f'<path d="{_STAR}" fill="var(--star)"/>'
            '</g></svg>')


def _issue_slider() -> tuple[str, float, float]:
    """签发一次性拼图 → (slider_id, gap_x, gap_y)。过期与超量条目顺手清理。"""
    global _SLIDERS
    now = time.time()
    for k in [k for k, (_, exp) in _SLIDERS.items() if exp < now]:
        _SLIDERS.pop(k, None)
    if len(_SLIDERS) > _SLIDER_MAX:
        for k in sorted(_SLIDERS, key=lambda k: _SLIDERS[k][1])[:100]:
            _SLIDERS.pop(k, None)
    sid = secrets.token_hex(16)
    gap_x = random.uniform(62, 258)     # 槽中心 x：块左缘可停在 40~236，两端留余量
    gap_y = random.uniform(34, 126)     # 槽中心 y：块高 44，上下各留 ≥12
    _SLIDERS[sid] = (gap_x, now + _SLIDER_TTL)
    return sid, gap_x, gap_y


def _trace_sane(trace) -> bool:
    """轨迹启发式：≥4 个采样点且总时长 ≥300ms（机器瞬移式拖动会被拦）。"""
    if not isinstance(trace, list) or len(trace) < 4:
        return False
    try:
        t0 = float(trace[0][0])
        t1 = float(trace[-1][0])
    except (TypeError, ValueError, IndexError):
        return False
    return (t1 - t0) >= 300


def _check_slider_pass(ip: str, token: str) -> bool:
    """消费一次性 pass token（对错皆销毁 + IP 匹配，防重放/跨机复用）。"""
    if not token:
        return False
    ent = _SLIDER_PASS.pop(token, None)
    if not ent or ent[1] < time.time():
        return False
    return ent[0] == ip


# 后台刷新任务状态（异步化：页面点刷新不阻塞，跑完页面自动重载）
_REFRESH_LOCK = threading.Lock()
_REFRESH = {"running": False, "started_at": None, "finished_at": None, "ok": None, "detail": ""}


def _run_refresh_job() -> None:
    """后台线程跑刷新链（单槽互斥，_REFRESH 状态驱动页面轮询）。"""
    try:
        _sync_json_from_yaml()
        py = sys.executable
        venv_py = ROOT / ".venv" / "bin" / "python"
        if venv_py.exists():
            py = str(venv_py)
        refresh = ROOT / "scripts" / "refresh.py"
        if not refresh.exists():
            ok, detail = False, "scripts/refresh.py 缺失（请从 skill 版同步）"
        else:
            proc = subprocess.run([py, str(refresh), "--dir", str(ROOT), "--core", str(ROOT)],
                                  capture_output=True, text=True, timeout=3600)
            if proc.returncode != 0:
                tail = (proc.stderr or proc.stdout or "")[-400:]
                ok, detail = False, f"刷新链失败：{tail}"
            else:
                ok, detail = True, (proc.stdout or "").strip()[-200:]
    except subprocess.TimeoutExpired:
        ok, detail = False, "刷新超时（3600s）"
    except Exception as e:
        ok, detail = False, f"刷新失败: {e}"
    with _REFRESH_LOCK:
        _REFRESH.update(running=False,
                        finished_at=time.strftime("%Y-%m-%d %H:%M:%S"), ok=ok, detail=detail)


# 后台回测任务状态（照刷新模式：POST 立即 202，跑完页面打开报告）
_BACKTEST_LOCK = threading.Lock()
_BACKTEST = {"running": False, "started_at": None, "finished_at": None, "ok": None, "detail": ""}


def _run_backtest_job() -> None:
    """后台线程跑网格回测（单槽互斥，_BACKTEST 状态驱动页面轮询）。"""
    try:
        py = sys.executable
        venv_py = ROOT / ".venv" / "bin" / "python"
        if venv_py.exists():
            py = str(venv_py)
        proc = subprocess.run(
            [py, "-m", "core.backtest", "--config", "config.yaml",
             "--html", "--out", "outputs/backtest_report.html"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=900)
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout or "")[-400:]
            ok, detail = False, f"回测失败：{tail}"
        else:
            ok, detail = True, (proc.stdout or "").strip()[-200:]
            _archive_backtest_history(proc.stdout or "")  # 回测成功才留档，失败不覆盖历史
    except subprocess.TimeoutExpired:
        ok, detail = False, "回测超时（900s）"
    except Exception as e:
        ok, detail = False, f"回测失败: {e}"
    with _BACKTEST_LOCK:
        _BACKTEST.update(running=False,
                         finished_at=time.strftime("%Y-%m-%d %H:%M:%S"), ok=ok, detail=detail)

_LOGO = (
    '<svg viewBox="0 0 48 48" width="76" height="76" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#f9dd7d"/><stop offset="1" stop-color="#c98a12"/></linearGradient></defs>'
    '<circle cx="24" cy="24" r="22" fill="none" stroke="#f0b90b" stroke-opacity=".9" stroke-width="1.6"/>'
    '<circle cx="24" cy="24" r="16.5" fill="none" stroke="#f0b90b" stroke-opacity=".28" stroke-width="1"/>'
    '<circle cx="24" cy="4.2" r="1.7" fill="#f0b90b"/>'
    '<circle cx="24" cy="43.8" r="1.1" fill="#f0b90b" opacity=".5"/>'
    '<circle cx="4.2" cy="24" r="1.1" fill="#f0b90b" opacity=".5"/>'
    '<circle cx="43.8" cy="24" r="1.1" fill="#f0b90b" opacity=".5"/>'
    '<path d="M10 33 Q14 30 18 33 T26 33 T34 33" fill="none" stroke="#f0b90b" stroke-opacity=".5" stroke-width="1.4" stroke-linecap="round"/>'
    '<path d="M12.5 37.5 Q16.5 34.5 20.5 37.5 T28.5 37.5 T35.5 37.5" fill="none" stroke="#f0b90b" stroke-opacity=".26" stroke-width="1.2" stroke-linecap="round"/>'
    '<text x="24" y="21.5" text-anchor="middle" dominant-baseline="central" font-size="16.5" font-weight="800" fill="url(#lg)">谋</text>'
    '</svg>'
)

# ══════════════════ 数据桥：yaml/csv ↔ JSON 契约 ══════════════════

def _yaml_val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


def _patch_config_yaml(top: dict, sections: dict, targets: list | None = None) -> bool:
    """行级更新 config.yaml：只替换目标键的值行，注释与其余结构原样保留（与 app.py 同款逻辑）。"""
    path = ROOT / "config.yaml"
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    section = None
    in_targets = False
    for ln in lines:
        stripped = ln.strip()
        if not stripped or stripped.startswith("#"):
            out.append(ln)
            continue
        indent = len(ln) - len(ln.lstrip())
        if indent == 0:
            key = stripped.split(":")[0].strip()
            section = key
            if key in top:
                out.append(f"{key}: {_yaml_val(top[key])}")
                continue
            out.append(ln)
            continue
        if indent == 4 and stripped.startswith("targets:"):
            out.append(ln)
            if targets is not None:
                for t in targets:
                    la = t.get("level_amount")
                    extra = f", level_amount: {int(la)}" if la else ""
                    out.append(f'    - {{symbol: "{t["symbol"]}", name: {_yaml_val(t["name"])}, type: "{t["type"]}"{extra}}}')
                in_targets = True
            continue
        if in_targets:
            if indent <= 2:
                in_targets = False
            else:
                continue
        if indent == 2 and section in sections and stripped.split(":")[0].strip() in sections[section]:
            key = stripped.split(":")[0].strip()
            out.append(f"  {key}: {_yaml_val(sections[section][key])}")
            continue
        out.append(ln)
    shutil.copy2(path, path.with_suffix(".yaml.bak"))
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    try:
        yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception:
        shutil.copy2(path.with_suffix(".yaml.bak"), path)
        return False
    return True


def _cfg_to_json(cfg: dict) -> dict:
    """config.yaml dict → 页面 JSON 契约（grid 去掉部署版专属 cash_ratio）。"""
    g = {k: v for k, v in cfg.get("grid", {}).items() if k != "cash_ratio"}
    return {
        "capital": int(cfg.get("capital", 50000)),
        "grid": g,
        "risk": dict(cfg.get("risk", {})),
        "convertible_bond": dict(cfg.get("convertible_bond", {})),
    }


def _json_to_sections(data: dict) -> tuple[dict, dict, list | None]:
    """页面 JSON 契约 → patch 参数（top/sections/targets）。"""
    g = dict(data.get("grid", {}))
    targets = g.pop("targets", None)
    base = float(g.get("base_ratio", 0.4))
    top = {"capital": int(data.get("capital", 50000))}
    sections = {
        "grid": dict(g, cash_ratio=round(1.0 - base, 4)),
        "risk": dict(data.get("risk", {})),
        "convertible_bond": dict(data.get("convertible_bond", {})),
    }
    return top, sections, targets


def _sync_json_from_yaml() -> None:
    """启动/写回后：yaml/csv/presets → 三份 JSON 落盘（引擎与页面共同只读它们）。"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8")) or {}
    (DATA_DIR / "config.json").write_text(
        json.dumps(_cfg_to_json(cfg), ensure_ascii=False, indent=2), encoding="utf-8")
    _sync_holdings_json()
    _sync_presets_json(cfg)


def _sync_holdings_json() -> None:
    hf = ROOT / "data" / "holdings.csv"
    positions = []
    if hf.exists():
        with hf.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                positions.append({
                    "type": r.get("type", "stock"),
                    "code": str(r.get("code", "")).strip(),
                    "name": r.get("name", "").strip(),
                    "quantity": int(float(r.get("quantity", 0) or 0)),
                    "cost_price": float(r.get("cost_price", 0) or 0),
                    "note": r.get("note", ""),
                    "current_price": float(r.get("current_price", 0) or 0),
                })
    (DATA_DIR / "holdings.json").write_text(
        json.dumps({"positions": positions, "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S+08:00")},
                   ensure_ascii=False, indent=2), encoding="utf-8")


def _sync_presets_json(cfg: dict) -> None:
    presets = {}
    pdir = ROOT / "presets"
    if pdir.exists():
        for p in sorted(pdir.glob("*.yaml")):
            d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            presets[p.stem] = _cfg_to_json(d)
    active = cfg.get("preset", "default")
    if active not in presets:
        active = "default" if "default" in presets else next(iter(presets), "default")
    (DATA_DIR / "presets.json").write_text(
        json.dumps({"active": active, "presets": presets}, ensure_ascii=False, indent=2),
        encoding="utf-8")


def _write_json_to_yaml(rel: str, data) -> None:
    """页面写回 JSON 后，反向同步权威文件（config.yaml / holdings.csv / presets/*.yaml）。"""
    if rel == "data/config.json":
        top, sections, targets = _json_to_sections(data)
        _patch_config_yaml(top, sections, targets)
    elif rel == "data/holdings.json":
        rows = []
        for p in data.get("positions", []):
            rows.append({
                "type": p.get("type", "stock"), "code": p.get("code", ""), "name": p.get("name", ""),
                "quantity": int(p.get("quantity", 0)), "cost_price": float(p.get("cost_price", 0) or 0),
                "note": p.get("note", ""),
            })
        hf = ROOT / "data" / "holdings.csv"
        hf.parent.mkdir(parents=True, exist_ok=True)
        with hf.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["type", "code", "name", "quantity", "cost_price", "note"])
            w.writeheader()
            w.writerows(rows)
    elif rel == "data/presets.json":
        pdir = ROOT / "presets"
        pdir.mkdir(parents=True, exist_ok=True)
        for name, cfg in data.get("presets", {}).items():
            if not name or "/" in name or name.startswith("_"):
                continue
            full = _cfg_to_yaml_full(cfg, name)
            (pdir / f"{name}.yaml").write_text(full, encoding="utf-8")
        active = data.get("active")
        if active:
            _patch_config_yaml({"preset": active}, {}, None)
    _sync_json_from_yaml()


def _cfg_to_yaml_full(cfg: dict, name: str) -> str:
    """JSON 契约 → 完整方案 yaml（继承部署版结构：grid.cash_ratio + 空 ai/data/outputs 段）。"""
    g = dict(cfg.get("grid", {}))
    g.pop("targets", None)
    base = float(g.get("base_ratio", 0.4))
    g["cash_ratio"] = round(1.0 - base, 4)
    lines = [
        f"# 谋定方案「{name}」· 由页面写回生成",
        "preset: " + _yaml_val(name),
        "capital: " + str(int(cfg.get("capital", 50000))),
        "",
        "grid:",
    ]
    for k in ["grid_step", "base_ratio", "cash_ratio", "levels", "level_amount",
              "max_position_ratio", "stop_loss_ratio", "floor_buffer", "lookback_days"]:
        lines.append(f"  {k}: {_yaml_val(g.get(k, 0))}")
    lines.append("  targets:")
    for t in cfg.get("grid", {}).get("targets", []):
        la = t.get("level_amount")
        extra = f", level_amount: {int(la)}" if la else ""
        lines.append(f'    - {{symbol: "{t["symbol"]}", name: {_yaml_val(t["name"])}, type: "{t["type"]}"{extra}}}')
    lines += ["", "convertible_bond:"]
    for k in ["max_holdings", "per_amount", "max_position_ratio", "double_low_top",
              "buy_price_max", "buy_premium_max", "sell_price_gt", "sell_premium_gt",
              "sell_double_low_pct", "combo_stop_loss"]:
        lines.append(f"  {k}: {_yaml_val(cfg.get('convertible_bond', {}).get(k, 0))}")
    lines += ["", "risk:"]
    for k in ["reserve_liquidity", "max_total_position", "single_side_down_days"]:
        lines.append(f"  {k}: {_yaml_val(cfg.get('risk', {}).get(k, 0))}")
    lines += ["", "ai:", "  enabled: false", "", "data:", "  market_dir: \"data/market\"",
              "  cb_file: \"data/cb.parquet\"", "  holdings_file: \"data/holdings.csv\"",
              "  stale_days: 4", "", "outputs:", "  dir: \"outputs\"",
              '  signal_prefix: "signals_RULE"', '  ai_prefix: "ai_review_AI"', ""]
    return "\n".join(lines)


# ══════════════════ 校验（与本地版 serve.py 同款契约） ══════════════════

def _validate_config(data, prefix="config.json") -> str | None:
    if not isinstance(data, dict) or "capital" not in data:
        return f"{prefix} 必须含 capital 字段"
    for key in ("grid", "risk", "convertible_bond"):
        if not isinstance(data.get(key), dict):
            return f"{prefix} 缺少 {key} 段"
    if not isinstance(data.get("grid", {}).get("targets"), list):
        return "grid.targets 必须是数组"
    for i, t in enumerate(data["grid"]["targets"]):
        if not isinstance(t, dict) or not str(t.get("symbol", "")).isdigit() or len(str(t.get("symbol", ""))) != 6:
            return f"标的第 {i + 1} 行：symbol 应为 6 位数字"
    return None


def _validate(rel: str, data) -> str | None:
    if rel == "data/config.json":
        err = _validate_config(data, "config.json")
        if err:
            return err
    if rel == "data/presets.json":
        if not isinstance(data, dict) or not isinstance(data.get("presets"), dict):
            return "presets.json 的 presets 必须是对象"
        if data.get("active") and data.get("active") not in data["presets"]:
            return "active 必须指向 presets 中存在的方案名"
        for name, cfg in data["presets"].items():
            if not isinstance(name, str) or not name.strip():
                return "方案名必须是非空字符串"
            err = _validate_config(cfg, f"方案「{name}」")
            if err:
                return err
    if rel == "data/risk-presets.json":
        if not isinstance(data, dict) or not isinstance(data.get("presets"), dict):
            return "risk-presets.json 的 presets 必须是对象"
        if data.get("active") and data.get("active") not in data["presets"]:
            return "active 必须指向 presets 中存在的风控模板名"
        for name, rk in data["presets"].items():
            if not isinstance(name, str) or not name.strip():
                return "风控模板名必须是非空字符串"
            if not isinstance(rk, dict):
                return f"风控模板「{name}」必须是对象"
            for key in ("reserve_liquidity", "max_total_position", "single_side_down_days"):
                if not isinstance(rk.get(key), (int, float)):
                    return f"风控模板「{name}」缺少数值字段 {key}"
    if rel == "data/holdings.json":
        if not isinstance(data, dict) or not isinstance(data.get("positions"), list):
            return "holdings.json 的 positions 必须是数组"
        for i, p in enumerate(data["positions"]):
            if not isinstance(p, dict) or not p.get("code") or not p.get("name"):
                return f"持仓第 {i + 1} 行：code 与 name 不能为空"
    if rel == "outputs/signals.json":
        if not isinstance(data, dict) or "generated_at" not in data or not isinstance(data.get("signals"), list):
            return "signals.json 必须含 generated_at 与 signals 数组"
    return None


def _backup(target: Path) -> None:
    if not target.exists():
        return
    bdir = ROOT / "backup"
    bdir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dst = bdir / f"{target.name}.bak-{stamp}"
    n = 1
    while dst.exists():
        dst = bdir / f"{target.name}.bak-{stamp}-{n}"
        n += 1
    shutil.copy2(target, dst)
    olds = sorted(bdir.glob(f"{target.name}.bak-*"), key=lambda p: p.name, reverse=True)
    for old in olds[BACKUP_KEEP:]:
        old.unlink()



def _archive_backtest_history(stdout: str) -> None:
    """回测成功后把报告快照滚动存档 outputs/backtest-history/，维护 outputs/backtest-history.json 清单（留 BT_HISTORY_KEEP 份）。
    清单条目 file/at/range/ret：区间与总收益从回测 stdout 解析（解析不到留空）；报告页「📜 历史」下拉与管理页区块读同一清单。"""
    rep_path = OUT_DIR / "backtest_report.html"
    if not rep_path.exists():
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    hdir = OUT_DIR / "backtest-history"
    hdir.mkdir(parents=True, exist_ok=True)
    hist_json = OUT_DIR / "backtest-history.json"
    lst: list = []
    if hist_json.exists():
        try:
            lst = json.loads(hist_json.read_text(encoding="utf-8")).get("list", [])
        except Exception:
            lst = []
    dst = hdir / f"backtest-{stamp}.html"
    shutil.copy2(rep_path, dst)
    rng, ret = "", ""
    k = stdout.find("区间 ")
    if k >= 0:
        e = stdout.find("（", k)
        rng = stdout[k + 3:e].strip()
    k = stdout.find("总收益 ")
    if k >= 0:
        e = stdout.find("%", k)
        ret = stdout[k + 4:e + 1].strip()
    lst.insert(0, {"file": dst.name, "at": time.strftime("%Y-%m-%d %H:%M"), "range": rng, "ret": ret})
    keep = lst[:BT_HISTORY_KEEP]
    for item in lst[BT_HISTORY_KEEP:]:  # 清理超限旧档
        p = hdir / item["file"]
        if p.exists():
            p.unlink()
    hist_json.write_text(json.dumps({"list": keep}, ensure_ascii=False, indent=2), encoding="utf-8")


def _list_bt_history() -> list:
    """管理页回测历史清单：读 outputs/backtest-history.json（新→旧），坏文件返回空。"""
    try:
        return json.loads((OUT_DIR / "backtest-history.json").read_text(encoding="utf-8")).get("list", [])
    except Exception:
        return []


def _list_backups() -> list:
    """管理页数据备份清单：backup/ 目录按名倒序（新→旧）。"""
    bdir = ROOT / "backup"
    if not bdir.exists():
        return []
    return sorted((p.name for p in bdir.glob("*.bak-*")), reverse=True)


def _open_in_host(d: Path):
    """@107 在服务主机上打开目录（本地跑=用户自己的 Mac 弹 Finder；云端 Linux 无图形环境只回路径）。
    返回 (已执行打开, 提示文本)。"""
    import platform
    sys_name = platform.system()
    if sys_name == "Darwin":
        subprocess.Popen(["open", str(d)])
        return True, ""
    if sys_name == "Windows":
        subprocess.Popen(["explorer", str(d)])
        return True, ""
    if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        subprocess.Popen(["xdg-open", str(d)])
        return True, ""
    return False, str(d)

# @108-fix 服务主机能否弹文件管理器（启动后探测一次并缓存）：本机桌面=按钮弹目录；无头服务器=只显示路径徽章
_HOST_CAN_OPEN_CACHE = None


def _host_can_open() -> bool:
    global _HOST_CAN_OPEN_CACHE
    if _HOST_CAN_OPEN_CACHE is None:
        import platform
        n = platform.system()
        _HOST_CAN_OPEN_CACHE = n in ("Darwin", "Windows") or bool(
            os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    return _HOST_CAN_OPEN_CACHE


def _dir_action(key: str) -> str:
    """@108-fix 「打开目录」入口：服务主机无图形环境时按钮无意义，改显示目录路径徽章。"""
    targets = {"bt": OUT_DIR / "backtest-history", "backup": ROOT / "backup"}
    d = targets.get(key)
    if d is None:
        return ""
    if _host_can_open():
        return (f"<form method='post' action='/api/admin/open_dir' style='margin:0 0 0 auto'>"
                f"<input type='hidden' name='dir' value='{key}'>"
                f"<button type='submit' class='copy-btn' style='margin:0' title='在本机打开目录'>📂 打开目录</button></form>")
    return (f"<span class='dir-badge' title='服务器无图形界面，目录路径（SSH 可查）'>📁 {d}</span>")

# ══════════════════ 页面实例 ID ══════════════════

def _page_instance_id() -> str:
    idf = WEB_DIR / ".mentor-id"
    if idf.exists():
        v = idf.read_text(encoding="utf-8").strip()
        if len(v) == 36:
            return v
    v = str(uuid.uuid4())
    WEB_DIR.mkdir(parents=True, exist_ok=True)
    idf.write_text(v, encoding="utf-8")
    return v


def _serve_mentor_html(role: str) -> bytes:
    p = WEB_DIR / "mentor.html"
    if not p.exists():
        return "页面缺失：web/mentor.html 不存在（请从 skill 版 reference.html 生成）".encode("utf-8")
    s = p.read_text(encoding="utf-8")
    if "REPLACE-WITH-INSTANCE-ID" in s:
        s = s.replace('<meta name="mentor-id" content="REPLACE-WITH-INSTANCE-ID">',
                      f'<meta name="mentor-id" content="{_page_instance_id()}">', 1)
    if role in ("admin", "guest"):
        # 部署模式标记：页面据此切云模式（AI 会话走服务端模型清单与多用户会话存储）
        s = s.replace("</head>", f'<meta name="mentor-role" content="{role}">\n</head>', 1)
    return s.encode("utf-8")


# ══════════════════ 登录 / 管理页 HTML ══════════════════

# @108 七套主题变量（与首页 reference.html 同源色值，--thead-bg 为滑块/表头底色）+ 跨主题过渡；登录/管理页共用
_THEME_CSS = """:root, [data-theme="night-gold"] {
  --bg:#0a1929; --card:#0b1e37; --border:#0f3350; --text:#f8fafc; --sub:#94a3b8;
  --accent:#f0b90b; --accent-2:#fbbf24; --ok:#86efac; --warn:#fcd34d; --danger:#f87171;
  --thead-bg:rgba(240,185,11,.09);
}
[data-theme="tech-blue"] {
  --bg:#06121f; --card:#08243a; --border:#0b3a5e; --text:#e6fbff; --sub:#7ea8bd;
  --accent:#00e5ff; --accent-2:#67e8f9; --ok:#86efac; --warn:#67e8f9; --danger:#f87171;
  --thead-bg:rgba(0,229,255,.08);
}
[data-theme="warm-gold"] {
  --bg:#191309; --card:#261d10; --border:#453218; --text:#fdf6e9; --sub:#b09c7e;
  --accent:#e8a33d; --accent-2:#f5c06a; --ok:#86efac; --warn:#f5c06a; --danger:#f87171;
  --thead-bg:rgba(232,163,61,.09);
}
[data-theme="mint"] {
  --bg:#eef4f1; --card:#ffffff; --border:#c9dcd1; --text:#1a2e26; --sub:#5b6f66;
  --accent:#0ea371; --accent-2:#0d9c6b; --ok:#15803d; --warn:#b45309; --danger:#dc2626;
  --thead-bg:rgba(14,163,113,.08);
}
[data-theme="paper"] {
  --bg:#f6f7f9; --card:#ffffff; --border:#dfe3ea; --text:#17233a; --sub:#5b6b84;
  --accent:#2563eb; --accent-2:#1d4ed8; --ok:#15803d; --warn:#b45309; --danger:#dc2626;
  --thead-bg:rgba(37,99,235,.07);
}
[data-theme="bull-red"] {
  --bg:#150a0d; --card:#221014; --border:#4a1f26; --text:#fdf2f2; --sub:#b98b90;
  --accent:#e53935; --accent-2:#ff6b5e; --ok:#86efac; --warn:#ff8a80; --danger:#ff5b52;
  --thead-bg:rgba(229,57,53,.10);
}
[data-theme="terminal"] {
  --bg:#060906; --card:#0c100c; --border:#1f2b1f; --text:#e9f2e9; --sub:#8fa38f;
  --accent:#ffb000; --accent-2:#ffcf4d; --ok:#86efac; --warn:#ffcf4d; --danger:#ff5252;
  --thead-bg:rgba(0,230,118,.08);
}
body, .card, input, button, table, th, td, .brand, .wrap, a, .tbl-scroll th { transition: background-color .4s cubic-bezier(.4,0,.2,1), color .4s cubic-bezier(.4,0,.2,1), border-color .4s cubic-bezier(.4,0,.2,1), box-shadow .4s cubic-bezier(.4,0,.2,1); }
html.theme-instant, html.theme-instant * { transition: none !important; }
[data-theme="mint"] .card, [data-theme="paper"] .card { box-shadow: 0 4px 16px rgba(15,30,25,.08); }
"""

# @108 主题跟随 JS：读全局 key mentor-theme（首页/回测页切换即跟随），storage 事件跨页即时同步
_THEME_JS = """
/* @108 主题跟随：读全局 key mentor-theme（首页/回测页切换即跟随），storage 事件跨页即时同步 */
(function () {
  var THEMES = ["night-gold","tech-blue","warm-gold","mint","paper","bull-red","terminal"];
  function ok(n) { return THEMES.indexOf(n) >= 0; }
  function apply(n, instant) {
    var root = document.documentElement;
    if (instant) {
      root.classList.add("theme-instant");
      root.setAttribute("data-theme", ok(n) ? n : "night-gold");
      void root.offsetWidth;
      root.classList.remove("theme-instant");
    } else {
      root.setAttribute("data-theme", ok(n) ? n : "night-gold");
    }
  }
  var saved = null;
  try { saved = localStorage.getItem("mentor-theme"); } catch (e) {}
  apply(saved || "night-gold", true);
  try { window.addEventListener("storage", function (ev) {
    if (ev.key !== "mentor-theme" || !ev.newValue || !ok(ev.newValue)) return;
    if ((document.documentElement.getAttribute("data-theme") || "night-gold") === ev.newValue) return;
    apply(ev.newValue, false);
  }); } catch (e) {}
})();
"""

# @108 分享族错误页（404/过期）七套主题变量 + 过渡
_SHARE_ERR_CSS = """:root, [data-theme="night-gold"]{--bg:#0a1929;--tx:#f8fafc;--sub:#94a3b8;--acc:#f0b90b}
[data-theme="tech-blue"]{--bg:#06121f;--tx:#e6fbff;--sub:#7ea8bd;--acc:#00e5ff}
[data-theme="warm-gold"]{--bg:#191309;--tx:#fdf6e9;--sub:#b09c7e;--acc:#e8a33d}
[data-theme="mint"]{--bg:#eef4f1;--tx:#1a2e26;--sub:#5b6f66;--acc:#0ea371}
[data-theme="paper"]{--bg:#f6f7f9;--tx:#17233a;--sub:#5b6b84;--acc:#2563eb}
[data-theme="bull-red"]{--bg:#150a0d;--tx:#fdf2f2;--sub:#b98b90;--acc:#e53935}
[data-theme="terminal"]{--bg:#060906;--tx:#e9f2e9;--sub:#8fa38f;--acc:#ffb000}
body{background:var(--bg);color:var(--sub);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;min-height:100vh;display:flex;align-items:center;justify-content:center;margin:0;transition:background-color .4s cubic-bezier(.4,0,.2,1),color .4s cubic-bezier(.4,0,.2,1)}
html.theme-instant,html.theme-instant *{transition:none!important}
.box{text-align:center;line-height:2}
.big{font-size:3rem;color:var(--tx)}
.sub{font-size:.9rem}
.sub a{color:var(--acc)}
"""

_ADMIN_CSS = """/* @54 管理页增强：粘性压缩品牌条 + 全部展开收起 + 表格滚动容器 + 筛选工具行 */
.wrap.wide .brand { display:flex; align-items:center; gap:14px; text-align:left; position:sticky; top:0; z-index:20; margin-bottom:10px; padding:12px 4px 18px;
  background:linear-gradient(180deg, color-mix(in srgb, var(--bg) 97%, transparent) 72%, transparent); backdrop-filter:blur(6px); }
.wrap.wide .brand svg { width:42px; height:42px; flex:0 0 auto; }
.wrap.wide .brand .brand-txt { flex:1; min-width:0; }
.wrap.wide .brand h1 { font-size:1.3rem; margin:0; letter-spacing:1px; }
.wrap.wide .brand .slogan { font-size:.78rem; margin-top:2px; }
button.fold-all-btn { margin:0 0 0 auto; width:auto; padding:8px 14px; font-size:.85rem; flex:0 0 auto; }
/* @107 管理页小按钮：复制通行码 / 打开目录（与吊销同规格，不抢主按钮金色外观） */
button.copy-btn { width:auto; margin:0 6px 0 0; padding:5px 12px; font-size:.8rem; font-weight:500;
  background:transparent; border:1px solid var(--border); color:var(--accent); }
button.copy-btn:hover { border-color:var(--accent); background:color-mix(in srgb, var(--accent) 10%, transparent); filter:none; box-shadow:none; transform:none; }
button.copy-btn.ok { color:var(--ok); border-color:var(--ok); background:rgba(74,222,128,.1); }
td .copy-btn { margin-left:8px; vertical-align:middle; }
/* @108-fix 通行码脱敏眼睛切换：与复制同规格小按钮 */
button.eye-btn { width:auto; margin:0 0 0 6px; padding:5px 8px; font-size:.8rem; font-weight:500;
  background:transparent; border:1px solid var(--border); color:var(--sub); }
button.eye-btn:hover { border-color:var(--accent); color:var(--accent); filter:none; box-shadow:none; transform:none; }
button.eye-btn.on { color:var(--accent); border-color:var(--accent); }
.tbl-scroll { max-height:340px; overflow:auto; border:1px solid var(--border); border-radius:9px; margin-top:10px; }
.tbl-scroll table { min-width:560px; margin-bottom:0; }
.tbl-scroll th { position:sticky; top:0; z-index:2; background:var(--thead-bg); box-shadow:0 1px 0 var(--border); }
.tbl-scroll th, .tbl-scroll td { white-space:nowrap; }
.tbl-tools { display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin-top:12px; }
.tbl-tools .f-chips { display:inline-flex; gap:6px; flex-wrap:wrap; }
button.f-chip { width:auto; margin:0; padding:5px 12px; font-size:.8rem; font-weight:500; background:transparent; border:1px solid var(--border); color:var(--sub); }
button.f-chip.on { color:var(--accent); border-color:var(--accent); background:color-mix(in srgb, var(--accent) 10%, transparent); }
.tbl-tools .f-search { width:auto; flex:1; min-width:150px; max-width:260px; margin:0; padding:7px 12px !important; font-size:.85rem !important; letter-spacing:0 !important; text-transform:none !important; border-radius:8px; }
.tbl-empty { display:none; color:var(--sub); font-size:.85rem; padding:10px 12px; border:1px dashed var(--border); border-radius:9px; margin-top:10px; }
/* @55 底部操作栏悬浮卡片：与内容区同宽居中悬浮于页面底部，内容区底部已留白不遮挡；
   @111 同宽卡片：width 对齐内容区内容盒（1280 容器减左右 24px padding = 1232；小屏 100%-48）、四角圆角 18、四周投影完全悬浮、按钮区内缩 20px；
   滚动到最底部触底脉冲轻弹（对称首页标题栏到顶呼出），继续上滚带阻尼下沉回弹 */
.wrap.wide .actions { position:fixed; left:0; right:0; margin:0 auto; bottom:14px; z-index:40; display:flex; gap:12px;
  width:min(1232px, calc(100% - 48px));
  padding:14px 20px;
  background:linear-gradient(180deg, color-mix(in srgb, var(--bg) 92%, transparent), color-mix(in srgb, var(--bg) 99%, transparent));
  backdrop-filter:blur(10px); -webkit-backdrop-filter:blur(10px);
  border-radius:18px;
  box-shadow:0 -12px 28px -10px rgba(0,0,0,.5), 0 -3px 12px rgba(0,0,0,.22), 0 14px 30px -14px rgba(0,0,0,.4);
  will-change:transform; }
[data-theme="mint"] .wrap.wide .actions, [data-theme="paper"] .wrap.wide .actions {
  box-shadow:0 -12px 28px -12px rgba(15,30,25,.22), 0 -3px 12px rgba(15,30,25,.1), 0 14px 30px -16px rgba(15,30,25,.14); }
@keyframes barPulse { 0% { transform:translateY(0); } 32% { transform:translateY(12px); } 62% { transform:translateY(-4px); } 100% { transform:translateY(0); } }
.wrap.wide .actions.bar-pulse { animation:barPulse .52s cubic-bezier(.36,.07,.19,.97); }
.wrap.wide .actions a { box-shadow:0 8px 22px rgba(0,0,0,.38); }
@media (max-width:760px) {
  .wrap.wide { padding:36px 12px 112px; }
  .wrap.wide .brand { gap:10px; padding:8px 2px 14px; }
  .wrap.wide .brand svg { width:34px; height:34px; }
  .wrap.wide .brand h1 { font-size:1.12rem; }
  .wrap.wide .brand .slogan { display:none; }
  .wrap.wide .card { padding:18px 14px; }
  .tbl-scroll { max-height:280px; }
  table { font-size:.8rem; }
  th, td { padding:7px 8px; }
  .tbl-tools .f-search { min-width:120px; max-width:170px; }
  button.fold-all-btn { padding:7px 10px; font-size:.78rem; }
  .wrap.wide .actions { gap:8px; width:calc(100% - 24px); padding:10px 12px; bottom:calc(12px + env(safe-area-inset-bottom, 0px)); border-radius:14px; }
}
/* @108-fix 自定义下拉：分享链接改期档位 select 包壳（无原生样式，七套主题自适应；覆盖全局 button 金色默认态） */
.sel-custom { position: relative; display: inline-flex; min-width: 0; vertical-align: middle; flex: none; }
.sel-custom .sel-btn { display: inline-flex; align-items: center; justify-content: space-between; gap: 6px;
  width: auto; min-width: 0; margin: 0; padding: 4px 9px; border: 1px solid var(--border); border-radius: 7px;
  background: var(--card); color: var(--text); font-size: .8rem; font-weight: 400; cursor: pointer; text-align: left;
  transition: border-color .15s; }
.sel-custom .sel-btn .sel-txt { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sel-custom .sel-btn .sel-arrow { color: var(--sub); font-size: .62rem; flex: none; transition: transform .18s; }
.sel-custom .sel-btn.on .sel-arrow { transform: rotate(180deg); }
.sel-custom .sel-btn:hover, .sel-custom .sel-btn.on { border-color: var(--accent); transform: none; filter: none; box-shadow: none; }
.sel-list { position: fixed; z-index: 500; max-height: 220px; overflow-y: auto; padding: 5px;
  background: var(--card); border: 1px solid var(--border); border-radius: 8px; box-shadow: 0 10px 30px rgba(0,0,0,.35); }
.sel-list .sel-opt { display: block; width: 100%; margin: 0; padding: 6px 10px; border: 0; border-radius: 6px;
  background: transparent; color: var(--sub); font-size: .8rem; font-weight: 400; cursor: pointer; text-align: left; white-space: nowrap; }
.sel-list .sel-opt:hover { background: color-mix(in srgb, var(--accent) 10%, transparent); color: var(--text); transform: none; filter: none; box-shadow: none; }
.sel-list .sel-opt.on { color: var(--accent); font-weight: 700; background: color-mix(in srgb, var(--accent) 14%, transparent); }
/* @108-fix 服务器目录徽章：无图形环境时替代「打开目录」按钮 */
.dir-badge { margin:0 0 0 auto; font-size:.75rem; color:var(--sub); font-family:ui-monospace,Menlo,monospace;
  padding:3px 9px; border:1px dashed var(--border); border-radius:7px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:46%; }
/* @108-fix 行操作即时反馈：按钮成功/失败闪烁 + 有效期单元格高亮脉冲 */
button.btn-flash-ok { background: var(--ok) !important; border-color: var(--ok) !important; color: #fff !important; transform: none !important; filter: none !important; box-shadow: none !important; }
button.btn-flash-err { background: var(--danger) !important; border-color: var(--danger) !important; color: #fff !important; transform: none !important; filter: none !important; box-shadow: none !important; }
/* @108-fix 操作列整齐化：单元格内按钮组水平居中；下拉按钮统一最小宽度（适应最长档位文案，切换时间不变形） */
td.op-cell, th.op-cell { text-align: center; width: 1%; }
td.op-cell form, td.op-cell > a { vertical-align: middle; }
.sel-custom .sel-btn { min-width: 96px; }
@keyframes cellPulse { 0% { background: color-mix(in srgb, var(--ok) 30%, transparent); } 100% { background: transparent; } }
.cell-pulse { animation: cellPulse 1.2s ease; }
"""

_ADMIN_JS = """/* @54 管理页增强：表格滚动容器 + 筛选工具行 + 全部展开收起 */
/* @107 复制按钮：data-copy 一键复制通行码（clipboard 失败降级 execCommand） */
document.querySelectorAll('[data-copy]').forEach(function (b) {
  b.addEventListener('click', function (e) {
    e.stopPropagation();
    var t = b.getAttribute('data-copy') || '';
    var done = function () {
      var o = b.textContent; b.textContent = '已复制 ✓'; b.classList.add('ok');
      setTimeout(function () { b.textContent = o; b.classList.remove('ok'); }, 1300);
    };
    var fb = function () {
      var ta = document.createElement('textarea'); ta.value = t; ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); done(); } catch (err) {}
      document.body.removeChild(ta);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(t).then(done, fb);
    } else fb();
  });
});
/* @107 h2 标题行内的表单/按钮不触发分区折叠 */
document.querySelectorAll('h2.fold form, h2.fold button').forEach(function (el) {
  el.addEventListener('click', function (e) { e.stopPropagation(); });
});
(function () {
  /* 表格包滚动容器（横向滚动 + 纵向限高 + 吸顶表头） */
  document.querySelectorAll('.fold-sec > table').forEach(function (tb) {
    var d = document.createElement('div');
    d.className = 'tbl-scroll';
    tb.parentNode.insertBefore(d, tb);
    d.appendChild(tb);
  });
  /* 按区块注入筛选工具行（文本搜索；最近登录加成功/失败状态筛选） */
  var PLACEHOLDER = { '安全态势': '筛选 IP / 位置', '最近登录': '筛选 IP / 位置 / 原因', '分享链接': '筛选链接 / 会话', '回测历史': '筛选区间 / 收益' };
  document.querySelectorAll('h2.fold').forEach(function (h) {
    var sec = h.nextElementSibling;
    if (!sec || !sec.classList || !sec.classList.contains('fold-sec')) return;
    var name = h.textContent.replace(/\\s+/g, '');
    var ph = '';
    Object.keys(PLACEHOLDER).forEach(function (k) { if (name.indexOf(k) >= 0) ph = PLACEHOLDER[k]; });
    if (!ph) return;
    var tools = document.createElement('div');
    tools.className = 'tbl-tools';
    var html = '';
    if (name.indexOf('最近登录') >= 0) {
      html = '<span class="f-chips"><button type="button" class="f-chip on" data-v="all">全部</button><button type="button" class="f-chip" data-v="ok">成功</button><button type="button" class="f-chip" data-v="fail">失败</button></span>';
    }
    html += '<input type="text" class="f-search" placeholder="' + ph + '" autocomplete="off">';
    tools.innerHTML = html;
    var em = document.createElement('div');
    em.className = 'tbl-empty';
    em.textContent = '无匹配记录';
    sec.insertBefore(em, sec.firstChild);
    sec.insertBefore(tools, sec.firstChild);
    var tbl = sec.querySelector('.tbl-scroll table');
    var q = tools.querySelector('.f-search');
    var state = 'all';
    function applyFilter() {
      if (!tbl) return;
      var rows = tbl.querySelectorAll('tbody tr');
      var kw = q.value.trim().toLowerCase();
      var empty = true;
      Array.prototype.forEach.call(rows, function (r) {
        var okRow = r.textContent.indexOf('✓') >= 0;
        var hitState = state === 'all' || (state === 'ok' && okRow) || (state === 'fail' && !okRow);
        var hitKw = !kw || r.textContent.toLowerCase().indexOf(kw) >= 0;
        var show = hitState && hitKw;
        r.style.display = show ? '' : 'none';
        if (show) empty = false;
      });
      em.style.display = empty ? 'block' : 'none';
    }
    q.addEventListener('input', applyFilter);
    var chips = tools.querySelectorAll('.f-chip');
    Array.prototype.forEach.call(chips, function (c) {
      c.addEventListener('click', function () {
        state = c.getAttribute('data-v');
        Array.prototype.forEach.call(chips, function (x) { x.classList.toggle('on', x === c); });
        applyFilter();
      });
    });
  });
  /* 全部展开 / 收起 */
  var btn = document.getElementById('foldAllBtn');
  if (btn) btn.addEventListener('click', function () {
    var secs = document.querySelectorAll('.fold-sec');
    var anyOpen = false;
    Array.prototype.forEach.call(secs, function (s) { if (!s.classList.contains('off')) anyOpen = true; });
    var open = !anyOpen;
    Array.prototype.forEach.call(secs, function (s) { s.classList.toggle('off', !open); });
    document.querySelectorAll('h2.fold').forEach(function (x) { x.classList.toggle('off', !open); });
    btn.textContent = open ? '全部收起 ▾' : '全部展开 ▸';
  });
})();
/* @110 底部栏阻尼回弹：滚动到页面最底部继续上滚/上拉时，底部栏跟手下沉（带阻尼），松手回弹 */
(function () {
  var bar = document.querySelector('.wrap.wide .actions');
  if (!bar) return;
  var dy = 0, pulling = false, settleT = 0, lastTouchY = 0, MAX = 46;
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function atBottom() {
    return window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2;
  }
  function setDy(v) {
    dy = Math.max(0, Math.min(MAX, v));
    bar.style.transform = 'translateY(' + dy.toFixed(1) + 'px)';
  }
  function settle() {
    pulling = false;
    bar.style.transition = reduceMotion ? 'transform .15s ease-out' : 'transform .5s cubic-bezier(.18,1.25,.4,1)';
    setDy(0);
    setTimeout(function () { if (!pulling) bar.style.transition = ''; }, 560);
  }
  function pull(amount) {
    if (!pulling) { pulling = true; bar.style.transition = 'transform 0s'; }
    setDy(dy + amount);
    clearTimeout(settleT);
    settleT = setTimeout(settle, 150);
  }
  window.addEventListener('wheel', function (e) {
    if (e.deltaY < 0 && atBottom()) { pull(Math.min(26, -e.deltaY) * 0.32); }
  }, { passive: true });
  window.addEventListener('touchstart', function (e) {
    if (e.touches && e.touches.length) lastTouchY = e.touches[0].clientY;
  }, { passive: true });
  window.addEventListener('touchmove', function (e) {
    if (!e.touches || !e.touches.length) return;
    var y = e.touches[0].clientY, d = y - lastTouchY;
    lastTouchY = y;
    if (d > 0 && atBottom()) { pull(d * 0.4); }
  }, { passive: true });
  window.addEventListener('touchend', settle, { passive: true });
  /* @111 触底脉冲：滚动到最底部瞬间轻弹一下（对称首页标题栏到顶呼出），800ms 节流防连发 */
  var wasBottom = false, lastPulse = 0;
  window.addEventListener('scroll', function () {
    var nowBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2;
    if (nowBottom && !wasBottom) {
      var t = Date.now();
      if (t - lastPulse > 800 && !reduceMotion) {
        lastPulse = t;
        bar.classList.remove('bar-pulse');
        void bar.offsetWidth;
        bar.classList.add('bar-pulse');
        setTimeout(function () { bar.classList.remove('bar-pulse'); }, 560);
      }
    }
    wasBottom = nowBottom;
  }, { passive: true });
})();
/* @108-fix 自定义下拉：分享链接改期档位 select 包壳（保留 select 做数据源零改逻辑，UI 全自定义） */
function buildCustomSelect(sel) {
  if (sel.closest(".sel-custom")) return;
  var wrap = document.createElement("div");
  wrap.className = "sel-custom";
  sel.parentNode.insertBefore(wrap, sel);
  wrap.appendChild(sel);
  var btn = document.createElement("button");
  btn.type = "button";
  btn.className = "sel-btn";
  btn.innerHTML = '<span class="sel-txt"></span><span class="sel-arrow">▾</span>';
  wrap.insertBefore(btn, sel);
  var list = document.createElement("div");
  list.className = "sel-list";
  list.hidden = true;
  wrap.appendChild(list);
  function syncTxt() {
    var o = sel.options[sel.selectedIndex];
    var v = o ? o.textContent : (sel.value || "请选择");
    var t = btn.querySelector(".sel-txt");
    if (t.textContent !== v) t.textContent = v;
  }
  function renderList() {
    list.innerHTML = "";
    for (var i = 0; i < sel.options.length; i++) {
      (function (opt) {
        var b = document.createElement("button");
        b.type = "button";
        b.className = "sel-opt" + (sel.selectedIndex === opt.index ? " on" : "");
        b.textContent = opt.textContent;
        b.addEventListener("click", function (e) {
          e.stopPropagation();
          sel.value = opt.value;
          syncTxt();
          list.hidden = true;
          btn.classList.remove("on");
          sel.dispatchEvent(new Event("change", { bubbles: true }));
        });
        list.appendChild(b);
      })(sel.options[i]);
    }
  }
  btn.addEventListener("click", function (e) {
    e.stopPropagation();
    document.querySelectorAll(".sel-list").forEach(function (l) { l.hidden = true; });
    document.querySelectorAll(".sel-btn.on").forEach(function (b) { b.classList.remove("on"); });
    if (list.hidden) {
      renderList();
      list.hidden = false;
      btn.classList.add("on");
      var r = btn.getBoundingClientRect();
      var w = Math.max(150, Math.round(r.width));
      list.style.left = Math.max(8, Math.min(r.left, window.innerWidth - 8 - w)) + "px";
      list.style.top = (r.bottom + 6) + "px";
      list.style.minWidth = w + "px";
      list.style.maxWidth = Math.min(300, window.innerWidth - 16) + "px";
    }
  });
  document.addEventListener("click", function (e) {
    if (!(e.target && e.target.closest && e.target.closest(".sel-custom"))) {
      list.hidden = true;
      btn.classList.remove("on");
    }
  });
  sel.style.display = "none";
  syncTxt();
}
document.querySelectorAll("select:not(.sel-custom select)").forEach(buildCustomSelect);
/* @108-fix 通行码脱敏：默认遮罩显示，👁 点击切换明文（值在 data-full/data-mask，复制不受影响） */
document.querySelectorAll(".eye-btn").forEach(function (b) {
  b.addEventListener("click", function (e) {
    e.stopPropagation();
    var td = b.closest("td");
    var c = td ? td.querySelector(".code[data-full]") : null;
    if (!c) return;
    var shown = c.getAttribute("data-shown") === "1";
    c.textContent = shown ? c.getAttribute("data-mask") : c.getAttribute("data-full");
    c.setAttribute("data-shown", shown ? "0" : "1");
    b.textContent = shown ? "👁" : "🙈";
    b.classList.toggle("on", !shown);
  });
});
/* @108-fix 行操作 AJAX 即时反馈：改期就地更新时间、吊销/删除整行淡出，按钮闪烁结果 + 底部 toast */
function adminToast(msg, kind) {
  var t = document.getElementById("admin-toast");
  if (!t) {
    t = document.createElement("div");
    t.id = "admin-toast";
    t.style.cssText = "position:fixed;left:50%;bottom:30px;transform:translateX(-50%);z-index:9999;padding:10px 18px;border-radius:10px;font-size:.86rem;opacity:0;pointer-events:none;transition:opacity .25s;background:var(--card);border:1px solid var(--border);color:var(--text);box-shadow:0 8px 28px rgba(0,0,0,.4);max-width:82vw";
    document.body.appendChild(t);
  }
  t.textContent = msg;
  t.style.borderColor = kind === "err" ? "var(--danger)" : "var(--ok)";
  t.style.opacity = "1";
  clearTimeout(adminToast._tm);
  adminToast._tm = setTimeout(function () { t.style.opacity = "0"; }, 2800);
}
function flashAdminBtn(btn, txt, kind) {
  if (!btn) return;
  var old = btn.textContent;
  btn.textContent = txt;
  btn.classList.add(kind === "err" ? "btn-flash-err" : "btn-flash-ok");
  btn.disabled = true;
  setTimeout(function () {
    btn.textContent = old;
    btn.classList.remove("btn-flash-ok", "btn-flash-err");
    btn.disabled = false;
  }, 1600);
}
function fmtAdminExp(ts) {
  if (!ts) return "长期有效";
  var d = new Date(ts * 1000);
  function p(n) { return (n < 10 ? "0" : "") + n; }
  return p(d.getMonth() + 1) + "-" + p(d.getDate()) + " " + p(d.getHours()) + ":" + p(d.getMinutes());
}
function fadeAdminRow(tr) {
  var tbl = tr.parentNode;
  tr.style.transition = "opacity .35s";
  tr.style.opacity = "0";
  setTimeout(function () {
    tr.remove();
    if (tbl && !tbl.querySelector("tr[data-share-id], tr[data-code-id]")) {
      var empty = document.createElement("tr");
      empty.innerHTML = "<td colspan='9' style='color:var(--sub)'>已清空，暂无条目</td>";
      tbl.appendChild(empty);
    }
  }, 380);
}
function bindAdminAjax(form) {
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var kind = form.getAttribute("data-ajax");
    var payload = {};
    new FormData(form).forEach(function (v, k) { payload[k] = v; });
    var btn = form.querySelector("button[type=submit], button:not([type])");
    if (btn) btn.disabled = true;
    fetch(form.getAttribute("action"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    }).then(function (r) { return r.json(); }).then(function (d) {
      if (btn) btn.disabled = false;
      if (!d.ok) {
        flashAdminBtn(btn, "失败 ✗", "err");
        adminToast(d.msg || "操作失败", "err");
        return;
      }
      var tr = form.closest("tr");
      if (kind === "share-revoke" || kind === "guest-revoke") {
        fadeAdminRow(tr);
        flashAdminBtn(btn, "已删除 ✓", "ok");
        adminToast(kind === "guest-revoke" ? "通行码已吊销，立即失效" : "分享已删除，链接立即失效", "ok");
      } else {
        if (tr) {
          var ec = tr.querySelector(".exp-cell");
          if (ec) {
            ec.innerHTML = fmtAdminExp(d.expires_at);
            ec.classList.add("cell-pulse");
            setTimeout(function () { ec.classList.remove("cell-pulse"); }, 1200);
          }
          if (kind === "guest-resched") {
            var sc = tr.querySelector(".status-cell");
            if (sc) sc.textContent = "生效中";
          }
        }
        flashAdminBtn(btn, "已更新 ✓", "ok");
        adminToast("有效期已更新：" + fmtAdminExp(d.expires_at), "ok");
      }
    }).catch(function () {
      if (btn) btn.disabled = false;
      flashAdminBtn(btn, "失败 ✗", "err");
      adminToast("网络异常，请重试", "err");
    });
  });
}
document.querySelectorAll("form[data-ajax]").forEach(bindAdminAjax);
"""

def _page(title: str, inner: str, wide: bool = False, fold_btn: bool = False) -> bytes:
    wide_cls = " wide" if wide else ""
    fold_btn_html = '<button type="button" class="fold-all-btn" id="foldAllBtn">全部收起 ▾</button>' if fold_btn else ""
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<link rel="icon" href="/favicon.png" type="image/png">
<style>
{_THEME_CSS}
* {{ box-sizing:border-box; }}
body {{ margin:0; background-color:var(--bg); color:var(--text); font-family:system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;
  background-image:
    repeating-linear-gradient(0deg, color-mix(in srgb, var(--accent) 1.2%, transparent) 0 1px, transparent 1px 4px),
    radial-gradient(1px 1px at 18% 22%, color-mix(in srgb, var(--text) 40%, transparent), transparent),
    radial-gradient(1px 1px at 64% 12%, color-mix(in srgb, var(--accent) 50%, transparent), transparent),
    radial-gradient(1.5px 1.5px at 82% 38%, color-mix(in srgb, var(--text) 32%, transparent), transparent),
    radial-gradient(1px 1px at 36% 62%, rgba(168,85,247,.38), transparent),
    radial-gradient(1px 1px at 52% 82%, color-mix(in srgb, var(--accent) 45%, transparent), transparent),
    radial-gradient(1.5px 1.5px at 12% 88%, color-mix(in srgb, var(--text) 30%, transparent), transparent),
    radial-gradient(1px 1px at 74% 70%, rgba(0,255,136,.32), transparent),
    radial-gradient(1px 1px at 42% 34%, color-mix(in srgb, var(--accent) 35%, transparent), transparent),
    linear-gradient(color-mix(in srgb, var(--accent) 2.5%, transparent) 1px,transparent 1px),
    linear-gradient(90deg,color-mix(in srgb, var(--accent) 2.5%, transparent) 1px,transparent 1px);
  background-size:
    auto, 220px 220px, 220px 220px, 220px 220px, 220px 220px, 220px 220px, 220px 220px, 220px 220px, 220px 220px,
    60px 60px, 60px 60px;
  min-height:100vh; }}
/* @52 五层科技氛围（同主页面）：顶部光晕 + 移动光带走伪元素，reduced-motion 关动画 */
body::before {{ content:''; position:fixed; inset:0; z-index:0; pointer-events:none;
  background:radial-gradient(640px 300px at 50% -120px, color-mix(in srgb, var(--accent) 10%, transparent), transparent); }}
body::after {{ content:''; position:fixed; left:0; right:0; top:-22%; height:150px; z-index:0; pointer-events:none;
  background:linear-gradient(180deg, transparent, color-mix(in srgb, var(--accent) 1.2%, transparent) 50%, transparent);
  animation:mentorBand 11s linear infinite; }}
@keyframes mentorBand {{ from {{ top:-22%; }} to {{ top:112%; }} }}
@media (prefers-reduced-motion:reduce) {{ body::after {{ animation:none; }} }}
.wrap {{ position:relative; z-index:1; max-width:460px; margin:0 auto; padding:56px 20px 40px; }}
/* @53 管理页宽版布局：登录 460px；管理页与罗盘主页同宽 1280px，底部留白给悬浮操作栏（不遮挡） */
.wrap.wide {{ max-width:1280px; padding:48px 24px 116px; }}
.brand {{ text-align:center; margin-bottom:28px; animation:brandIn .6s cubic-bezier(.22,1,.36,1) backwards; }}
@keyframes brandIn {{ from {{ opacity:0; transform:translateY(-8px); }} }}
.brand h1 {{ font-size:2rem; margin:10px 0 0; letter-spacing:2px; }}
.brand .slogan {{ color:var(--sub); font-size:.92rem; margin-top:6px; }}
.brand .en {{ color:var(--accent); font-size:.85rem; letter-spacing:3px; margin-left:8px; }}
/* @38 卡片语义色条（登录/管理 = 决策核心金）+ 入场动效 */
.card {{ background:var(--card); border:1px solid var(--border); border-left:3px solid var(--accent); border-radius:14px; padding:26px 24px; box-shadow:0 8px 32px rgba(0,0,0,.4); animation:cardIn .5s .08s cubic-bezier(.22,1,.36,1) backwards; }}
@keyframes cardIn {{ from {{ opacity:0; transform:translateY(14px); }} to {{ opacity:1; transform:none; }} }}
label {{ display:block; color:var(--sub); font-size:.85rem; margin-bottom:8px; }}
input[type=password] {{ width:100%; padding:12px 14px; border-radius:9px; border:1px solid var(--border);
  background:color-mix(in srgb, var(--accent) 4%, var(--card)); color:var(--text); font-size:.98rem; outline:none; transition:border-color .15s, box-shadow .2s; }}
input[type=password]:focus {{ border-color:var(--accent); box-shadow:0 0 0 3px color-mix(in srgb, var(--accent) 15%, transparent); }}
/* @43 密码可见性切换：眼睛按钮嵌在输入框右侧（不抢按钮全局样式） */
.pwd-wrap{{position:relative;}}
.pwd-wrap input{{padding-right:42px;}}
.pwd-eye{{position:absolute;right:5px;top:50%;width:32px;height:32px;margin:0;padding:0;border:none;background:none;
  display:flex;align-items:center;justify-content:center;border-radius:7px;cursor:pointer;color:var(--sub);
  transform:translateY(-50%);transition:color .15s, background .15s, transform .15s;}}
.pwd-eye:hover{{color:var(--accent);background:color-mix(in srgb, var(--accent) 10%, transparent);box-shadow:none;filter:none;transform:translateY(-50%);}}
.pwd-eye .eye-slash{{display:none;}}
.pwd-eye.on .eye{{display:none;}}
.pwd-eye.on .eye-slash{{display:block;}}
.slider-wrap{{margin-top:14px;}}
.sl-box{{position:relative;aspect-ratio:2/1;border:1px solid var(--border);border-radius:10px;overflow:hidden;background:var(--thead-bg);}}
.sl-bg{{position:absolute;inset:0;width:100%;height:100%;display:block;}}
.sl-piece{{position:absolute;top:0;left:0;width:13.75%;height:27.5%;pointer-events:none;border-radius:4px;box-shadow:0 2px 8px rgba(0,0,0,.5);transition:left .12s ease;}}
.sl-piece.ok{{opacity:0;transform:scale(1.15);transition:opacity .25s, transform .25s;}}
.sl-track{{position:relative;margin-top:10px;height:48px;border-radius:9px;border:1px solid var(--border);background:color-mix(in srgb, var(--accent) 4%, var(--card));touch-action:none;overflow:hidden;}}
.sl-fill{{position:absolute;top:0;left:0;height:100%;width:0;border-radius:8px 0 0 8px;background:linear-gradient(90deg,color-mix(in srgb, var(--accent) 18%, transparent),color-mix(in srgb, var(--accent) 42%, transparent));pointer-events:none;}}
.sl-fill.ok{{background:linear-gradient(90deg,rgba(74,222,128,.16),rgba(74,222,128,.38));}}
.sl-knob{{position:absolute;top:0;left:0;height:100%;width:13.75%;border-radius:8px;cursor:grab;display:flex;align-items:center;justify-content:center;color:#201a05;background:linear-gradient(135deg,#f9dd7d,#c98a12);user-select:none;-webkit-user-select:none;touch-action:none;}}
.sl-knob:active{{cursor:grabbing;}}
.sl-knob:focus-visible{{outline:none;box-shadow:inset 0 0 0 2px color-mix(in srgb, var(--accent) 55%, transparent);}}
.sl-knob.ok{{background:linear-gradient(135deg,#86efac,#16a34a);}}
.sl-knob.bad{{background:linear-gradient(135deg,#fca5a5,#dc2626);}}
/* @108-fix 移动端触控标准：滑块按钮最小 46px 宽（375/390px 屏下 13.75% 只有 39-41px，低于 iOS 44px 建议值） */
@media (max-width:560px){{ .sl-knob{{ min-width:46px; }} }}
.sl-hint{{color:var(--sub);font-size:.75rem;margin-top:8px;min-height:1.2em;}}
.sl-hint.drag{{color:var(--accent);}}
.sl-hint.ok{{color:var(--ok);}}
.sl-hint.bad{{color:var(--danger);}}
.sl-box.bad{{animation:slShake .4s;}}
.sl-box.ok{{border-color:rgba(74,222,128,.55);}}
.sl-box.ok .sl-bg{{opacity:.55;transition:opacity .3s;}}
.sl-box.loading::after{{content:"";position:absolute;inset:0;background:linear-gradient(105deg,transparent 40%,color-mix(in srgb, var(--accent) 14%, transparent) 50%,transparent 60%);animation:slScan 1.2s linear infinite;}}
@keyframes slShake{{0%,100%{{transform:translateX(0)}}20%{{transform:translateX(-6px)}}40%{{transform:translateX(6px)}}60%{{transform:translateX(-4px)}}80%{{transform:translateX(4px)}}}}
@keyframes slScan{{0%{{transform:translateX(-100%)}}100%{{transform:translateX(100%)}}}}
input[type=text] {{ width:100%; padding:12px 14px; border-radius:9px; border:1px solid var(--border);
  background:color-mix(in srgb, var(--accent) 4%, var(--card)); color:var(--text); font-size:.98rem; letter-spacing:3px; outline:none; text-transform:uppercase; transition:border-color .15s, box-shadow .2s; }}
input[type=text]:focus {{ border-color:var(--accent); box-shadow:0 0 0 3px color-mix(in srgb, var(--accent) 15%, transparent); }}
button {{ width:100%; margin-top:16px; padding:12px; border:none; border-radius:9px; cursor:pointer;
  background:linear-gradient(135deg,#f9dd7d,#c98a12); color:#201a05; font-size:1rem; font-weight:700;
  transition:transform .15s, box-shadow .2s, filter .2s; }}
button:hover {{ transform:translateY(-1px); filter:brightness(1.07); box-shadow:0 6px 18px rgba(201,138,18,.35); }}
button.ghost {{ background:transparent; border:1px solid var(--border); color:var(--text); font-weight:400; }}
button.ghost:hover {{ border-color:var(--accent); color:var(--accent); filter:none; box-shadow:none; }}
button.danger {{ background:transparent; border:1px solid rgba(248,113,113,.4); color:var(--danger); }}
button.danger:hover {{ background:rgba(248,113,113,.12); filter:none; box-shadow:none; }}
.msg {{ margin-top:14px; font-size:.88rem; border-radius:8px; padding:10px 12px; display:none; }}
.msg.show {{ display:block; animation:msgIn .3s ease backwards; }}
@keyframes msgIn {{ from {{ opacity:0; transform:translateY(-4px); }} }}
.msg.err {{ background:rgba(248,113,113,.12); color:#fca5a5; border:1px solid rgba(248,113,113,.3); }}
.msg.warn {{ background:rgba(251,191,36,.12); color:#fcd34d; border:1px solid rgba(251,191,36,.3); }}
.msg.ok {{ background:rgba(74,222,128,.12); color:#86efac; border:1px solid rgba(74,222,128,.3); }}
.tip {{ color:var(--sub); font-size:.8rem; text-align:center; margin-top:18px; }}
table {{ width:100%; border-collapse:collapse; font-size:.88rem; }}
th,td {{ text-align:left; padding:8px 10px; border-bottom:1px solid var(--border); }}
table tr:nth-child(even) td {{ background: rgba(127,140,160,.08); }}
th {{ color:var(--sub); font-weight:500; font-size:.8rem; }}
.code {{ font-family:ui-monospace,Menlo,monospace; color:var(--accent); letter-spacing:1px; }}
h2 {{ font-size:1.05rem; margin:26px 0 10px; color:var(--accent-2); }}
h2:first-of-type {{ margin-top:0; }}
a {{ color:var(--accent); }}
.actions {{ display:flex; gap:10px; }}
.actions button {{ width:auto; flex:1; }}
.actions a:hover {{ transform:translateY(-1px); transition:transform .15s; }}
/* @44 管理页分区折叠：h2 可点，分区默认展开，箭头随状态旋转 */
h2.fold {{ cursor:pointer; display:flex; align-items:center; gap:8px; }}
h2.fold .fold-arw {{ margin-left:4px; flex:0 0 auto; width:1em; height:1em; display:inline-flex; align-items:center; justify-content:center; opacity:.55; transition:transform .3s cubic-bezier(.4,0,.2,1); }}
h2.fold .fold-arw::before {{ content:""; width:.5em; height:.5em; margin-top:-.2em; border-right:1.6px solid currentColor; border-bottom:1.6px solid currentColor; transform:rotate(45deg); }}
h2.fold.off .fold-arw {{ transform:rotate(-90deg); }}
.fold-sec {{ transition:opacity .2s; }}
.fold-sec.off {{ display:none; }}
@media (prefers-reduced-motion: reduce) {{
  .brand, .card, .msg.show, .sl-box.bad, .sl-box.loading::after {{ animation:none; }}
  button:hover, .actions a:hover {{ transform:none; }}
  .sl-piece {{ transition:none; }}
}}
{_ADMIN_CSS}
</style><script>{_THEME_JS}</script></head><body><div class="wrap{wide_cls}">
<div class="brand">{_LOGO}<div class="brand-txt"><h1>谋定 <span class="en">MENTOR</span></h1>
<div class="slogan">先胜而后求战 · Win before you fight.</div></div>{fold_btn_html}</div>
{inner}
</div>
<script>
/* @44 管理页分区折叠：h2 点击收起/展开相邻分区 */
document.querySelectorAll('h2.fold').forEach(function (h) {{
  h.addEventListener('click', function () {{
    var sec = h.nextElementSibling;
    var off = false;
    if (sec && sec.classList) {{ sec.classList.toggle('off'); off = sec.classList.contains('off'); }}
    h.classList.toggle('off', off);
  }});
}});
{_ADMIN_JS}
</script>
</body></html>""".encode("utf-8")


_SLIDER_BLOCK = """<div class="slider-wrap">
<div class="sl-box" id="sl-box" title="点图换一张"><img class="sl-bg" id="sl-bg" alt="拼图背景">
<img class="sl-piece" id="sl-piece" alt="拼图块"></div>
<div class="sl-track" id="sl-track"><div class="sl-fill" id="sl-fill"></div><div class="sl-knob" id="sl-knob" title="按住拖动 · 聚焦后可用 ←→ 微调" tabindex="0" role="slider" aria-label="滑块验证" aria-valuemin="0" aria-valuemax="320" aria-valuenow="0"><svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg></div></div>
<div class="sl-hint" id="sl-hint">按住滑块，拖到缺口位置对齐</div>
<input type="hidden" name="slider_pass" id="slider-pass" value="">
</div>
<script>
(function () {
  var box = document.getElementById('sl-box'), bg = document.getElementById('sl-bg'),
      piece = document.getElementById('sl-piece'), track = document.getElementById('sl-track'),
      knob = document.getElementById('sl-knob'), hint = document.getElementById('sl-hint'),
      fill = document.getElementById('sl-fill'), pass = document.getElementById('slider-pass');
  var ok = false, dragging = false, trace = [], kActive = false;
  function setX(nx) {
    var range = track.clientWidth - knob.clientWidth;
    nx = Math.min(Math.max(nx, 0), range);
    knob.style.left = nx + 'px';
    piece.style.left = nx + 'px';
    fill.style.width = (nx + knob.clientWidth / 2) + 'px';
    knob.setAttribute('aria-valuenow', Math.round(nx));
  }
  function load() {
    ok = false; pass.value = ''; kActive = false;
    box.classList.remove('ok'); box.classList.remove('bad');
    knob.classList.remove('ok'); knob.classList.remove('bad');
    fill.classList.remove('ok'); piece.classList.remove('ok');
    box.classList.add('loading');
    hint.textContent = '按住滑块，拖到缺口位置对齐（点图可换新）';
    hint.className = 'sl-hint';
    fetch('/api/slider').then(function (r) { return r.json(); }).then(function (d) {
      box.classList.remove('loading');
      bg.src = 'data:image/svg+xml;base64,' + d.bg;
      piece.src = 'data:image/svg+xml;base64,' + d.piece;
      piece.style.top = (d.piece_top * box.clientWidth / 320) + 'px';
      setX(0);
    }).catch(function () {
      box.classList.remove('loading');
      hint.textContent = '加载失败，点图重试';
    });
  }
  knob.addEventListener('pointerdown', function (e) {
    if (ok) { return; }
    dragging = true; kActive = false;
    try { knob.setPointerCapture(e.pointerId); } catch (err) {}
    trace = [[performance.now(), e.clientX]];
    hint.className = 'sl-hint drag';
    e.preventDefault();
  });
  knob.addEventListener('pointermove', function (e) {
    if (!dragging) { return; }
    var t = performance.now();
    if (!trace.length || t - trace[trace.length - 1][0] >= 20) { trace.push([t, e.clientX]); }
    var rect = track.getBoundingClientRect();
    setX(e.clientX - rect.left - knob.clientWidth / 2);
  });
  function submit(x, tr) {
    fetch('/api/slider/check', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ x: x, box_w: box.clientWidth, trace: tr })
    }).then(function (r) { return r.json(); }).then(function (d) {
      if (d.ok) {
        ok = true;
        pass.value = d.pass;
        knob.classList.add('ok');
        fill.classList.add('ok');
        piece.classList.add('ok');
        box.classList.add('ok');
        /* @109 业内体验：密码已填则验证通过即自动进入；密码未填则提示待输密码 */
        var pwd = document.querySelector('input[name="password"]');
        if (pwd && pwd.value) {
          hint.textContent = '✓ 验证通过，正在进入…';
          hint.className = 'sl-hint ok';
          setTimeout(function () { if (pwd.form) { pwd.form.submit(); } }, 420);
        } else {
          hint.textContent = '✓ 拼图验证通过，输入密码后点击进入';
          hint.className = 'sl-hint ok';
        }
      } else {
        hint.textContent = (d.msg || '没对齐') + '，自动换新…';
        hint.className = 'sl-hint bad';
        knob.classList.add('bad');
        box.classList.add('bad');
        setTimeout(load, 650);
      }
    });
  }
  function finish(e) {
    if (!dragging) { return; }
    dragging = false;
    var t = performance.now();
    if (!trace.length || t - trace[trace.length - 1][0] >= 20) { trace.push([t, e.clientX]); }
    hint.classList.remove('drag');
    submit(parseFloat(piece.style.left) || 0, trace);
  }
  knob.addEventListener('pointerup', finish);
  knob.addEventListener('pointercancel', finish);
  /* 键盘微调：Tab 聚焦后 ←→ 每次 ±4px，Enter/Space 提交。
     轨迹合成：真实按键时刻逐点记录；提交时不足 4 点以 20ms 间隔补足、
     总时长不足 300ms 补末点（启发式仅区分机器瞬移，键盘为离散人类操作）。 */
  knob.addEventListener('keydown', function (e) {
    if (ok) { return; }
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight' || e.key === 'ArrowUp' || e.key === 'ArrowDown') {
      e.preventDefault();
      var dx = (e.key === 'ArrowRight' || e.key === 'ArrowDown') ? 4 : -4;
      if (!kActive) { kActive = true; trace = [[performance.now(), 0]]; }
      trace.push([performance.now(), 0]);
      setX((parseFloat(piece.style.left) || 0) + dx);
      hint.className = 'sl-hint drag';
      hint.textContent = '键盘微调中，按 Enter 确认位置';
    } else if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      if (!kActive) { kActive = true; trace = [[performance.now(), 0]]; }
      while (trace.length < 4) { trace.push([trace[trace.length - 1][0] + 20, 0]); }
      if (performance.now() - trace[0][0] < 300) { trace.push([trace[0][0] + 320, 0]); }
      hint.classList.remove('drag');
      kActive = false;
      submit(parseFloat(piece.style.left) || 0, trace);
    }
  });
  knob.addEventListener('blur', function () {
    if (!kActive) { return; }
    kActive = false;
    hint.classList.remove('drag');
    hint.textContent = '按住滑块，拖到缺口位置对齐（点图可换新）';
    hint.className = 'sl-hint';
  });
  box.addEventListener('click', function () { if (!ok && !dragging) { load(); } });
  load();
})();
</script>"""


_PWD_EYE = ('<button type="button" class="pwd-eye" aria-label="显示/隐藏密码" tabindex="-1">'
            '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" stroke-linejoin="round"><path class="eye" d="M2.5 12S5.7 6 12 6s9.5 6 9.5 6-3.2 6-9.5 6S2.5 12 2.5 12z"/>'
            '<circle class="eye" cx="12" cy="12" r="2.7"/><path class="eye-slash" d="M4.5 4.5l15 15"/></svg></button>')
_PWD_EYE_SCRIPT = """<script>
(function () {
  document.querySelectorAll('.pwd-eye').forEach(function (b) {
    b.addEventListener('click', function () {
      var i = b.parentElement.querySelector('input');
      var show = i.type === 'password';
      i.type = show ? 'text' : 'password';
      b.classList.toggle('on', show);
      i.focus();
    });
  });
})();
</script>"""


def _login_page(err: str = "", kind: str = "err", locked: str = "", last_fail: str = "", setup: bool = False) -> bytes:
    msg_html = ""
    if locked:
        msg_html = f'<div class="msg show warn">{locked}</div>'
    elif err:
        msg_html = f'<div class="msg show {kind}">{err}</div>'
    fail_html = f'<div class="tip">⚠️ 最近一次失败登录：{last_fail}</div>' if last_fail else ""
    if setup:
        inner = f"""<div class="card">
<h2 style="margin-top:0">首次启动 · 设置主密码</h2>
<form method="post" action="/api/login">
<label>主密码（至少 6 位，只存哈希不落明文）</label>
<span class="pwd-wrap"><input type="password" name="password" required autofocus minlength="6">{_PWD_EYE}</span>
<label style="margin-top:14px">再输一遍</label>
<span class="pwd-wrap"><input type="password" name="password2" required minlength="6">{_PWD_EYE}</span>
{_SLIDER_BLOCK}
<button>创建并进入 谋定</button></form>{msg_html}
{_PWD_EYE_SCRIPT}
</div>"""
    else:
        inner = f"""<div class="card">
<form method="post" action="/api/login">
<label>主密码 / 访客通行码</label>
<span class="pwd-wrap"><input type="password" name="password" required autofocus>{_PWD_EYE}</span>
{_SLIDER_BLOCK}
<button><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px"><rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/><circle cx="12" cy="15.5" r="1.3" fill="currentColor" stroke="none"/></svg> 进入 谋定</button></form>{msg_html}
<div class="tip">朋友来访请向管理员索取 30 分钟通行码（只读）。</div>{fail_html}
{_PWD_EYE_SCRIPT}
</div>"""
    return _page("谋定 · 登录", inner)


def _admin_page(codes, history, sessions, shares, bt_hist=None, backups=None, msg: str = "", kind: str = "ok") -> bytes:
    # @sec 安全态势区块（默认实时聚合，无需调用方传参）
    security = auth.attack_summary()
    sec_rows = ""
    seen_ips = set()
    for t in security.get("top_ips", []):
        lock_until = int(t.get("locked_until", 0))
        lock_cell = ('<span style="color:var(--danger)">已锁定</span>' if lock_until > time.time()
                     else '<span style="color:var(--sub)">—</span>')
        ip = str(t.get("ip", "—"))
        seen_ips.add(ip)
        sec_rows += (f"<tr><td>{ip}</td><td>{t.get('region','—')}</td><td>{t.get('fails')}</td>"
                     f"<td>{time.strftime('%m-%d %H:%M', time.localtime(int(t.get('last_ts',0))))}</td>"
                     f"<td>{lock_cell}</td>"
                     f"<td class='op-cell'><form method='post' action='/api/admin/unlock_ip' style='margin:0'>"
                     f"<input type='hidden' name='ip' value='{ip}'>"
                     f"<button style='margin:0;padding:4px 10px;font-size:.78rem;width:auto'>解锁</button></form></td></tr>")
    # @sec 被锁但 24h 内无失败记录的 IP（如跨窗口锁残留）也列出，主人必须看得到「谁被锁」
    for lk in auth.locked_ips():
        lk_ip = str(lk.get("ip", ""))
        if lk_ip in seen_ips:
            continue
        sec_rows += (f"<tr><td>{lk_ip}</td><td>—</td><td>0</td><td>—</td>"
                     f"<td><span style='color:var(--danger)'>已锁定</span></td>"
                     f"<td class='op-cell'><form method='post' action='/api/admin/unlock_ip' style='margin:0'>"
                     f"<input type='hidden' name='ip' value='{lk_ip}'>"
                     f"<button style='margin:0;padding:4px 10px;font-size:.78rem;width:auto'>解锁</button></form></td></tr>")
    mode_cell = ('<span style="color:var(--danger);font-weight:700">⚠ 保护模式</span>'
                 if security.get("mode") == "alert" else '<span style="color:var(--ok)">正常</span>')
    sec_hint = " · 建议核对来源并加强主密码" if security.get("mode") == "alert" else ""
    sec_block = f"""<h2 class="fold"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px"><path d="M12 3.5 19.5 7v5c0 4.6-3.2 7.6-7.5 9-4.3-1.4-7.5-4.4-7.5-9V7z"/><path d="M12 8v4.2M12 15.6v.2"/></svg> 安全态势<span class="fold-arw"></span></h2>
<div class="fold-sec">
<div style="margin-bottom:10px">最近 24 小时失败登录 <b>{security.get('fails_24h', 0)}</b> 次 · {mode_cell}{sec_hint}</div>
<table><tr><th>来源 IP</th><th>位置</th><th>失败次数</th><th>最近时间</th><th>锁定</th><th class='op-cell'>操作</th></tr>{sec_rows or "<tr><td colspan='6' style='color:var(--sub)'>近期无失败登录，一切平静</td></tr>"}</table>
</div>
"""
    msg_html = f'<div class="msg show {kind}">{msg}</div>' if msg else ""
    issue_ttl_sel = "".join(
        f"<option value='{k}' {'selected' if k == '30m' else ''}>{v}</option>"
        for k, v in _ISSUE_TTL_LABEL.items())
    codes_rows = ""
    for c in codes:
        exp = float(c.get("expires_at", 0))
        status = "生效中" if time.time() < exp else "已过期"
        # @107 明文留档 + @108-fix 默认脱敏：列表常显遮罩（防肩窥），👁 点击切换明文，复制始终可用
        full = c.get("code")
        if full:
            mask = full[:3] + "•••"
            code_cell = (f"<span class='code' data-full='{full}' data-mask='{mask}' data-shown='0'>{mask}</span>"
                         f"<button type='button' class='copy-btn' data-copy='{full}'>复制</button>"
                         f"<button type='button' class='eye-btn' title='显示 / 隐藏完整通行码'>👁</button>")
        else:
            code_cell = f"<span class='code'>•••• {c.get('suffix','??')}</span>"
        # @108-fix 单个通行码改期：默认 30 分钟档位（与签发默认一致），AJAX 提交后就地更新时间与状态
        cid = c.get("id") or str(c.get("created_at", 0))
        best = "30m"
        resched_sel = "".join(
            f"<option value='{k}' {'selected' if k == best else ''}>{v}</option>"
            for k, v in _ISSUE_TTL_LABEL.items())
        codes_rows += (f"<tr data-code-id='{cid}'><td>{code_cell}</td>"
                       f"<td class='status-cell'>{status}</td>"
                       f"<td class='exp-cell'>{time.strftime('%m-%d %H:%M', time.localtime(exp))}</td>"
                       f"<td class='op-cell' style='white-space:nowrap'>"
                       f"<form method='post' action='/api/admin/guest_update_expiry' data-ajax='guest-resched' style='margin:0;display:inline-flex;gap:4px;vertical-align:middle'>"
                       f"<input type='hidden' name='code_id' value='{cid}'>"
                       f"<select name='ttl' style='margin:0;padding:4px 6px;font-size:.78rem;width:auto'>{resched_sel}</select>"
                       f"<button style='margin:0;padding:5px 10px;font-size:.78rem;width:auto'>改期</button></form>"
                       f"<form method='post' action='/api/admin/revoke_guest' data-ajax='guest-revoke' style='margin:0 0 0 6px;display:inline-flex;vertical-align:middle'>"
                       f"<input type='hidden' name='code_id' value='{cid}'>"
                       f"<button class='danger' style='margin:0;padding:5px 12px;font-size:.78rem;width:auto'>吊销</button>"
                       f"</form></td></tr>")
    _REASON_TXT = {"bad-password": "密码错", "bad-slider": "拼图未过"}
    hist_rows = ""
    for e in history[:30]:
        t = time.strftime("%m-%d %H:%M", time.localtime(int(float(e.get("ts", 0)))))
        role = {"admin": "主密码", "guest": "访客", "failed": "失败"}.get(e.get("role", ""), e.get("role", ""))
        ok = '<span style="color:var(--ok)">✓</span>' if e.get("success") else '<span style="color:var(--danger)">✗</span>'
        hist_rows += (f"<tr><td>{t}</td><td>{ok} {role}</td><td>{e.get('region','—')}</td>"
                      f"<td>{e.get('ip','—')}</td><td>{_REASON_TXT.get(e.get('reason',''), '—')}</td></tr>")
    sess_rows = ""
    for s in sessions:
        t = time.strftime("%m-%d %H:%M", time.localtime(int(float(s.get("created_at", 0)))))
        sess_rows += (f"<tr><td>{t}</td><td>访客</td><td>{s.get('region','—')}</td>"
                      f"<td>{s.get('ip','—')}</td></tr>")
    share_rows = ""
    for s in shares:
        sid = str(s.get("id", ""))
        n = len(s.get("messages") or []) if s.get("v") == 2 else 1
        ttl = str(s.get("ttl") or "forever")
        exp = s.get("expires_at")
        if isinstance(exp, (int, float)) and exp > 0:
            exp_txt = time.strftime("%m-%d %H:%M", time.localtime(float(exp)))
            if time.time() > float(exp):
                exp_txt = "<span style='color:var(--danger)'>已过期 " + exp_txt + "</span>"
        else:
            exp_txt = "长期有效"
        ttl_sel = "".join(
            f"<option value='{k}' {'selected' if k == ttl else ''}>{v}</option>"
            for k, v in _SHARE_TTL_LABEL.items())
        share_rows += (f"<tr data-share-id='{sid}'><td><a href='/share/{sid}' target='_blank' rel='noopener'>/share/{sid}</a></td>"
                       f"<td>{s.get('chat_title','')}</td><td>{n} 条</td><td class='exp-cell'>{exp_txt}</td><td>{s.get('created_at','')}</td>"
                       f"<td class='op-cell' style='white-space:nowrap'>"
                       f"<form method='post' action='/api/share/update_expiry' data-ajax='share-resched' style='margin:0;display:inline-flex;gap:4px;vertical-align:middle'>"
                       f"<input type='hidden' name='id' value='{sid}'>"
                       f"<select name='ttl' style='margin:0;padding:4px 6px;font-size:.8rem;width:auto'>{ttl_sel}</select>"
                       f"<button style='margin:0;padding:5px 10px;font-size:.8rem;width:auto'>改期</button></form>"
                       f"<form method='post' action='/api/share/revoke' data-ajax='share-revoke' style='margin:0 0 0 6px;display:inline-flex;vertical-align:middle'>"
                       f"<input type='hidden' name='id' value='{sid}'>"
                       f"<button class='danger' style='margin:0;padding:5px 12px;font-size:.8rem;width:auto'>删除</button>"
                       f"</form></td></tr>")
    bt_rows = ""
    for x in (bt_hist or [])[:20]:
        fname = str(x.get("file", ""))
        # @108-fix 操作统一收拢最右列：打开 + 删除同行并排
        bt_rows += (f"<tr><td>{x.get('at','—')}</td>"
                    f"<td>{x.get('range','') or '—'}</td><td>{x.get('ret','') or '—'}</td>"
                    f"<td class='op-cell' style='white-space:nowrap'><a href='/outputs/backtest-history/{fname}' target='_blank' rel='noopener'>打开</a>"
                    f"<form method='post' action='/api/backtest-history/delete' style='margin:0 0 0 8px;display:inline-flex;vertical-align:middle'>"
                    f"<input type='hidden' name='file' value='{fname}'>"
                    f"<button class='danger' style='margin:0;padding:5px 12px;font-size:.8rem;width:auto'>删除</button>"
                    f"</form></td></tr>")
    bak_rows = "".join(f"<tr><td>{b}</td></tr>" for b in (backups or []))
    inner = f"""<div class="card">
{msg_html}{sec_block}<h2 class="fold"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px"><circle cx="8" cy="15.5" r="4.2"/><path d="M11 12.5 20.5 3"/><path d="m15.5 6 2.5 2.5M18.5 3l2.5 2.5"/></svg> 访客通行码<span class="fold-arw"></span></h2>
<div class="fold-sec">
<form method="post" action="/api/admin/issue_guest" style="margin:0 0 14px;display:flex;align-items:center;gap:8px">
<select name="ttl" style="margin:0;padding:4px 6px;font-size:.8rem;width:auto">{issue_ttl_sel}</select>
<button style="margin:0">签发通行码（只读）</button></form>
<table><tr><th>访客码</th><th>状态</th><th>有效期</th><th class='op-cell'>操作</th></tr>{codes_rows or "<tr><td colspan='4' style='color:var(--sub)'>暂无通行码</td></tr>"}</table>
</div>
<h2 class="fold"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3.2 2"/></svg> 最近登录<span class="fold-arw"></span></h2>
<div class="fold-sec"><table><tr><th>时间</th><th>结果</th><th>位置</th><th>IP</th><th>原因</th></tr>{hist_rows}</table></div>
<h2 class="fold"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" style="vertical-align:-2px"><circle cx="12" cy="12" r="1.6" fill="currentColor" stroke="none"/><path d="M8.4 8.4a5.1 5.1 0 0 0 0 7.2M15.6 8.4a5.1 5.1 0 0 1 0 7.2M5.5 5.5a9.2 9.2 0 0 0 0 13M18.5 5.5a9.2 9.2 0 0 1 0 13"/></svg> 活跃会话<span class="fold-arw"></span></h2>
<div class="fold-sec"><table><tr><th>登录时间</th><th>角色</th><th>位置</th><th>IP</th></tr>{sess_rows}</table></div>
<h2 class="fold"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px"><circle cx="17.5" cy="5.5" r="2.6"/><circle cx="6.5" cy="12" r="2.6"/><circle cx="17.5" cy="18.5" r="2.6"/><path d="m8.9 10.8 6.2-3.6M8.9 13.2l6.2 3.6"/></svg> 分享链接<span class="fold-arw"></span></h2>
<div class="fold-sec"><table><tr><th>链接</th><th>会话</th><th>消息</th><th>有效期</th><th>创建时间</th><th class='op-cell'>操作</th></tr>{share_rows or "<tr><td colspan='6' style='color:var(--sub)'>暂无分享（在会话头部点「分享」按钮生成）</td></tr>"}</table></div>
<h2 class="fold"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px"><path d="M3.5 12a8.5 8.5 0 1 0 2.5-6"/><path d="M3.5 3.5V9H9"/><path d="M12 8v4.2l3 1.8"/></svg> 回测历史{_dir_action("bt")}<span class="fold-arw"></span></h2>
<div class="fold-sec"><table><tr><th>生成时间</th><th>回测区间</th><th>总收益</th><th class='op-cell'>操作</th></tr>{bt_rows or "<tr><td colspan='4' style='color:var(--sub)'>暂无回测历史（管理端跑过一次回测后自动留档 20 份）</td></tr>"}</table></div>
<h2 class="fold"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px"><rect x="3.5" y="4" width="17" height="5" rx="1.2"/><path d="M5.5 9v9.5a1.5 1.5 0 0 0 1.5 1.5h10a1.5 1.5 0 0 0 1.5-1.5V9"/><path d="M10 13.5h4"/></svg> 数据备份{_dir_action("backup")}<span class="fold-arw"></span></h2>
<div class="fold-sec"><table><tr><th>备份文件（backup/ 每类最多 3 份，不对外暴露）</th></tr>{bak_rows or "<tr><td style='color:var(--sub)'>暂无备份（修改数据后自动生成）</td></tr>"}</table></div>
</div>
<div class="actions">
<a href="/mentor.html" style="flex:1;text-align:center;padding:12px;border:1px solid var(--border);border-radius:9px;text-decoration:none">← 回到谋定</a>
<a href="/api/logout" style="flex:1;text-align:center;padding:12px;border:1px solid rgba(248,113,113,.4);border-radius:9px;text-decoration:none;color:var(--danger)">退出登录</a>
</div>"""
    return _page("谋定 · 管理", inner, wide=True, fold_btn=True)


# ══════════════════ AI 会话（云部署：服务端模型清单 + 多用户会话存储） ══════════════════
# 模型清单在 config.yaml ai.models（顺序 = 自动降级顺序），API Key 只从环境变量读、绝不外发；
# 会话历史按登录主体分文件存 data/ai_chats/（admin 一份 / 每个 guest 槽一份，不出静态服务）。
AI_CHAT_DIR = DATA_DIR / "ai_chats"
AI_CHAT_MAX = 30          # 每主体最多会话数（超出裁最旧）
AI_CHAT_MSG_MAX = 400     # 每会话最多消息条数（超出裁最旧）
_CHAT_MAX_INPUT = 1 * 1024 * 1024
_CHAT_MAX_OUTPUT = 2 * 1024 * 1024
_CHAT_TIMEOUT = 25        # 上游连接/单次读超时（秒）
_CHAT_IDLE = 180          # 流式空闲超时（秒）
SHARE_DIR = ROOT / "outputs" / "share"   # 消息分享快照（匿名只读页数据源，撤销即删）
_SHARE_TTLS = {"7d": 7 * 86400, "30d": 30 * 86400, "forever": None}   # 分享有效期档位（forever=长期有效）
_SHARE_TTL_LABEL = {"7d": "7 天", "30d": "30 天", "forever": "长期有效"}
# @108-fix 通行码签发时长档位（白名单映射秒数；非法 key 回落 30 分钟）
_ISSUE_TTLS = {"15m": 900, "30m": 1800, "1h": 3600, "2h": 7200, "6h": 21600, "12h": 43200, "1d": 86400, "7d": 604800}
_ISSUE_TTL_LABEL = {"15m": "15 分钟", "30m": "30 分钟", "1h": "1 小时", "2h": "2 小时", "6h": "6 小时", "12h": "12 小时", "1d": "1 天", "7d": "7 天"}
_SHARE_MAX_MSGS = 50   # 单次分享最多消息条数


def _ai_models_from_yaml():
    """读 config.yaml ai 段模型清单；兼容旧单模型平铺字段。"""
    try:
        cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8")) or {}
    except Exception:
        return []
    ai = cfg.get("ai") or {}
    models = ai.get("models")
    if not isinstance(models, list) or not models:
        if ai.get("model"):
            return [{"name": str(ai.get("provider") or ai["model"]), "model": str(ai["model"]),
                     "base_url": str(ai.get("base_url", "")),
                     "api_key_env": str(ai.get("api_key_env", "")),
                     "enabled": bool(ai.get("enabled", True))}]
        return []
    out = []
    for m in models:
        if not isinstance(m, dict) or not m.get("model"):
            continue
        out.append({"name": str(m.get("name") or m["model"]), "model": str(m["model"]),
                    "base_url": str(m.get("base_url", "")),
                    "api_key_env": str(m.get("api_key_env", "")),
                    "enabled": bool(m.get("enabled", True))})
    return out


def _chat_endpoint(m):
    """拼接 OpenAI 兼容端点：base_url 已以 /chat/completions 结尾则直用，否则补全。"""
    bu = str(m.get("base_url", "")).rstrip("/")
    return bu if bu.endswith("/chat/completions") else bu + "/chat/completions"


def _ssl_context():
    """系统 CA 链补全：macOS framework Python 的默认 CA 常缺失中间证书，导致上游
    TLS 验证失败；探测系统证书捆绑文件加载（保持证书验证开启，不禁用校验）。"""
    for caf in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt"):
        if os.path.exists(caf):
            return ssl.create_default_context(cafile=caf)
    return ssl.create_default_context()


def _try_model_stream(m, payload):
    """向单个模型发流式请求，产出 delta 文本；失败抛异常。"""
    headers = {"Content-Type": "application/json"}
    key = os.environ.get(m.get("api_key_env", ""), "")
    if key.strip():
        headers["Authorization"] = "Bearer " + key.strip()
    req = urllib.request.Request(_chat_endpoint(m), data=json.dumps(payload).encode("utf-8"),
                                 headers=headers, method="POST")
    resp = urllib.request.urlopen(req, timeout=_CHAT_TIMEOUT, context=_ssl_context())
    last_active = time.time()
    for raw in resp:
        last_active = time.time()
        line = raw.decode("utf-8", "replace").strip()
        if not line.startswith("data:"):
            continue
        body = line[5:].strip()
        if body == "[DONE]":
            return
        try:
            obj = json.loads(body)
        except json.JSONDecodeError:
            continue
        choices = obj.get("choices") or []
        if not choices:
            continue
        delta = (choices[0].get("delta") or {}).get("content")
        if delta:
            yield delta
        if time.time() - last_active > _CHAT_IDLE:
            raise TimeoutError("上游流式空闲超时")


def _ai_chat_file(role, sid):
    """按登录主体定位会话文件：admin 一份；guest 每登录槽一份（token hash 隔离）。"""
    if role == "admin":
        return AI_CHAT_DIR / "admin.json"
    h = hashlib.sha256(sid.encode("utf-8")).hexdigest()[:16]
    return AI_CHAT_DIR / f"guest-{h}.json"


def _trim_chats(chats):
    """容量裁剪：会话数与消息数超限裁最旧，防无限膨胀。"""
    out = []
    for c in chats[:AI_CHAT_MAX]:
        if not isinstance(c, dict):
            continue
        msgs = c.get("messages")
        if isinstance(msgs, list) and len(msgs) > AI_CHAT_MSG_MAX:
            c = dict(c)
            c["messages"] = msgs[-AI_CHAT_MSG_MAX:]
        out.append(c)
    return out


def _load_chats_file(path):
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        return d.get("chats") if isinstance(d, dict) else []
    except Exception:
        return []


# ══════════════════ 消息分享（选中单条消息生成匿名只读链接，仅 admin 可创建/撤销） ══════════════════
# 快照存 outputs/share/{id}.json：运行时产物（不随包分发），撤销即删、链接立即 404。
_SHARE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{4,64}$")


def _list_shares():
    """管理页分享清单：读 outputs/share/*.json（新→旧），坏文件跳过。"""
    out = []
    if not SHARE_DIR.exists():
        return out
    for p in SHARE_DIR.glob("*.json"):
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(rec, dict) and rec.get("id"):
                out.append(rec)
        except Exception:
            continue
    out.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
    return out


def _share_escape(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _share_para(seg):
    """非代码段：还原行内 `code`，按空行分段，段内换行转 <br>。"""
    seg = re.sub(r"`([^`]*)`", r"<code>\1</code>", seg)
    blocks = []
    for chunk in seg.split("\n\n"):
        if not chunk.strip():
            continue
        blocks.append("<p>" + chunk.replace("\n", "<br>") + "</p>")
    return "".join(blocks)


def _share_body(text):
    """轻量 Markdown 渲染（无第三方库）：先全转义，再按 ``` 围栏切块——围栏内容进
    <pre><code>，其余走 _share_para；未闭合围栏按代码块处理。"""
    escaped = _share_escape(text)
    out, buf, fence = [], [], False
    for seg in re.split(r"(```)", escaped):
        if seg == "```":
            if fence:
                out.append("<pre><code>" + "".join(buf) + "</code></pre>")
                buf, fence = [], False
            else:
                if buf:
                    out.append(_share_para("".join(buf)))
                    buf = []
                fence = True
        else:
            buf.append(seg)
    tail = "".join(buf)
    if fence:
        out.append("<pre><code>" + tail + "</code></pre>")
    elif tail:
        out.append(_share_para(tail))
    return "".join(out)


SHARE_PAGE_TMPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>__TITLE__ · 谋定分享</title>
<link rel="icon" href="/favicon.png" type="image/png">
<style>
/* @108 七套主题变量（与首页同源）+ 跨主题过渡；启动读全局 key 跟随 */
:root,[data-theme="night-gold"]{--bg:#0a1929;--card:#0b1e37;--border:#0f3350;--tx:#f8fafc;--sub:#94a3b8;--acc:#f0b90b}
[data-theme="tech-blue"]{--bg:#06121f;--card:#08243a;--border:#0b3a5e;--tx:#e6fbff;--sub:#7ea8bd;--acc:#00e5ff}
[data-theme="warm-gold"]{--bg:#191309;--card:#261d10;--border:#453218;--tx:#fdf6e9;--sub:#b09c7e;--acc:#e8a33d}
[data-theme="mint"]{--bg:#eef4f1;--card:#ffffff;--border:#c9dcd1;--tx:#1a2e26;--sub:#5b6f66;--acc:#0ea371}
[data-theme="paper"]{--bg:#f6f7f9;--card:#ffffff;--border:#dfe3ea;--tx:#17233a;--sub:#5b6b84;--acc:#2563eb}
[data-theme="bull-red"]{--bg:#150a0d;--card:#221014;--border:#4a1f26;--tx:#fdf2f2;--sub:#b98b90;--acc:#e53935}
[data-theme="terminal"]{--bg:#060906;--card:#0c100c;--border:#1f2b1f;--tx:#e9f2e9;--sub:#8fa38f;--acc:#ffb000}
body,.card,.head,.body,.foot,.brand,.msg{transition:background-color .4s cubic-bezier(.4,0,.2,1),color .4s cubic-bezier(.4,0,.2,1),border-color .4s cubic-bezier(.4,0,.2,1)}
html.theme-instant,html.theme-instant *{transition:none!important}
[data-theme="mint"] .card,[data-theme="paper"] .card{box-shadow:0 3px 14px rgba(15,30,25,.07)}
*{box-sizing:border-box;margin:0;padding:0}
body{background-color:var(--bg);color:var(--tx);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;min-height:100vh;padding:32px 16px 48px;background-image:repeating-linear-gradient(0deg,color-mix(in srgb,var(--acc) 1.2%,transparent) 0 1px,transparent 1px 4px),radial-gradient(1px 1px at 18% 22%,rgba(255,255,255,.28),transparent),radial-gradient(1px 1px at 64% 12%,color-mix(in srgb,var(--acc) 35%,transparent),transparent),radial-gradient(1.5px 1.5px at 82% 38%,rgba(255,255,255,.2),transparent),radial-gradient(1px 1px at 36% 62%,rgba(168,85,247,.28),transparent),radial-gradient(1px 1px at 52% 82%,color-mix(in srgb,var(--acc) 32%,transparent),transparent),radial-gradient(1.5px 1.5px at 12% 88%,rgba(255,255,255,.2),transparent),radial-gradient(1px 1px at 74% 70%,rgba(0,255,136,.22),transparent),radial-gradient(1px 1px at 42% 34%,color-mix(in srgb,var(--acc) 25%,transparent),transparent),radial-gradient(640px 300px at 50% -120px,color-mix(in srgb,var(--acc) 8%,transparent),transparent),linear-gradient(color-mix(in srgb,var(--acc) 2.5%,transparent) 1px,transparent 1px),linear-gradient(90deg,color-mix(in srgb,var(--acc) 2.5%,transparent) 1px,transparent 1px);background-size:auto,220px 220px,220px 220px,220px 220px,220px 220px,220px 220px,220px 220px,220px 220px,220px 220px,auto,60px 60px,60px 60px}
.wrap{max-width:760px;margin:0 auto}
.brand{display:flex;align-items:center;gap:10px;color:var(--sub);font-size:.85rem;margin-bottom:20px}
.brand .dot{width:10px;height:10px;border-radius:50%;background:var(--acc);box-shadow:0 0 12px var(--acc)}
.card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:26px 28px}
.head{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:4px}
.head .who{font-weight:700;font-size:1.05rem}
.head .who.user{color:#7fb7ff}
.head .who.bot{color:var(--acc)}
.head .model{font-size:.78rem;color:var(--sub);background:color-mix(in srgb,var(--acc) 8%,transparent);border:1px solid var(--border);padding:2px 10px;border-radius:999px}
.head .time{margin-left:auto;font-size:.75rem;color:var(--sub)}
.body{margin-top:16px;line-height:1.75;font-size:.98rem;word-break:break-word}
.body p{margin:0 0 12px}
.body code{background:color-mix(in srgb,var(--acc) 10%,transparent);border:1px solid var(--border);border-radius:6px;padding:1px 7px;font-size:.88em;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:var(--tx)}
.body pre{background:color-mix(in srgb,var(--acc) 6%,var(--bg));border:1px solid var(--border);border-radius:10px;padding:14px 16px;overflow-x:auto;margin:0 0 14px}
.body pre code{background:none;border:none;padding:0;font-size:.88rem;color:var(--tx)}
.msg+.msg{border-top:1px dashed var(--border);margin-top:26px;padding-top:24px}
.foot{text-align:center;color:var(--sub);font-size:.75rem;margin-top:26px;line-height:1.8}
.foot a{color:var(--sub)}
@media (max-width:560px){.card{padding:20px 16px}body{padding:20px 10px 40px}}
</style>
</head>
<body>
<div class="wrap">
<div class="brand"><span class="dot"></span>谋定 · 消息分享</div>
<div class="card">
__MSGS__
</div>
<div class="foot">此页为会话「__TITLE__」的 __N__ 条消息只读快照 · __EXP__<br><a href="/">打开「谋定」投资罗盘查看完整会话</a></div>
</div>
<script>__THEME_JS__</script>
</body>
</html>
"""


def _share_page(rec) -> bytes:
    """独立分享页：夜主题深色卡片 + 消息快照（多消息），匿名只读、无外部资源依赖。"""
    title = _share_escape(rec.get("chat_title") or "谋定会话")
    msgs = rec.get("messages")
    if not isinstance(msgs, list) or not msgs:
        # 兼容旧 v1 单消息记录
        msgs = [{"role": rec.get("role"), "content": rec.get("content", ""),
                 "at": rec.get("at"), "modelName": rec.get("model_name")}]
    blocks = []
    for m in msgs:
        if not isinstance(m, dict):
            continue
        role_name = "谋定 AI" if m.get("role") == "assistant" else "提问者"
        role_cls = "bot" if m.get("role") == "assistant" else "user"
        model = _share_escape(m.get("modelName") or m.get("model_name") or "")
        model_html = f"<span class='model'>{model}</span>" if model.strip() else ""
        t = _share_escape(m.get("at") or "")
        body = _share_body(m.get("content") or "")
        blocks.append(
            "<div class='msg'><div class='head'><span class='who {rcls}'>{rname}</span>{mh}"
            "<span class='time'>{t}</span></div><div class='body'>{b}</div></div>".format(
                rcls=role_cls, rname=role_name, mh=model_html, t=t, b=body))
    exp = rec.get("expires_at")
    if isinstance(exp, (int, float)) and exp > 0:
        exp_txt = "有效期至 " + time.strftime("%Y-%m-%d %H:%M", time.localtime(float(exp)))
    else:
        exp_txt = "长期有效"
    html = (SHARE_PAGE_TMPL.replace("__TITLE__", title).replace("__MSGS__", "".join(blocks))
            .replace("__N__", str(len(blocks))).replace("__EXP__", exp_txt)
            .replace("__THEME_JS__", _THEME_JS))
    return html.encode("utf-8")


def _share_missing() -> bytes:
    """分享 404 页：链接不存在或已被撤销。"""
    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>分享不存在 · 谋定</title>
<link rel="icon" href="/favicon.png" type="image/png">
<style>
__SHARE_ERR_CSS__
</style>
</head>
<body>
<div class="box"><div class="big">404</div>
<div>分享不存在或已被撤销</div>
<div class="sub">如需查看，请向分享人索取新的链接</div></div>
<script>__THEME_JS__</script>
</body>
</html>
"""
    html = html.replace("__SHARE_ERR_CSS__", _SHARE_ERR_CSS).replace("__THEME_JS__", _THEME_JS)
    return html.encode("utf-8")


def _share_expired() -> bytes:
    """分享过期页：链接存在但已超过有效期。"""
    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>分享已过期 · 谋定</title>
<link rel="icon" href="/favicon.png" type="image/png">
<style>
__SHARE_ERR_CSS__
</style>
</head>
<body>
<div class="box"><div class="big">已过期</div>
<div>这条分享已超过有效期</div>
<div class="sub">如需继续查看，请向分享人索取新的链接</div></div>
<script>__THEME_JS__</script>
</body>
</html>
"""
    html = html.replace("__SHARE_ERR_CSS__", _SHARE_ERR_CSS).replace("__THEME_JS__", _THEME_JS)
    return html.encode("utf-8")


# ══════════════════ HTTP Handler ══════════════════

class Handler(BaseHTTPRequestHandler):
    server_version = "mentor-deploy/1.0"

    # ---- 工具 ----
    def _json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json_err(self, code, msg):
        self._json({"ok": False, "error": msg}, code)

    def _html_bytes(self, data: bytes, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")  # @95 页面级防缓存：手机 WebView 不复用旧页面
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, loc):
        self.send_response(302)
        self.send_header("Location", loc)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _cookie(self, name):
        for part in self.headers.get("Cookie", "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == name and v:
                return v
        return ""

    def _role(self):
        sid = self._cookie("px_sid")
        if not sid:
            return None
        try:
            return auth.validate_session(sid)
        except Exception:
            return None

    def _ip(self):
        try:
            return self.client_address[0]
        except Exception:
            return ""

    def _ua(self):
        return self.headers.get("User-Agent", "") or ""

    def _region(self, ip):
        try:
            return geoip.ip_region(ip) or ""
        except Exception:
            return ""

    def _body_json(self) -> dict | None:
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0 or length > 2 * 1024 * 1024:
            self._json_err(400, "空请求体或超过 2MB")
            return None
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception as e:
            self._json_err(400, f"JSON 解析失败: {e}")
            return None

    def _body_form(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8") if length > 0 else ""
        return dict(urllib.parse.parse_qsl(raw))

    # ---- 守卫 ----
    def _require(self, role: str | None) -> bool:
        """role=None 表示任意登录用户；'admin' 表示仅管理员。未通过则发 302/JSON 拒绝。"""
        r = self._role()
        if not r:
            self._redirect("/login")
            return False
        if role == "admin" and r != "admin":
            self._json_err(403, "访客只读，无此权限")
            return False
        return True

    # ---- 路由 ----
    def do_GET(self):
        rel = self.path.split("?")[0].lstrip("/")
        if rel.startswith("backup/"):
            self._json_err(404, "备份目录不对 HTTP 暴露")
            return
        if rel == "api/slider":
            sid, gap_x, gap_y = _issue_slider()
            shape = random.choice(_SHAPES)
            rot = 0.0 if shape == "round" else random.uniform(0, 360)
            body = json.dumps({"ok": True,
                               "bg": base64.b64encode(_slider_bg_svg(gap_x, gap_y, shape, rot).encode("utf-8")).decode("ascii"),
                               "piece": base64.b64encode(_slider_piece_svg(shape, rot).encode("utf-8")).decode("ascii"),
                               "piece_top": gap_y - _PIECE / 2}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Set-Cookie", f"px_slider={sid}; path=/api/slider; max-age={_SLIDER_TTL}; SameSite=Lax")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if rel == "login":
            self._serve_login()
            return
        if rel.startswith("share/"):
            # 消息分享页：匿名可看（不要求登录），仅该条消息快照
            self._serve_share_page(rel[6:])
            return
        if rel == "mentor.html" or rel == "":
            if not self._require(None):
                return
            self._html_bytes(_serve_mentor_html(self._role()))
            return
        if rel == "admin":
            if not self._require("admin"):
                return
            self._serve_admin()
            return
        if rel == "api/logout":
            sid = self._cookie("px_sid")
            if sid:
                try:
                    auth.revoke_session(sid)
                except Exception:
                    pass
            self.send_response(302)
            self.send_header("Location", "/login")
            self.send_header("Set-Cookie", "px_sid=; path=/; max-age=0; SameSite=Lax")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if rel == "api/health":
            self._json({"ok": True, "auth": bool(self._role()), "ts": time.time()})
            return
        if rel == "api/security-summary":
            if not self._require("admin"):
                return
            self._json({"ok": True, "summary": auth.attack_summary()})
            return
        if rel == "api/ai/models":
            if not self._require(None):
                return
            self._json({"ok": True, "models": [
                {"name": m["name"], "model": m["model"], "enabled": m["enabled"]}
                for m in _ai_models_from_yaml()]})
            return
        if rel == "api/ai/chats":
            if not self._require(None):
                return
            f = _ai_chat_file(self._role(), self._cookie("px_sid"))
            self._json({"ok": True, "chats": _load_chats_file(f)})
            return
        if rel == "api/refresh-status":
            if not self._require("admin"):
                return
            with _REFRESH_LOCK:
                self._json({"ok": True, "refresh": dict(_REFRESH)})
            return
        if rel == "api/backtest-status":
            if not self._require("admin"):
                return
            with _BACKTEST_LOCK:
                self._json({"ok": True, "backtest": dict(_BACKTEST),
                            "report_url": "outputs/backtest_report.html"})
            return
        if rel.startswith("assets/"):
            if not self._require(None):
                return
            # AI 会话渲染五件套（vendor 库 + KaTeX fonts 等静态资源按扩展名服务）
            ext = os.path.splitext(rel)[1].lower()
            ctype = {
                ".css": "text/css; charset=utf-8",
                ".js": "application/javascript",
                ".woff2": "font/woff2",
                ".ttf": "font/ttf",
                ".json": "application/json; charset=utf-8",
            }.get(ext, "application/octet-stream")
            self._serve_file(ROOT / rel, ctype)
            return
        if rel == "favicon.png":
            self._serve_file(ROOT / "favicon.png", "image/png")
            return
        if rel.startswith("data/") or rel.startswith("outputs/"):
            if not self._require(None):
                return
            if rel.startswith("outputs/assets/"):
                self._serve_file(ROOT / rel, "application/javascript")
                return
            if rel.startswith("outputs/") and rel.endswith(".html"):
                self._serve_file(ROOT / rel, "text/html; charset=utf-8")
                return
            if rel in ("data/config.json", "data/holdings.json", "data/presets.json",
                       "data/watchlist.json", "data/simulations.json", "data/risk-presets.json", "outputs/signals.json",
                       "outputs/backtest-history.json"):
                self._serve_file(ROOT / rel, "application/json; charset=utf-8")
                return
        self._json_err(404, "不存在")

    def _serve_file(self, path: Path, ctype: str):
        if not path.exists():
            self._json_err(404, "文件不存在")
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")  # 手机 WebView 防旧页面缓存
        self.end_headers()
        self.wfile.write(data)

    def _serve_login(self):
        if self._role():
            self._redirect("/mentor.html")
            return
        err = urllib.parse.unquote(self.path.split("err=", 1)[1]) if "err=" in self.path else ""
        kind = "err"
        if "locked=" in self.path:
            err = "尝试过多，本 IP 已锁定。" + urllib.parse.unquote(self.path.split("locked=", 1)[1]) + " 后再试。"
            kind = "warn"
        # @sec 保护模式：24h 全站失败过多时强警示（不锁任何人，仅提示主人检查）
        if not err and auth.security_mode() == "alert":
            err = "检测到大量失败登录尝试（24 小时内 30+ 次），已进入保护模式。如非你本人操作，建议登录后到管理页查看安全态势。"
            kind = "warn"
        last_fail = ""
        try:
            e = auth.last_failed_login()
            if e:
                t = time.strftime("%m-%d %H:%M", time.localtime(int(float(e.get("ts", 0)))))
                last_fail = f"{t} · {e.get('region','')} · {e.get('ip','')}"
        except Exception:
            pass
        # @sec 本 IP 未锁定的失败计数（提醒是自己在输错还是有人在撞）
        my_fails = auth.ip_fails(self._ip())
        if my_fails > 0:
            last_fail = (last_fail + " · " if last_fail else "") + f"本 IP 已失败 {my_fails} 次（再错 {auth.MAX_FAILS - my_fails} 次将锁定 10 分钟）"
        setup = not auth.admin_exists()
        self._html_bytes(_login_page(err=err, kind=kind, last_fail=last_fail, setup=setup))

    def _serve_admin(self):
        msg = urllib.parse.unquote(self.path.split("msg=", 1)[1]) if "msg=" in self.path else ""
        codes, history, sessions, shares = [], [], [], []
        try:
            codes = auth.guest_status()
        except Exception:
            pass
        try:
            history = auth.login_history()
        except Exception:
            pass
        try:
            sessions = auth.guest_sessions()
        except Exception:
            pass
        try:
            shares = _list_shares()
        except Exception:
            pass
        self._html_bytes(_admin_page(codes, history, sessions, shares, _list_bt_history(), _list_backups(),
                                     msg=msg, kind="ok"))

    def do_POST(self):
        rel = self.path.split("?")[0].lstrip("/")
        if rel == "api/slider/check":
            self._post_slider_check()
            return
        if rel == "api/login":
            self._post_login()
            return
        if not self._require(None):
            return
        if rel == "api/admin/unlock_ip":
            if not self._require("admin"):
                return
            auth.reset_lock(self._body_form().get("ip", ""))
            self._redirect("/admin?msg=" + urllib.parse.quote("已解锁该 IP"))
            return
        if rel == "api/refresh":
            if not self._require("admin"):
                return
            self._post_refresh()
            return
        if rel == "api/backtest":
            if not self._require("admin"):
                return
            self._post_backtest()
            return
        if rel == "api/chat":
            # AI 会话：登录即可（admin + guest；只读性质对话，不写业务数据）
            self._post_chat()
            return
        if rel == "api/ai/chats":
            self._post_chats()
            return
        if rel == "api/share":
            if not self._require("admin"):
                return
            self._post_share()
            return
        if rel == "api/share/revoke":
            if not self._require("admin"):
                return
            self._revoke_share()
            return
        if rel == "api/share/update_expiry":
            if not self._require("admin"):
                return
            self._update_share_expiry()
            return
        if rel == "api/admin/issue_guest":
            if not self._require("admin"):
                return
            self._issue_guest()
            return
        if rel == "api/admin/revoke_guest":
            if not self._require("admin"):
                return
            self._revoke_guest()
            return
        if rel == "api/admin/guest_update_expiry":
            if not self._require("admin"):
                return
            self._update_guest_expiry()
            return
        if rel == "api/backtest-history/delete":
            if not self._require("admin"):
                return
            self._delete_bt_history()
            return
        if rel == "api/admin/open_dir":
            if not self._require("admin"):
                return
            self._open_dir()
            return
        self._json_err(404, "未知接口")

    def do_PUT(self):
        rel = self.path.split("?")[0].lstrip("/")
        if rel not in ALLOWED_PUT:
            self._json_err(403, "PUT 仅允许白名单文件（data/*.json 与 outputs/signals.json）")
            return
        if not self._require("admin"):
            return
        data = self._body_json()
        if data is None:
            return
        err = _validate(rel, data)
        if err:
            self._json_err(422, err)
            return
        target = (ROOT / rel).resolve()
        if not str(target).startswith(str(ROOT)):
            self._json_err(403, "路径越界")
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        _backup(target)
        os.replace(tmp, target)
        if rel != "outputs/signals.json":
            _write_json_to_yaml(rel, data)   # 反向同步权威文件（yaml/csv）
        self._json({"ok": True, "path": rel})

    # ---- AI 会话（云部署） ----
    def _sse(self, event, data):
        """写一条 SSE 事件（data 需为 dict，自动 JSON 化）。"""
        body = f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode("utf-8")
        self.wfile.write(body)
        self.wfile.flush()

    def _post_chat(self):
        """POST /api/chat：SSE 流式对话（与本地版同协议）。

        请求 {modelId:"auto"|name, messages:[{role,content}], temperature?}；
        事件 start/delta/done/error；模型清单服务端（config.yaml），Key 不出服务端。
        """
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0 or length > _CHAT_MAX_INPUT:
            self._json_err(400, "空请求体或超过 1MB")
            return
        try:
            req = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            self._json_err(400, f"JSON 解析失败: {e}")
            return
        msgs = req.get("messages")
        if not isinstance(msgs, list) or not msgs:
            self._json_err(422, "messages 必须是非空数组")
            return
        for i, msg in enumerate(msgs):
            if not isinstance(msg, dict) or msg.get("role") not in ("user", "assistant", "system") \
                    or not isinstance(msg.get("content"), str):
                self._json_err(422, f"消息第 {i + 1} 条：role/content 不合法")
                return
        models = [m for m in _ai_models_from_yaml() if m.get("enabled")]
        if not models:
            self._json_err(501, "服务端未配置可用模型：请在 config.yaml 的 ai.models 段配置（API Key 走环境变量）")
            return
        pick = req.get("modelId") or "auto"
        if pick == "auto":
            queue = models
        else:
            hit = [m for m in models if m.get("name") == pick]
            if not hit:
                self._json_err(404, "所选模型不存在或已停用")
                return
            queue = hit
        payload = {
            "model": queue[0].get("model"),
            "messages": msgs,
            "stream": True,
            "temperature": float(req.get("temperature", 0.7)),
        }
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        tried, out_total = [], 0
        final_error = ""
        for m in queue:
            tried.append(m.get("name") or m.get("model") or "?")
            payload["model"] = m.get("model")
            try:
                self._sse("start", {"model": m.get("model"), "modelName": m.get("name"),
                                     "fallback": len(tried) > 1})
                got = False
                for delta in _try_model_stream(m, payload):
                    got = True
                    out_total += len(delta.encode("utf-8"))
                    if out_total > _CHAT_MAX_OUTPUT:
                        self._sse("error", {"msg": "上游输出超过 2MB 上限，已截断"})
                        return
                    self._sse("delta", {"text": delta})
                if not got:
                    raise RuntimeError("上游无输出")
                self._sse("done", {"modelName": m.get("name"), "fallback": len(tried) > 1})
                return
            except urllib.error.HTTPError as e:
                final_error = f"HTTP {e.code}"
            except urllib.error.URLError as e:
                final_error = f"连接失败: {e.reason}"
            except TimeoutError as e:
                final_error = str(e)
            except Exception as e:
                final_error = str(e)[:200]
        self._sse("error", {"msg": f"所有模型均不可用（已试 {len(tried)} 个）",
                            "tried": tried, "last": final_error})

    def _post_chats(self):
        """POST /api/ai/chats：整体保存当前主体的会话历史（容量裁剪 + 轻校验）。"""
        data = self._body_json()
        if data is None:
            return
        chats = data.get("chats")
        if not isinstance(chats, list):
            self._json_err(422, "chats 必须是数组")
            return
        for i, c in enumerate(chats):
            if not isinstance(c, dict) or not isinstance(c.get("id"), str) \
                    or not isinstance(c.get("messages"), list):
                self._json_err(422, f"会话第 {i + 1} 条：结构不合法")
                return
        f = _ai_chat_file(self._role(), self._cookie("px_sid"))
        AI_CHAT_DIR.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(f.suffix + ".tmp")
        tmp.write_text(json.dumps({"chats": _trim_chats(chats)}, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        os.replace(tmp, f)
        self._json({"ok": True, "saved": len(chats)})

    def _post_share(self):
        """POST /api/share：admin 从服务端会话存档取指定消息（可多选）生成匿名只读快照。
        正文以服务端存档为准（不信任前端提交的内容），支持有效期档位（7d/30d/forever）。
        返回 /share/{id} 链接。"""
        data = self._body_json()
        if not isinstance(data, dict):
            if data is not None:
                self._json_err(422, "参数缺失")
            return
        chat_id = data.get("chat")
        indexes = data.get("indexes")
        ttl = data.get("ttl", "7d")
        if not isinstance(chat_id, str):
            self._json_err(422, "参数格式不对")
            return
        if not isinstance(indexes, list) or not all(isinstance(i, int) for i in indexes) or not indexes:
            self._json_err(422, "请选择要分享的消息")
            return
        if len(indexes) > _SHARE_MAX_MSGS:
            self._json_err(422, f"单次最多分享 {_SHARE_MAX_MSGS} 条消息")
            return
        if ttl not in _SHARE_TTLS:
            self._json_err(422, "有效期参数不对")
            return
        chats = _load_chats_file(_ai_chat_file("admin", self._cookie("px_sid")))
        chat = next((c for c in chats if isinstance(c, dict) and c.get("id") == chat_id), None)
        if chat is None:
            self._json_err(404, "会话不存在")
            return
        msgs = chat.get("messages")
        if not isinstance(msgs, list):
            self._json_err(404, "消息不存在")
            return
        picked = []
        for i in sorted(set(indexes)):
            if not (0 <= i < len(msgs)):
                self._json_err(404, "消息不存在")
                return
            m = msgs[i]
            content = m.get("content") if isinstance(m, dict) else None
            if not isinstance(content, str) or not content.strip():
                continue   # 空消息自动跳过
            picked.append({
                "role": str(m.get("role") or "user")[:12],
                "content": content[:20000],
                "at": str(m.get("at") or "")[:40],
                "modelName": str(m.get("modelName") or "")[:40],
            })
        if not picked:
            self._json_err(422, "选中的消息没有可分享的内容")
            return
        share_id = secrets.token_urlsafe(9)
        ttl_sec = _SHARE_TTLS[ttl]
        rec = {
            "v": 2,
            "id": share_id,
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "chat_title": str(chat.get("title") or "未命名会话")[:60],
            "ttl": ttl,
            "expires_at": round(time.time() + ttl_sec) if ttl_sec else None,
            "messages": picked,
        }
        SHARE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = SHARE_DIR / (share_id + ".json.tmp")
        tmp.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, SHARE_DIR / (share_id + ".json"))
        self._json({"ok": True, "id": share_id, "url": "/share/" + share_id,
                    "count": len(picked)})

    def _revoke_share(self):
        """POST /api/share/revoke：删除分享快照，链接立即失效（404）。JSON 或表单均可。"""
        is_json = "json" in self.headers.get("Content-Type", "")
        if is_json:
            data = self._body_json()
        else:
            data = self._body_form()
        if data is None:
            return
        sid = data.get("id") if isinstance(data, dict) else None
        if not isinstance(sid, str) or not _SHARE_ID_RE.match(sid):
            if is_json:
                self._json_err(422, "分享 ID 不合法")
            else:
                self._redirect("/admin?msg=" + urllib.parse.quote("分享链接删除失败"))
            return
        try:
            (SHARE_DIR / (sid + ".json")).unlink(missing_ok=True)
        except OSError:
            if is_json:
                self._json_err(500, "撤销失败")
            else:
                self._redirect("/admin?msg=" + urllib.parse.quote("分享链接删除失败"))
            return
        if is_json:
            self._json({"ok": True, "revoked": sid})
        else:
            self._redirect("/admin?msg=" + urllib.parse.quote("分享链接已删除，链接已失效"))

    def _update_share_expiry(self):
        """POST /api/share/update_expiry：修改分享有效期（从当前时刻重新起算）。JSON 或表单均可。"""
        is_json = "json" in self.headers.get("Content-Type", "")
        if is_json:
            data = self._body_json()
        else:
            data = self._body_form()
        if data is None:
            return
        sid = data.get("id") if isinstance(data, dict) else None
        ttl = data.get("ttl") if isinstance(data, dict) else None
        if not isinstance(sid, str) or not _SHARE_ID_RE.match(sid) or ttl not in _SHARE_TTLS:
            if is_json:
                self._json_err(422, "参数不合法")
            else:
                self._redirect("/admin?msg=" + urllib.parse.quote("改期失败：参数不合法"))
            return
        p = SHARE_DIR / (sid + ".json")
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
            if not isinstance(rec, dict) or rec.get("id") != sid:
                raise ValueError("bad rec")
            ttl_sec = _SHARE_TTLS[ttl]
            rec["ttl"] = ttl
            rec["expires_at"] = round(time.time() + ttl_sec) if ttl_sec else None
            tmp = SHARE_DIR / (sid + ".json.tmp")
            tmp.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, p)
        except Exception:
            if is_json:
                self._json_err(500, "改期失败")
            else:
                self._redirect("/admin?msg=" + urllib.parse.quote("改期失败：分享不存在"))
            return
        if is_json:
            self._json({"ok": True, "id": sid, "expires_at": rec.get("expires_at")})
        else:
            self._redirect("/admin?msg=" + urllib.parse.quote("有效期已更新"))

    def _serve_share_page(self, sid):
        """GET /share/{id}：匿名只读快照页（不经登录）；id 白名单防路径穿越，失效则 404 页。"""
        if not _SHARE_ID_RE.match(sid):
            self._html_bytes(_share_missing(), 404)
            return
        try:
            rec = json.loads((SHARE_DIR / (sid + ".json")).read_text(encoding="utf-8"))
        except Exception:
            self._html_bytes(_share_missing(), 404)
            return
        exp = rec.get("expires_at")
        if isinstance(exp, (int, float)) and exp > 0 and time.time() > float(exp):
            self._html_bytes(_share_expired(), 404)
            return
        self._html_bytes(_share_page(rec))

    # ---- 动作 ----
    def _post_slider_check(self):
        """校验拼图：一次性消费 + 坐标/轨迹校验，通过签发一次性 pass token（存 IP，登录时消费）。"""
        sid = self._cookie("px_slider")
        ent = _SLIDERS.pop(sid, None) if sid else None
        if not ent or ent[1] < time.time():
            self._json({"ok": False, "msg": "拼图已失效，请刷新重试"})
            return
        data = self._body_json()
        if not isinstance(data, dict):
            if data is not None:
                self._json({"ok": False, "msg": "参数缺失"})
            return
        try:
            x = float(data.get("x", 0))
            box_w = float(data.get("box_w", 0))
        except (TypeError, ValueError):
            self._json({"ok": False, "msg": "参数格式不对"})
            return
        if not (100 <= box_w <= 2000):
            self._json({"ok": False, "msg": "参数越界"})
            return
        gap_user = x * _BG_W / box_w + _PIECE / 2    # 块中心换算回 SVG 坐标
        if abs(gap_user - ent[0]) > _SLIDER_TOL or not _trace_sane(data.get("trace")):
            self._json({"ok": False, "msg": "没对齐，再试一次"})
            return
        ip = self._ip()
        now = time.time()
        for k in [k for k, (_, exp) in _SLIDER_PASS.items() if exp < now]:
            _SLIDER_PASS.pop(k, None)
        token = secrets.token_hex(16)
        _SLIDER_PASS[token] = (ip, now + _SLIDER_PASS_TTL)
        self._json({"ok": True, "pass": token})

    def _post_login(self):
        form = self._body_form()
        pwd = form.get("password", "")
        pwd2 = form.get("password2", "")
        ip, ua, region = self._ip(), self._ua(), self._region(self._ip())
        cap_ok = _check_slider_pass(ip, form.get("slider_pass", ""))
        if not auth.admin_exists():
            if len(pwd) < 6 or pwd != pwd2:
                self._redirect("/login?err=" + urllib.parse.quote("两次输入不一致或长度不足 6 位，请重设"))
                return
            if not cap_ok:
                # 拼图未过：只记审计（reason=bad-slider），不计防爆破失败数（可能是真人拖动失误）
                auth.record_login("failed", ip, ua, False, region, reason="bad-slider")
                self._redirect("/login?err=" + urllib.parse.quote("拼图验证未通过，请重新拖动滑块"))
                return
            auth.set_admin(pwd)
            auth.record_login("admin", ip, ua, True, region)
            sid = auth.issue_session("admin", auth.SESSION_TTL, ip, ua, region)
            self._set_sid(sid, auth.SESSION_TTL)
            return
        if not cap_ok:
            auth.record_login("failed", ip, ua, False, region, reason="bad-slider")
            self._redirect("/login?err=" + urllib.parse.quote("拼图验证未通过，请重新拖动滑块"))
            return
        # @sec 主密码正确者优先放行并清锁：锁定期主人照常能进（密码已对的人就是主人）；
        # per-IP 锁只挡「密码还没试对」的撞库尝试，不影响同 IP 的合法登录
        if pwd and auth.verify_admin(pwd):
            auth.reset_lock(ip)
            auth.record_login("admin", ip, ua, True, region)
            sid = auth.issue_session("admin", auth.SESSION_TTL, ip, ua, region)
            self._set_sid(sid, auth.SESSION_TTL)
            return
        # @sec per-IP 锁：只拦失败来源 IP 的继续尝试（主人密码对时已在上一步放行）
        lock_rem = auth.lock_remaining(ip)
        if lock_rem:
            self._redirect("/login?locked=" + urllib.parse.quote(f"{lock_rem // 60} 分 {lock_rem % 60} 秒"))
            return
        ttl = auth.verify_guest_ttl(pwd) if pwd else None
        if ttl:
            auth.reset_lock(ip)
            auth.record_login("guest", ip, ua, True, region)
            sid = auth.issue_session("guest", ttl, ip, ua, region)
            self._set_sid(sid, ttl)
            return
        rem = auth.record_failure(ip)
        auth.record_login("failed", ip, ua, False, region, reason="bad-password")
        if rem > 0:
            self._redirect("/login?locked=" + urllib.parse.quote(f"{rem // 60} 分 {rem % 60} 秒"))
        else:
            self._redirect("/login?err=" + urllib.parse.quote("密码不对，再想想。"))

    def _set_sid(self, sid, ttl):
        self.send_response(302)
        self.send_header("Location", "/mentor.html")
        self.send_header("Set-Cookie", f"px_sid={sid}; path=/; max-age={ttl}; SameSite=Lax; HttpOnly")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _post_refresh(self):
        with _REFRESH_LOCK:
            if _REFRESH["running"]:
                self._json({"ok": False, "code": "busy", "started_at": _REFRESH["started_at"]}, 409)
                return
            _REFRESH.update(running=True, started_at=time.strftime("%Y-%m-%d %H:%M:%S"),
                            finished_at=None, ok=None, detail="")
            started = _REFRESH["started_at"]
        threading.Thread(target=_run_refresh_job, daemon=True).start()
        self._json({"ok": True, "code": "started", "started_at": started}, 202)

    def _post_backtest(self):
        with _BACKTEST_LOCK:
            if _BACKTEST["running"]:
                self._json({"ok": False, "code": "busy", "started_at": _BACKTEST["started_at"]}, 409)
                return
            _BACKTEST.update(running=True, started_at=time.strftime("%Y-%m-%d %H:%M:%S"),
                             finished_at=None, ok=None, detail="")
            started = _BACKTEST["started_at"]
        threading.Thread(target=_run_backtest_job, daemon=True).start()
        self._json({"ok": True, "code": "started", "started_at": started}, 202)

    def _issue_guest(self):
        form = self._body_form()
        ttl_key = str(form.get("ttl", "30m"))
        code = auth.issue_guest(_ISSUE_TTLS.get(ttl_key, 1800))
        if not code:
            self._json_err(500, "签发失败")
            return
        label = _ISSUE_TTL_LABEL.get(ttl_key, "30 分钟")
        codes = auth.guest_status()
        history = auth.login_history()
        sessions = auth.guest_sessions()
        self._html_bytes(_admin_page(codes, history, sessions, _list_shares(), _list_bt_history(), _list_backups(),
                                     msg=(f"通行码已签发：<span class='code'>{code}</span>（{label}有效）"
                                          f"<button type='button' class='copy-btn' data-copy='{code}'>复制</button>"),
                                     kind="ok"))

    def _revoke_guest(self):
        """POST /api/admin/revoke_guest：吊销通行码。JSON 或表单均可。"""
        is_json = "json" in self.headers.get("Content-Type", "")
        data = self._body_json() if is_json else self._body_form()
        if data is None:
            return
        cid = data.get("code_id") if isinstance(data, dict) else None
        if not isinstance(cid, str) or not cid:
            if is_json:
                self._json_err(422, "通行码 ID 不合法")
            else:
                self._redirect("/admin?msg=" + urllib.parse.quote("吊销失败：通行码不存在"))
            return
        auth.revoke_guest(cid)
        if is_json:
            self._json({"ok": True, "revoked": cid})
            return
        self._html_bytes(_admin_page(auth.guest_status(), auth.login_history(), auth.guest_sessions(),
                                     _list_shares(), _list_bt_history(), _list_backups(), msg="已吊销", kind="ok"))

    def _update_guest_expiry(self):
        """POST /api/admin/guest_update_expiry：调整单个通行码有效期（从当前时刻重新起算）。JSON 或表单均可。"""
        is_json = "json" in self.headers.get("Content-Type", "")
        data = self._body_json() if is_json else self._body_form()
        if data is None:
            return
        cid = data.get("code_id") if isinstance(data, dict) else None
        ttl_key = str(data.get("ttl", "")) if isinstance(data, dict) else ""
        if not isinstance(cid, str) or not cid or ttl_key not in _ISSUE_TTLS:
            if is_json:
                self._json_err(422, "参数不合法")
            else:
                self._redirect("/admin?msg=" + urllib.parse.quote("改期失败：参数不合法"))
            return
        if not auth.update_guest_expiry(cid, _ISSUE_TTLS[ttl_key]):
            if is_json:
                self._json_err(404, "通行码不存在")
            else:
                self._redirect("/admin?msg=" + urllib.parse.quote("改期失败：通行码不存在"))
            return
        exp = round(time.time() + _ISSUE_TTLS[ttl_key])
        if is_json:
            self._json({"ok": True, "code_id": cid, "expires_at": exp})
            return
        self._redirect("/admin?msg=" + urllib.parse.quote("通行码有效期已更新"))


    def _delete_bt_history(self):
        """删除单份回测历史快照并同步清单（文件名白名单校验，防穿越）。"""
        name = self._body_form().get("file", "")
        msg, kind = "已删除回测历史快照", "ok"
        if not re.fullmatch(r"backtest-\d{8}-\d{6}\.html", name):
            msg, kind = "非法文件名，未删除", "err"
        else:
            hist_json = OUT_DIR / "backtest-history.json"
            lst = [x for x in _list_bt_history() if x.get("file") != name]
            hist_json.write_text(json.dumps({"list": lst}, ensure_ascii=False, indent=2), encoding="utf-8")
            p = OUT_DIR / "backtest-history" / name
            if p.exists():
                p.unlink()
        self._html_bytes(_admin_page(auth.guest_status(), auth.login_history(), auth.guest_sessions(),
                                     _list_shares(), _list_bt_history(), _list_backups(), msg=msg, kind=kind))

    def _open_dir(self):
        """@107 管理页「打开目录」：白名单目录在服务主机上打开，结果回显提示。"""
        key = self._body_form().get("dir", "")
        targets = {"bt": OUT_DIR / "backtest-history", "backup": ROOT / "backup"}
        d = targets.get(key)
        if d is None:
            self._redirect("/admin?msg=" + urllib.parse.quote("未知目录"))
            return
        d.mkdir(parents=True, exist_ok=True)
        opened, path_txt = _open_in_host(d)
        msg = (f"已在服务器主机打开目录：{d}" if opened
               else f"服务器无图形界面，目录路径：{path_txt}")
        self._redirect("/admin?msg=" + urllib.parse.quote(msg))

    def log_message(self, fmt, *args):
        sys.stderr.write("[serve] %s\n" % (fmt % args))


def main() -> None:
    auth.ensure_admin_from_env()
    WEB_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    _sync_json_from_yaml()
    handler = partial(Handler)
    for offset in range(5):
        try:
            httpd = ThreadingHTTPServer(("0.0.0.0", PORT + offset), handler)
            break
        except OSError:
            httpd = None
    if httpd is None:
        print(f"[serve] 端口 {PORT}-{PORT + 4} 全部被占", file=sys.stderr)
        sys.exit(1)
    print(f"[serve] 谋定部署版: http://localhost:{PORT + offset}/ （Ctrl+C 停止）")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[serve] 已停止")


if __name__ == "__main__":
    main()
