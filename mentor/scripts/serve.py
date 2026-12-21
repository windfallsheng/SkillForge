#!/usr/bin/env python3
"""谋定 · 本地静态服务：GET 静态 + PUT 写回 data/*.json 白名单 + 异步刷新链。

用法：python3 serve.py <看板目录> [端口，默认 8933，占用自动顺延 5 次]
设计：零依赖（仅标准库）；PUT 仅允许白名单文件（data/config.json、data/holdings.json、data/presets.json、data/watchlist.json、data/simulations.json、outputs/signals.json），JSON 校验 + tmp+rename 原子写 ；
写回前旧档自动滚动备份到 <看板>/backup/（每文件只留最近 3 份）；backup/ 不对 HTTP 暴露。
"""
import json
import os
import shutil
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else Path.home() / "mentor"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8933
ALLOWED_PUT = {"data/config.json", "data/holdings.json", "data/presets.json", "data/watchlist.json",
               "data/simulations.json", "data/ai.json", "data/risk-presets.json", "outputs/signals.json"}  # 白名单（相对 ROOT）
BACKUP_KEEP = 3  # 滚动备份上限：每文件只留最近 N 份
OPEN_DIR_TARGETS = {"root": lambda: ROOT, "backup": lambda: ROOT / "backup",
                    "outputs": lambda: ROOT / "outputs"}  # @107 「打开目录」白名单

# ── 刷新链：CORE_HOME 优先环境变量，其次 user-config.md（含存在性校验）──
_CFG_FILE = Path(__file__).resolve().parent.parent / "user-config.md"
CORE_HOME = os.environ.get("CORE_HOME", "").strip() or None
_JSL_COOKIE = os.environ.get("JSL_COOKIE", "").strip() or ""
if _CFG_FILE.exists():
    import re as _re
    try:
        _txt = _CFG_FILE.read_text(encoding="utf-8")
        if not CORE_HOME:
            _m = _re.search(r"CORE_HOME:\s*(\S+)", _txt)
            if _m:
                CORE_HOME = Path(_m.group(1)).expanduser()
        if not _JSL_COOKIE:
            _c = _re.search(r"JSL_COOKIE:\s*(\S+)", _txt)
            if _c:
                _JSL_COOKIE = _c.group(1)
    except Exception:
        CORE_HOME = None
_CORE_PKG = None
if CORE_HOME is not None:
    # 计算核心包名自动探测：core 优先（部署包）、pyxis 兼容（私有仓库）
    _CORE_PKG = "core" if (Path(CORE_HOME) / "core").is_dir() else ("pyxis" if (Path(CORE_HOME) / "pyxis").is_dir() else None)
    if _CORE_PKG is None:
        CORE_HOME = None  # 配置过时/失效一律视为未配置，刷新时友好报错
# 计算核心运行解释器：仓库自带 .venv 优先（引擎依赖 pandas/akshare 等装在 venv 内，服务自身解释器未必有），缺失回退服务解释器
_CORE_PY = sys.executable
if CORE_HOME is not None:
    _venv_py = Path(CORE_HOME) / ".venv" / "bin" / ("python.exe" if os.name == "nt" else "python3")
    if _venv_py.is_file():
        _CORE_PY = str(_venv_py)
HISTORY_KEEP = 20  # 信号历史快照上限（outputs/history/ 只留最近 N 份，清单在 outputs/history.json）

# 后台刷新任务状态（异步化：点刷新立即返回，跑完页面自动重载）
_REFRESH_LOCK = threading.Lock()
_REFRESH = {"running": False, "started_at": None, "finished_at": None, "ok": None, "detail": ""}


def _archive_signal_history() -> None:
    """刷新成功后把 signals.json 快照滚动存档 outputs/history/，维护 outputs/history.json 清单（留 HISTORY_KEEP 份）。

    信号历史是「上次的买点 vs 这次」复盘的数据源；同 generated_at 去重（刷新失败不归档，旧档不会被覆盖）。
    """
    sig = ROOT / "outputs" / "signals.json"
    if not sig.exists():
        return
    try:
        data = json.loads(sig.read_text(encoding="utf-8"))
        ga = str(data.get("generated_at") or "")
    except Exception:
        return
    stamp = "".join(c for c in ga if c.isdigit())[:14] or time.strftime("%Y%m%d%H%M%S")
    hdir = ROOT / "outputs" / "history"
    hdir.mkdir(parents=True, exist_ok=True)
    hist_json = ROOT / "outputs" / "history.json"
    lst: list = []
    if hist_json.exists():
        try:
            lst = json.loads(hist_json.read_text(encoding="utf-8")).get("list", [])
        except Exception:
            lst = []
    dst = hdir / f"signals-{stamp}.json"
    if not dst.exists() or not any(x.get("file") == dst.name for x in lst):
        shutil.copy2(sig, dst)
        lst.insert(0, {"file": dst.name, "at": ga})
        lst = lst[:HISTORY_KEEP]
        hist_json.write_text(json.dumps({"list": lst}, ensure_ascii=False, indent=2), encoding="utf-8")


def _open_in_host(d: Path):
    """@107 在服务主机上打开目录（本地服务=用户自己的机器，点一下直接弹 Finder/资源管理器）。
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


def _run_refresh_job() -> None:
    """后台线程跑 refresh.py（--dir ROOT --core CORE_HOME，单槽互斥）。"""
    ok, detail = False, ""
    try:
        refresh = Path(__file__).resolve().parent / "refresh.py"
        if CORE_HOME is None:
            detail = "CORE_HOME 未配置或失效：请编辑 user-config.md 填计算核心仓库实际路径"
        elif not refresh.exists():
            detail = "scripts/refresh.py 缺失"
        else:
            proc = subprocess.run([_CORE_PY, str(refresh), "--dir", str(ROOT), "--core", str(CORE_HOME)],
                                  capture_output=True, text=True, timeout=3600,
                                  env={**os.environ, **({"JSL_COOKIE": _JSL_COOKIE} if _JSL_COOKIE else {})})
            if proc.returncode != 0:
                tail = (proc.stderr or proc.stdout or "")[-400:]
                detail = f"刷新链失败：{tail}"
            else:
                _archive_signal_history()  # 刷新成功才归档，旧档不因失败被覆盖
                ok, detail = True, (proc.stdout or "").strip()[-200:]
                # @82 刷新后自动生成 AI 解读（config.ai_review_auto 开启时；失败不阻塞刷新，附在 detail）
                if _cfg_ai_review_auto():
                    _, rerr = _gen_ai_review()
                    detail += f" | AI 解读：{rerr}" if rerr else " | AI 解读已生成"
    except subprocess.TimeoutExpired:
        detail = "刷新超时（3600s）"
    except Exception as e:
        detail = f"刷新失败: {e}"
    with _REFRESH_LOCK:
        _REFRESH.update(running=False, finished_at=time.strftime("%Y-%m-%d %H:%M:%S"), ok=ok, detail=detail)


# ── AI 会话：/api/chat（OpenAI 兼容上游，SSE 流式转发 + 多模型自动降级）──
_CHAT_MAX_INPUT = 1 * 1024 * 1024   # 请求体上限
_CHAT_MAX_OUTPUT = 2 * 1024 * 1024  # 上游输出上限（防无限流）
_CHAT_TIMEOUT = 25                  # 上游连接/单次读超时（秒）
_CHAT_IDLE = 180                    # 流式空闲超时（秒）


def _load_ai_models():
    """读 data/ai.json 的模型清单；缺失/损坏返回空。"""
    try:
        data = json.loads((ROOT / "data" / "ai.json").read_text(encoding="utf-8"))
        return data.get("models") or []
    except Exception:
        return []


def _chat_endpoint(m):
    """拼接 OpenAI 兼容端点：baseUrl 已以 /chat/completions 结尾则直用，否则补全。"""
    bu = str(m.get("baseUrl", "")).rstrip("/")
    if bu.endswith("/chat/completions"):
        return bu
    return bu + "/chat/completions"


def _ssl_context():
    """系统 CA 链补全：macOS framework Python 的默认 CA 常缺失中间证书，导致上游
    TLS 验证失败；探测系统证书捆绑文件加载（保持证书验证开启，不禁用校验）。"""
    for caf in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt"):
        if os.path.exists(caf):
            return ssl.create_default_context(cafile=caf)
    return ssl.create_default_context()


def _try_model(m, payload):
    """向单个模型发流式请求，产出 (delta_text, ...) 生成器；失败抛异常。"""
    req = urllib.request.Request(
        _chat_endpoint(m),
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            **({"Authorization": "Bearer " + str(m.get("apiKey", ""))} if str(m.get("apiKey", "")).strip() else {}),
        },
        method="POST",
    )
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


def _sse(self, event, data):
    """写一条 SSE 事件（data 需为 dict，自动 JSON 化）。"""
    body = f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode("utf-8")
    self.wfile.write(body)
    self.wfile.flush()


def _handle_chat(self):
    """POST /api/chat：SSE 流式对话。请求 {modelId:"auto"|id, messages:[{role,content}], temperature?}。"""
    length = int(self.headers.get("Content-Length", 0))
    if length <= 0 or length > _CHAT_MAX_INPUT:
        self._send_json_error(400, "空请求体或超过 1MB")
        return
    try:
        req = json.loads(self.rfile.read(length).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        self._send_json_error(400, f"JSON 解析失败: {e}")
        return
    msgs = req.get("messages")
    if not isinstance(msgs, list) or not msgs:
        self._send_json_error(422, "messages 必须是非空数组")
        return
    for i, msg in enumerate(msgs):
        if not isinstance(msg, dict) or msg.get("role") not in ("user", "assistant", "system") or not isinstance(msg.get("content"), str):
            self._send_json_error(422, f"消息第 {i + 1} 条：role/content 不合法")
            return
    models = [m for m in _load_ai_models() if m.get("enabled")]
    if not models:
        self._send_json_error(501, "尚未配置可用模型：请打开谋定页面 → AI 会话 → 模型管理，添加模型（OpenAI 兼容接口）")
        return
    pick = req.get("modelId") or "auto"
    if pick == "auto":
        queue = models
    else:
        hit = [m for m in models if m.get("id") == pick]
        if not hit:
            self._send_json_error(404, "所选模型不存在或已停用，请到模型管理里检查")
            return
        queue = hit
    payload = {
        "model": queue[0].get("model"),
        "messages": msgs,
        "stream": True,
        "temperature": float(req.get("temperature", 0.7)),
    }
    # SSE 头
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
            _sse(self, "start", {"model": m.get("model"), "modelName": m.get("name"), "fallback": len(tried) > 1})
            got = False
            for delta in _try_model(m, payload):
                got = True
                out_total += len(delta.encode("utf-8"))
                if out_total > _CHAT_MAX_OUTPUT:
                    _sse(self, "error", {"msg": "上游输出超过 2MB 上限，已截断"})
                    return
                _sse(self, "delta", {"text": delta})
            _sse(self, "done", {"modelName": m.get("name"), "fallback": len(tried) > 1})
            return
        except urllib.error.HTTPError as e:
            final_error = f"HTTP {e.code}"
        except urllib.error.URLError as e:
            final_error = f"连接失败: {e.reason}"
        except TimeoutError as e:
            final_error = str(e)
        except Exception as e:
            final_error = str(e)[:200]
    _sse(self, "error", {"msg": f"所有模型均不可用（已试 {len(tried)} 个）", "tried": tried, "last": final_error})


# ── AI 解读：POST /api/ai-review（大模型生成审查附注，只写 signals.json 的 ai_review 隔离字段）──
# 四道防线（与部署版 ai_review.py 同源）：只输出自然语言 / 隔离字段不碰规则数据 / 失败不阻塞 / 带时间戳
_AI_REVIEW_TIMEOUT = 90  # 解读生成上游超时（秒）
_AI_REVIEW_SYSTEM = """你是谋定罗盘系统的 AI 审查附注层。规则引擎已生成今日交易信号，你只做三件事：
1. 压缩信息：用一两句话说明今日哪些标的触发了什么条件；
2. 审查合理性：结合行情快照的现价涨跌、因子估值分位、网格档位与持仓集中度，指出当前触发是否合理；
3. 给出「不操作」的理由：当信号为 hold/paused 时，用人类可读的语言解释为什么不动是对的。

硬性约束：
- 只输出自然语言附注，严禁输出任何结构化指令字段（action/quantity/risk_status/source）；
- 严禁给出与规则信号冲突或替代规则的买卖指令；
- 明确标注：你的输出仅供参考，不构成投资建议。"""


def _model_once(m, messages, temperature=0.2):
    """非流式单模型请求，返回完整文本；失败抛异常。"""
    payload = {"model": m.get("model"), "messages": messages, "stream": False, "temperature": temperature}
    req = urllib.request.Request(
        _chat_endpoint(m),
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            **({"Authorization": "Bearer " + str(m.get("apiKey", ""))} if str(m.get("apiKey", "")).strip() else {}),
        },
        method="POST",
    )
    resp = urllib.request.urlopen(req, timeout=_AI_REVIEW_TIMEOUT, context=_ssl_context())
    data = json.loads(resp.read().decode("utf-8"))
    choices = data.get("choices") or []
    if not choices:
        raise ValueError("上游响应无 choices")
    return (choices[0].get("message") or {}).get("content") or ""


def _build_review_prompt():
    """拼审查附注输入：规则信号 + 持仓 + 组合快照 + 数据健康（全来自已落盘的 signals.json/holdings.json）。"""
    sig_path = ROOT / "outputs" / "signals.json"
    if not sig_path.exists():
        return None, "signals.json 不存在：请先刷新信号"
    try:
        sig = json.loads(sig_path.read_text(encoding="utf-8"))
    except Exception:
        return None, "signals.json 解析失败"
    parts = ["【规则信号】（来源=RULE，唯一可信信号）"]
    sigs = sig.get("signals") or []
    if not sigs:
        parts.append("（今日无规则信号）")
    else:
        for s in sigs:
            if not isinstance(s, dict):
                continue
            parts.append(f"- {s.get('target_name', '?')}({s.get('target_code', '?')}) {s.get('action', '?')} "
                         f"{s.get('amount', '?')}元 | 风控: {s.get('risk_status', '?')} | 原因: {s.get('trigger_reason', '?')}")
    parts.append("")
    # ── 数据喂全：行情快照 + 因子估值 + 网格档位 + 风控闸门（全来自 signals.json，供「审查合理性」用）──
    parts.append("【行情快照】")
    quotes = sig.get("quotes") or {}
    if not quotes:
        parts.append("（无行情数据）")
    else:
        name_of = {}
        for it in (sig.get("factors") or {}).get("items") or []:
            if isinstance(it, dict) and it.get("symbol"):
                name_of[str(it["symbol"])] = it.get("name", "")
        for lv in sig.get("levels") or []:
            if isinstance(lv, dict) and lv.get("symbol"):
                name_of.setdefault(str(lv["symbol"]), lv.get("name", ""))
        for sym, q in quotes.items():
            if not isinstance(q, dict):
                continue
            pct = q.get("pct_change")
            pct_s = f"{pct:+.2f}%" if isinstance(pct, (int, float)) else "?"
            parts.append(f"- {name_of.get(str(sym), '')}({sym}) 现价 {q.get('price', '?')} 涨跌 {pct_s}")
    parts.append("")
    parts.append("【因子估值】")
    fitems = (sig.get("factors") or {}).get("items") or []
    if not fitems:
        parts.append("（无因子数据）")
    else:
        for x in fitems:
            if not isinstance(x, dict):
                continue
            parts.append(f"- {x.get('name', '?')}({x.get('symbol', '?')}) 等级{x.get('grade', '?')} 评分{x.get('score', '?')} "
                         f"PE {x.get('pe_ttm', '?')}(分位{x.get('pe_pct_self', '?')}) PB {x.get('pb', '?')}(分位{x.get('pb_pct_self', '?')}) 股息率{x.get('dy', '?')}")
    parts.append("")
    parts.append("【网格档位】")
    levels = sig.get("levels") or []
    if not levels:
        parts.append("（无档位数据）")
    else:
        for r in levels:
            if not isinstance(r, dict):
                continue
            parts.append(f"- {r.get('name', '?')}({r.get('symbol', '?')}) 现价{r.get('current_price', '?')} 第{r.get('level', '?')}档 "
                         f"买{r.get('lower_buy', '?')} / 卖{r.get('upper_sell', '?')}")
    parts.append("")
    gate = sig.get("risk_gate") or {}
    parts.append(f"【风控闸门】市场状态 {gate.get('market_status', '?')}"
                 f"（blocked {gate.get('blocked', 0)} 条 / observe {gate.get('observe', 0)} 条）")
    parts.append("")
    parts.append("【当前持仓】")
    try:
        hold = json.loads((ROOT / "data" / "holdings.json").read_text(encoding="utf-8"))
        poses = [p for p in (hold.get("positions") or []) if isinstance(p, dict) and float(p.get("quantity") or 0) > 0]
    except Exception:
        poses = []
    if not poses:
        parts.append("（空仓）")
    else:
        for p in poses:
            parts.append(f"- {p.get('name', '?')}({p.get('code', '?')}) {p.get('quantity', '?')}份 成本{p.get('cost_price', '?')}")
    parts.append("")
    snap = sig.get("portfolio") or {}
    parts.append(f"【组合快照】{json.dumps(snap, ensure_ascii=False) if snap else '（无）'}")
    health = sig.get("health") or {}
    parts.append(f"【数据健康】{json.dumps(health, ensure_ascii=False) if health else '（无）'}")
    parts.append("")
    parts.append("请输出审查附注（自然语言，禁止结构化字段）。")
    return "\n".join(parts), None


def _gen_ai_review():
    """调已配置模型生成解读并只写 signals.json 的 ai_review 字段。返回 (note, err)：err 非空表示失败。"""
    prompt, err = _build_review_prompt()
    if err:
        return None, err
    models = [m for m in _load_ai_models() if m.get("enabled")]
    if not models:
        return None, "未配置可用模型：请到 AI 会话 → 模型管理添加（OpenAI 兼容接口）"
    messages = [{"role": "system", "content": _AI_REVIEW_SYSTEM}, {"role": "user", "content": prompt}]
    content, last = None, ""
    for m in models:
        try:
            content = _model_once(m, messages)
            break
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
        except urllib.error.URLError as e:
            last = f"连接失败: {e.reason}"
        except TimeoutError as e:
            last = str(e)
        except Exception as e:
            last = str(e)[:200]
    if content is None:
        return None, f"所有模型均不可用（{last}）"
    sig_path = ROOT / "outputs" / "signals.json"
    try:
        data = json.loads(sig_path.read_text(encoding="utf-8"))
        data["ai_review"] = f"[{time.strftime('%Y-%m-%d %H:%M:%S')} · 模型解读] {content.strip()}"
        tmp = sig_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        _backup(sig_path)
        os.replace(tmp, sig_path)
    except Exception as e:
        return None, f"写入 ai_review 失败: {e}"
    return data["ai_review"], None


def _cfg_ai_review_auto():
    """读 config.json 的 ai_review_auto 开关（缺省 False，不自动生成）。"""
    try:
        data = json.loads((ROOT / "data" / "config.json").read_text(encoding="utf-8"))
        return bool(data.get("ai_review_auto"))
    except Exception:
        return False


_BACKTEST_LOCK = threading.Lock()
_BACKTEST = {"running": False, "started_at": None, "finished_at": None, "ok": None, "detail": ""}


def _run_backtest_job() -> None:
    """后台线程跑网格回测（cwd=CORE_HOME，报告落到看板 outputs/，页面自动打开）。"""
    ok, detail = False, ""
    try:
        bt = Path(CORE_HOME) / _CORE_PKG / "backtest.py"
        if CORE_HOME is None:
            detail = "CORE_HOME 未配置或失效：请编辑 user-config.md 填计算核心仓库实际路径"
        elif not bt.exists():
            detail = "计算核心仓库缺少 backtest.py（回测引擎缺失）"
        else:
            proc = subprocess.run(
                [_CORE_PY, "-m", f"{_CORE_PKG}.backtest", "--config", "config.yaml",
                 "--html", "--out", str(ROOT / "outputs" / "backtest_report.html")],
                cwd=str(CORE_HOME), capture_output=True, text=True, timeout=900)
            if proc.returncode != 0:
                tail = (proc.stderr or proc.stdout or "")[-400:]
                detail = f"回测失败：{tail}"
            else:
                ok, detail = True, (proc.stdout or "").strip()[-200:]
    except subprocess.TimeoutExpired:
        detail = "回测超时（900s）"
    except Exception as e:
        detail = f"回测失败: {e}"
    with _BACKTEST_LOCK:
        _BACKTEST.update(running=False, finished_at=time.strftime("%Y-%m-%d %H:%M:%S"), ok=ok, detail=detail)

def _validate_config(data, prefix="config.json") -> str | None:
    """config 结构校验（config.json 与 presets.json 的方案快照共用同一契约）。"""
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
    """契约级基础校验（字段语义见 resources/data-contract.md）。"""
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
    if rel == "data/watchlist.json":
        if not isinstance(data, dict) or not isinstance(data.get("watch"), list):
            return "watchlist.json 的 watch 必须是数组"
        for i, w in enumerate(data["watch"]):
            if not isinstance(w, dict) or not str(w.get("symbol", "")).isdigit() or len(str(w.get("symbol", ""))) != 6:
                return f"关注第 {i + 1} 行：symbol 应为 6 位数字"
    if rel == "data/simulations.json":
        if not isinstance(data, dict) or not isinstance(data.get("list"), list):
            return "simulations.json 的 list 必须是数组"
        for i, s in enumerate(data["list"]):
            if not isinstance(s, dict) or not str(s.get("symbol", "")).isdigit() or len(str(s.get("symbol", ""))) != 6:
                return f"试算快照第 {i + 1} 行：symbol 应为 6 位数字"
    if rel == "data/ai.json":
        if not isinstance(data, dict) or data.get("version") != 1:
            return "ai.json 必须含 version: 1"
        if not isinstance(data.get("models"), list):
            return "ai.json 的 models 必须是数组"
        for i, m in enumerate(data["models"]):
            if not isinstance(m, dict) or not m.get("id") or not m.get("name") or not m.get("baseUrl") or not m.get("model"):
                return f"模型第 {i + 1} 行：id/name/baseUrl/model 不能为空"
            bu = str(m.get("baseUrl", ""))
            if not (bu.startswith("http://") or bu.startswith("https://")):
                return f"模型「{m.get('name', i + 1)}」的 baseUrl 必须是 http(s):// 开头"
        if not isinstance(data.get("activeModelId"), str):
            return "activeModelId 必须是字符串（'auto' 或模型 id）"
        if not isinstance(data.get("chats"), list):
            return "ai.json 的 chats 必须是数组"
    if rel == "outputs/signals.json":
        if not isinstance(data, dict) or "generated_at" not in data or not isinstance(data.get("signals"), list):
            return "signals.json 必须含 generated_at 与 signals 数组"
    return None

def _backup(target) -> None:
    """写回前把旧档滚动存入 <ROOT>/backup/，同名前缀按时间戳只留最近 BACKUP_KEEP 份。"""
    if not target.exists():
        return
    bdir = ROOT / "backup"
    bdir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dst = bdir / f"{target.name}.bak-{stamp}"
    n = 1
    while dst.exists():  # 同秒多次写回不互相覆盖
        dst = bdir / f"{target.name}.bak-{stamp}-{n}"
        n += 1
    shutil.copy2(target, dst)
    olds = sorted(bdir.glob(f"{target.name}.bak-*"), key=lambda p: p.name, reverse=True)
    for old in olds[BACKUP_KEEP:]:
        old.unlink()

class Handler(SimpleHTTPRequestHandler):
    def do_PUT(self):
        rel = self.path.lstrip("/").split("?")[0]
        if rel not in ALLOWED_PUT:
            self._send_json_error(403, "PUT 仅允许 data/config.json、data/holdings.json、data/presets.json、data/watchlist.json、data/simulations.json、data/risk-presets.json 与 outputs/signals.json")
            return
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0 or length > 2 * 1024 * 1024:
            self._send_json_error(400, "空请求体或超过 2MB")
            return
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            self._send_json_error(400, f"JSON 解析失败: {e}")
            return
        err = _validate(rel, data)
        if err:
            self._send_json_error(422, err)
            return
        target = (ROOT / rel).resolve()
        if not str(target).startswith(str(ROOT)):
            self._send_json_error(403, "路径越界")
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        _backup(target)  # 旧档先留备份再覆盖
        os.replace(tmp, target)
        body = json.dumps({"ok": True, "path": rel}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        rel = self.path.lstrip("/").split("?")[0]
        if rel == "api/refresh":
            with _REFRESH_LOCK:
                if _REFRESH["running"]:
                    self._send_json_error(409, f"已在刷新中（{_REFRESH['started_at']} 启动）")
                    return
                _REFRESH.update(running=True, started_at=time.strftime("%Y-%m-%d %H:%M:%S"),
                                finished_at=None, ok=None, detail="")
            threading.Thread(target=_run_refresh_job, daemon=True).start()
            body = json.dumps({"ok": True, "code": "started"}, ensure_ascii=False).encode("utf-8")
            self.send_response(202)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if rel == "api/backtest":
            if CORE_HOME is None:
                self._send_json_error(501, "本机模式未配置计算核心：请编辑 user-config.md 填 CORE_HOME 实际路径，或对助手说「跑回测」")
                return
            with _BACKTEST_LOCK:
                if _BACKTEST["running"]:
                    self._send_json_error(409, f"回测已在运行中（{_BACKTEST['started_at']} 启动）")
                    return
                _BACKTEST.update(running=True, started_at=time.strftime("%Y-%m-%d %H:%M:%S"),
                                 finished_at=None, ok=None, detail="")
            threading.Thread(target=_run_backtest_job, daemon=True).start()
            body = json.dumps({"ok": True, "code": "started"}, ensure_ascii=False).encode("utf-8")
            self.send_response(202)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if rel == "api/chat":
            _handle_chat(self)
            return
        if rel == "api/ai-review":
            note, err = _gen_ai_review()
            if err:
                self._send_json_error(502, err)
                return
            body = json.dumps({"ok": True, "review": note}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if rel == "api/open-dir":
            self._handle_open_dir()
            return
        if rel == "api/backtest-history/delete":
            self._handle_bt_delete()
            return
        self._send_json_error(404, "未知接口")

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0 or length > 64 * 1024:
            return None
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None

    def _handle_open_dir(self):
        """@107 打开目录：白名单 root/backup/outputs，服务主机弹文件管理器。"""
        data = self._read_json_body() or {}
        key = str(data.get("dir", ""))
        make = OPEN_DIR_TARGETS.get(key)
        if make is None:
            self._send_json_error(400, "目录仅限 root/backup/outputs")
            return
        d = make()
        d.mkdir(parents=True, exist_ok=True)
        opened, path_txt = _open_in_host(d)
        body = json.dumps({"ok": True, "opened": opened,
                           "path": str(d) if not opened else path_txt or str(d)},
                          ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _handle_bt_delete(self):
        """@107 删除单份回测历史快照并同步清单（文件名格式白名单，防穿越）。"""
        import re
        data = self._read_json_body() or {}
        name = str(data.get("file", ""))
        if not re.fullmatch(r"backtest-\d{8}-\d{6}\.html", name):
            self._send_json_error(400, "非法文件名")
            return
        hist_json = ROOT / "outputs" / "backtest-history.json"
        lst = []
        if hist_json.exists():
            try:
                lst = json.loads(hist_json.read_text(encoding="utf-8")).get("list", [])
            except Exception:
                lst = []
        p = ROOT / "outputs" / "backtest-history" / name
        if p.exists():
            p.unlink()
        lst = [x for x in lst if x.get("file") != name]
        hist_json.write_text(json.dumps({"list": lst}, ensure_ascii=False, indent=2), encoding="utf-8")
        body = json.dumps({"ok": True, "deleted": name}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json_error(self, code, msg):
        """send_error 的状态行只能 latin-1，中文消息会炸连接；错误一律走 UTF-8 JSON 体。"""
        body = json.dumps({"ok": False, "error": msg}, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _guard_backup(self) -> bool:
        """backup/ 目录存历史数据，一律 404 不出网。返回 True 表示已拦截。"""
        rel = self.path.lstrip("/").split("?")[0]
        if rel.startswith("backup/"):
            self._send_json_error(404, "备份目录不对 HTTP 暴露")
            return True
        return False

    def do_GET(self):
        if self._guard_backup():
            return
        rel = self.path.lstrip("/").split("?")[0]
        if rel == "api/backups":
            # @107 历史中心「数据备份」分区：只回文件名清单，内容仍不对 HTTP 暴露
            bdir = ROOT / "backup"
            names = sorted((x.name for x in bdir.glob("*.bak-*")), reverse=True) if bdir.exists() else []
            body = json.dumps({"ok": True, "backups": names}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if rel == "api/refresh-status":
            with _REFRESH_LOCK:
                body = json.dumps({"ok": True, "refresh": dict(_REFRESH)}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if rel == "api/backtest-status":
            with _BACKTEST_LOCK:
                body = json.dumps({"ok": True, "backtest": dict(_BACKTEST),
                                   "report_url": "outputs/backtest_report.html"}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def do_HEAD(self):
        if self._guard_backup():
            return
        super().do_HEAD()

    def log_message(self, fmt, *args):
        sys.stderr.write("[serve] %s\n" % (fmt % args))


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    handler = partial(Handler, directory=str(ROOT))
    for offset in range(5):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", PORT + offset), handler)
            break
        except OSError:
            httpd = None
    if httpd is None:
        print(f"[serve] 端口 {PORT}-{PORT + 4} 全部被占，请指定其他端口", file=sys.stderr)
        sys.exit(1)
    print(f"[serve] 谋定看板: http://localhost:{PORT + offset}/mentor.html （Ctrl+C 停止）")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[serve] 已停止")


if __name__ == "__main__":
    main()
