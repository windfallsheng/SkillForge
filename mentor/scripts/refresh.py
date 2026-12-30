#!/usr/bin/env python3
"""谋定 · 刷新信号：挂载计算核心仓库，拉数 → 引擎计算 → 聚合落 outputs/signals.json。

用法：python3 refresh.py --dir <看板目录> --core <计算核心仓库路径>
原则：只做编排，不拷贝引擎逻辑（引擎单一真相源在计算核心仓库包内，包名 core/pyxis 自动探测）；
      signals.json 全量覆写、tmp+rename 原子落盘；覆写前旧档滚动备份到 <看板>/backup/
      （只留最近 3 份，与 serve.py 同一约定）。
"""
import argparse
import json
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

BACKUP_KEEP = 3  # 滚动备份上限：signals.json 只留最近 N 份


def _load_skill_version(py_path: Path) -> str:
    """读 skill 包/产物根 deploy-version 文件（deploy@x.y.z → x.y.z），页脚对外展示用；读不到返回空串（页脚降级只显「谋定」）。"""
    try:
        raw = (py_path.parent.parent / "deploy-version").read_text(encoding="utf-8").strip()
        return raw.split("@", 1)[1] if "@" in raw else raw
    except Exception:
        return ""

DEFAULT_CFG = {
    "capital": 50000,
    "grid": {
        "grid_step": 0.025, "base_ratio": 0.4, "levels": 5, "level_amount": 4000,
        "max_position_ratio": 0.2, "stop_loss_ratio": 0.1, "floor_buffer": 0.1, "lookback_days": 120,
        "targets": [
            {"symbol": "510888", "name": "示例ETF", "type": "etf"},
            {"symbol": "600000", "name": "示例银行", "type": "stock", "level_amount": 3000},
        ],
    },
    "risk": {"reserve_liquidity": 0.12, "max_total_position": 0.88, "single_side_down_days": 3},
    "convertible_bond": {
        "max_holdings": 7, "per_amount": 3500, "max_position_ratio": 0.15,
        "double_low_top": 7, "buy_price_max": 124.0, "buy_premium_max": 20.0,
        "sell_price_gt": 130.0, "sell_premium_gt": 30.0,
        "sell_double_low_pct": 0.2, "combo_stop_loss": 0.08,
    },
}

HOLDINGS_COLS = ["type", "code", "name", "quantity", "cost_price", "current_price", "note"]


def _load_json(path: Path, fallback):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return fallback


def _last_close(market_dir: Path, symbol: str):
    """parquet 最新收盘、日期与涨跌幅%（quotes 区块用；无 pct_change 列时按前收自算）。"""
    f = market_dir / f"{symbol}.parquet"
    if not f.exists():
        return None, None, None
    try:
        import pandas as pd
        df = pd.read_parquet(f)
        if df.empty:
            return None, None, None
        last = df.iloc[-1]
        close = last.get("close", last.get("price", None))
        date_str = str(last.get("date", ""))[:10]
        pct = last.get("pct_change", None)
        if pct is None and len(df) > 1:
            prev = float(df.iloc[-2].get("close"))
            pct = round((float(close) / prev - 1) * 100, 2) if prev else None
        return ((float(close) if close is not None else None), date_str,
                (float(pct) if pct is not None else None))
    except Exception:
        return None, None, None


def _factor_for(sym: str):
    """单只个股基本面因子（@22 起）：akshare 乐咕乐股历史 PE/PB → 当前值自身历史分位 + 最新股息率。

    免 cookie、免登录（与转债 JSL 无关）；失败返回 None，不阻塞刷新主链。
    """
    try:
        import akshare as ak
        import pandas as pd
        full = ("sh" if str(sym).startswith(("5", "6", "9")) else "sz") + str(sym)
        df = ak.stock_a_indicator_lg(symbol=full)
        if df is None or not len(df):
            return None
        last = df.iloc[-1]
        pe_ttm = float(last["pe_ttm"]) if pd.notna(last.get("pe_ttm")) else None
        pb = float(last["pb"]) if pd.notna(last.get("pb")) else None
        dy = float(last["dv_ttm"]) if pd.notna(last.get("dv_ttm")) else None

        def pct_of(col):
            if col not in df.columns or pd.isna(last.get(col)):
                return None
            vals = df[col].dropna()
            if not len(vals):
                return None
            return round(float((vals < last[col]).mean()), 4)

        return {"pe_ttm": pe_ttm, "pb": pb, "dy": dy,
                "pe_pct_self": pct_of("pe_ttm"), "pb_pct_self": pct_of("pb")}
    except Exception:
        return None


def _load_factors(fetch_list: list):
    """并发拉个股基本面因子并打分（@22 起）：估值分位越低分越高，PE/PB 双因子平均。

    失败只告警不阻塞——因子卡无数据时页面提示「本次未取到因子」。
    """
    out: dict = {}
    warns: list = []
    stocks = [t for t in fetch_list if t.get("type") == "stock"]
    if not stocks:
        return out, warns

    def one(t):
        return str(t["symbol"]), t.get("name", str(t["symbol"])), _factor_for(str(t["symbol"]))

    if len(stocks) > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=min(4, len(stocks))) as ex:
            res = list(ex.map(one, stocks))
    else:
        res = [one(stocks[0])]
    for sym, name, f in res:
        if not f:
            warns.append(f"[{sym}] 基本面因子拉取失败（免费源限流或代码非个股）")
            continue
        legs = []
        if f["pe_pct_self"] is not None:
            legs.append((1 - f["pe_pct_self"]) * 100)
        if f["pb_pct_self"] is not None:
            legs.append((1 - f["pb_pct_self"]) * 100)
        if not legs:
            warns.append(f"[{sym}] PE/PB 数据缺失，未打分")
            continue
        score = round(sum(legs) / len(legs))
        grade = "S" if score >= 80 else "A" if score >= 65 else "B" if score >= 50 else "C" if score >= 35 else "D"
        out[sym] = {"symbol": sym, "name": name, "pe_ttm": f["pe_ttm"], "pb": f["pb"], "dy": f["dy"],
                    "pe_pct_self": f["pe_pct_self"], "pb_pct_self": f["pb_pct_self"],
                    "score": score, "grade": grade,
                    "note": "自身历史分位打分（估值越低分越高，PE/PB 双因子平均）"}
    return out, warns


def _backup(wd, target) -> None:
    """落盘前把旧档滚动存入 <DIR>/backup/，同名前缀按时间戳只留最近 BACKUP_KEEP 份。"""
    if not target.exists():
        return
    bdir = wd / "backup"
    bdir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dst = bdir / f"{target.name}.bak-{stamp}"
    n = 1
    while dst.exists():  # 同秒多次刷新不互相覆盖
        dst = bdir / f"{target.name}.bak-{stamp}-{n}"
        n += 1
    shutil.copy2(target, dst)
    olds = sorted(bdir.glob(f"{target.name}.bak-*"), key=lambda p: p.name, reverse=True)
    for old in olds[BACKUP_KEEP:]:
        old.unlink()


def _telegram_send(tg: dict, text: str) -> None:
    """Telegram Bot 推送（@123 起）：标准库 urllib，无第三方依赖。"""
    token = str(tg.get("token") or "").strip()
    chat = str(tg.get("chat_id") or "").strip()
    if not token or not chat:
        raise RuntimeError("Telegram token/chat_id 未配置")
    import urllib.request
    url = "https://api.telegram.org/bot" + token + "/sendMessage"
    data = json.dumps({"chat_id": chat, "text": text}).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if not body.get("ok"):
        raise RuntimeError(str(body.get("description", "unknown"))[:200])
    print("[谋定] Telegram 推送成功 → " + chat)


def _smtp_send(sm: dict, text: str) -> None:
    """SMTP 邮件推送（@123 起）：标准库 smtplib，SSL/STARTTLS 双模式。"""
    import smtplib
    from email.mime.text import MIMEText
    host = str(sm.get("host") or "").strip()
    sender = str(sm.get("from") or "").strip()
    pwd = str(sm.get("password") or "")
    to = str(sm.get("to") or "").strip()
    if not host or not sender or not to:
        raise RuntimeError("SMTP host/发件/收件未配置")
    port = int(sm.get("port") or 465)
    msg = MIMEText(text, "plain", "utf-8")
    msg["Subject"] = "谋定 · 纪律提醒"
    msg["From"] = sender
    msg["To"] = to
    if str(sm.get("mode")) == "starttls":
        with smtplib.SMTP(host, port, timeout=15) as s:
            s.starttls()
            if pwd:
                s.login(sender, pwd)
            s.sendmail(sender, [to], msg.as_string())
    else:
        with smtplib.SMTP_SSL(host, port, timeout=15) as s:
            if pwd:
                s.login(sender, pwd)
            s.sendmail(sender, [to], msg.as_string())
    print("[谋定] SMTP 推送成功 → " + to)


def _push_alerts(wd: Path, cfg: dict, payload: dict) -> None:
    """推送纪律提醒（@123 起）：档位到价提醒 + 计划偏离，Telegram / SMTP 送达。

    与页面「网格阶梯 @122 到价提醒」「持仓 @122 计划偏离」同口径：现价距最近卖/买档
    < alert_pct 提醒；总仓位 / 单标的占比超上限提醒。静默去重：同一 key 在 requiet_hours
    内只推一次（outputs/push-state.json 记上次推送时刻），条件解除即移除、再次命中重新推。
    未配置通道或推送失败均不阻塞刷新链。
    """
    p = cfg.get("push") if isinstance(cfg, dict) else None
    if not isinstance(p, dict) or str(p.get("channel", "none")) not in ("telegram", "smtp"):
        return

    alert_pct = float(p.get("alert_pct") or 0.02)
    quiet = max(1.0, float(p.get("requiet_hours") or 12)) * 3600
    hits = []  # (key, 类别, 文本)

    # ── 到价提醒：按标的聚合档位，现价距最近卖/买档距离 ──
    groups: dict = {}
    for lv in payload.get("levels", []):
        sym = str(lv.get("symbol", ""))
        if not sym:
            continue
        groups.setdefault(sym, {"name": lv.get("name", sym), "rows": []})
        groups[sym]["rows"].append(lv)
    for sym, g in groups.items():
        rows = g["rows"]
        if not rows:
            continue
        cur = float(rows[0].get("current_price") or 0)
        if cur <= 0:
            continue
        sells = sorted(float(r.get("upper_sell") or 0) for r in rows
                       if float(r.get("upper_sell") or 0) > cur)
        buys = sorted((float(r.get("lower_buy") or 0) for r in rows
                       if float(r.get("lower_buy") or 0) < cur), reverse=True)
        up = (sells[0] - cur) / cur if sells else None
        dn = (cur - buys[0]) / cur if buys else None
        parts = []
        if up is not None and up <= alert_pct:
            parts.append("距卖档 %.3f 仅 %.1f%%" % (sells[0], up * 100))
        if dn is not None and dn <= alert_pct:
            parts.append("距买档 %.3f 仅 %.1f%%" % (buys[0], dn * 100))
        if parts:
            hits.append(("lv:" + sym, "lv",
                         "· %s（%s）现价 %.3f，" % (g["name"], sym, cur) + "；".join(parts)))

    # ── 计划偏离：总仓位 / 单标的占比超上限 ──
    snap = payload.get("portfolio") or {}
    pos_pct = float(snap.get("position_pct") or 0)
    max_pos = float((cfg.get("risk") or {}).get("max_total_position") or 0.88)
    if pos_pct > max_pos * 100:
        hits.append(("pf:total", "pf",
                     "· 总仓位 %.1f%% 已超上限 %.0f%%" % (pos_pct, max_pos * 100)))
    mx = float(snap.get("max_single") or 0)
    max_share = float((cfg.get("grid") or {}).get("max_position_ratio") or 0.2)
    if max_share > 0 and mx > max_share * 100:
        hits.append(("pf:single", "pf",
                     "· 单一标的占比 %.1f%% 已超上限 %.0f%%" % (mx, max_share * 100)))

    # ── 静默去重 + 状态维护（无命中也清理已解除的 key） ──
    state_path = wd / "outputs" / "push-state.json"
    state = _load_json(state_path, {"items": {}})
    items = state.get("items", {}) if isinstance(state, dict) else {}
    now = time.time()
    live = set(k for k, _c, _t in hits) | set(k for k in items.keys() if k.startswith("report:"))  # @148 report: 键由 _push_report 维护，不参与解除清理
    fresh = []
    for key, _c, _t in hits:
        if float(items.get(key) or 0) + quiet <= now:
            items[key] = now
            fresh.append(key)
    for key in list(items.keys()):
        if key not in live:
            del items[key]
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps({"items": items}, ensure_ascii=False, indent=2), encoding="utf-8")

    fresh_hits = [(c, t) for k, c, t in hits if k in fresh]
    if not fresh_hits:
        return

    # ── 组装消息并发送 ──
    lv_lines = [t for c, t in fresh_hits if c == "lv"]
    pf_lines = [t for c, t in fresh_hits if c == "pf"]
    body = "📣 谋定 · 纪律提醒 " + datetime.now().strftime("%m-%d %H:%M") + "\n"
    if lv_lines:
        body += "\n⏰ 到价提醒：\n" + "\n".join(lv_lines)
    if pf_lines:
        body += "\n⚠️ 计划偏离：\n" + "\n".join(pf_lines)
    body += "\n（自动消息，仅供纪律参考，不构成操作指令）"

    try:
        if str(p.get("channel")) == "telegram":
            _telegram_send(p.get("telegram") or {}, body)
        else:
            _smtp_send(p.get("smtp") or {}, body)
    except Exception as e:
        print("[谋定] 推送失败：%s（不阻塞刷新链）" % e, file=sys.stderr)


def _trades_stats(wd: Path) -> dict:
    """@148 交易流水 FIFO 配对：累计已实现盈亏 + 胜率 + 本月已实现盈亏。

    与页面交易流水弹窗同口径：按 code 分组、按 at 排序，买入入队（含费单价），
    卖出从队首配对，逐笔盈亏归属卖出笔的 at 所在月份；无流水文件时全为 0。
    """
    out = {"total": 0.0, "wins": 0, "sells": 0, "month": 0.0}
    td = _load_json(wd / "data" / "trades.json", None)
    if not isinstance(td, dict) or not isinstance(td.get("trades"), list):
        return out
    ym = datetime.now().strftime("%Y-%m")
    queue: dict = {}
    for t in sorted(td["trades"], key=lambda x: str(x.get("at", ""))):
        code = str(t.get("code", ""))
        at = str(t.get("at", ""))
        qty = float(t.get("qty") or 0)
        price = float(t.get("price") or 0)
        fee = float(t.get("fee") or 0)
        if not (code and qty > 0 and price > 0):
            continue
        if t.get("dir") == "buy":
            queue.setdefault(code, []).append([price + fee / qty, qty])
        elif t.get("dir") == "sell":
            unit_net = price - fee / qty
            q = queue.setdefault(code, [])
            take, pnl = qty, 0.0
            while q and take > 1e-9:
                head = q[0]
                if head[1] <= take + 1e-9:
                    pnl += (unit_net - head[0]) * head[1]
                    take -= head[1]
                    q.pop(0)
                else:
                    pnl += (unit_net - head[0]) * take
                    head[1] -= take
                    take = 0.0
            out["total"] += pnl
            out["sells"] += 1
            if pnl > 0:
                out["wins"] += 1
            if at.startswith(ym):
                out["month"] += pnl
    return out


def _push_report(wd: Path, cfg: dict, payload: dict) -> None:
    """@148 每日复盘推送：push.report_daily 开启时，每天最多推一次当日复盘摘要。

    摘要覆盖：市场风控状态 / 今日信号买卖计数 / 总仓位与单一标的占比 / 本月已实现
    盈亏与胜率（data/trades.json FIFO 配对）/ 数据健康。静默去重：push-state.json
    记 report:YYYY-MM-DD 键，当天已推即跳过；未配置通道或推送失败均不阻塞刷新链。
    """
    p = cfg.get("push") if isinstance(cfg, dict) else None
    if not isinstance(p, dict) or str(p.get("channel", "none")) not in ("telegram", "smtp"):
        return
    if not p.get("report_daily"):
        return

    state_path = wd / "outputs" / "push-state.json"
    state = _load_json(state_path, {"items": {}})
    items = state.get("items", {}) if isinstance(state, dict) else {}
    key = "report:" + datetime.now().strftime("%Y-%m-%d")
    if key in items:
        return
    items[key] = time.time()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps({"items": items}, ensure_ascii=False, indent=2), encoding="utf-8")

    rg = payload.get("risk_gate") or {}
    ms = str(rg.get("market_status") or "normal")
    ms_cn = {"normal": "正常", "observe": "观察", "blocked": "阻断"}.get(ms, ms)
    sigs = payload.get("signals") or []
    buys = sum(1 for s in sigs if str(s.get("action", "")).lower() == "buy")
    sells = sum(1 for s in sigs if str(s.get("action", "")).lower() == "sell")
    snap = payload.get("portfolio") or {}
    ts = _trades_stats(wd)
    rate = ("%.0f%%" % (ts["wins"] / ts["sells"] * 100)) if ts["sells"] else "暂无卖出"
    h = payload.get("health") or {}
    warns = len(h.get("global_warnings") or [])
    sign = "+" if ts["month"] >= 0 else "-"

    body = "📋 谋定 · 每日复盘 " + datetime.now().strftime("%m-%d") + "\n"
    body += "\n· 市场风控：%s（阻断 %d · 观察 %d）" % (ms_cn, int(rg.get("blocked") or 0), int(rg.get("observe") or 0))
    body += "\n· 今日信号：买入 %d · 卖出 %d" % (buys, sells)
    body += "\n· 仓位：总仓位 %.1f%% · 单一标的最高 %.1f%%" % (
        float(snap.get("position_pct") or 0), float(snap.get("max_single") or 0))
    body += "\n· 本月已实现盈亏：%s%.2f 元（胜率 %s）" % (sign, abs(ts["month"]), rate)
    body += "\n· 数据健康：%s（警告 %d 条）" % ("OK" if h.get("ok") else "异常", warns)
    body += "\n\n（自动消息，仅供复盘参考，不构成操作指令）"




    try:
        if str(p.get("channel")) == "telegram":
            _telegram_send(p.get("telegram") or {}, body)
        else:
            _smtp_send(p.get("smtp") or {}, body)
    except Exception as e:
        print("[谋定] 复盘推送失败：%s（不阻塞刷新链）" % e, file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="谋定 · 刷新信号（拉数→引擎→落 signals.json）")
    parser.add_argument("--dir", default=str(Path.home() / "mentor"), help="看板落盘根目录")
    parser.add_argument("--core", default=str(Path.home() / "Pyxis"), help="计算核心仓库路径（对应 user-config.md 的 CORE_HOME）")
    args = parser.parse_args()

    wd = Path(args.dir).expanduser()
    px = Path(args.core).expanduser()
    # 计算核心包名自动探测：core 优先（部署包）、pyxis 兼容（私有仓库）——挂载目录不感知包名
    if (px / "core").is_dir():
        pkg_name = "core"
    elif (px / "pyxis").is_dir():
        pkg_name = "pyxis"
    else:
        print(f"[谋定] 错误：计算核心不在 {px}，请检查 user-config.md 的 CORE_HOME（绝不内置副本硬跑）",
              file=sys.stderr)
        return 1

    # JSL_COOKIE 双通道（@21 起）：环境变量优先；缺失时从技能 user-config.md 读并透传给计算核心 fetch_cb
    # （集思录全量双低数据需 cookie，免 cookie 仅约 30 行不足以全市场排序）
    if not os.environ.get("JSL_COOKIE"):
        _ucfg = Path(__file__).resolve().parent.parent / "user-config.md"
        try:
            import re as _re_cfg
            _cm = _re_cfg.search(r"JSL_COOKIE:\s*(\S+)", _ucfg.read_text(encoding="utf-8"))
            if _cm and _cm.group(1):
                os.environ["JSL_COOKIE"] = _cm.group(1)
        except Exception:
            pass  # 读不到 cookie 时不阻塞：fetch_cb 会按免 cookie 受限模式告警

    # 引擎依赖 pandas/akshare/baostock：当前解释器缺失且计算核心仓库自带 .venv 时，切到 venv 重跑自身
    # （venv python3 是指向基础解释器的 symlink，不能用 resolve 比较；venv 内运行时 sys.prefix 指向 venv 目录）
    venv_py = px / ".venv" / "bin" / "python3"
    if venv_py.is_file() and sys.prefix != str(px / ".venv"):
        try:
            import pandas  # noqa: F401
        except ModuleNotFoundError:
            os.execv(str(venv_py), [str(venv_py), str(Path(__file__).resolve()), *sys.argv[1:]])

    sys.path.insert(0, str(px))
    try:
        import pandas as pd
    except ModuleNotFoundError:
        print("[谋定] 依赖缺失：pandas。请 pip3 install pandas akshare baostock requests", file=sys.stderr)
        return 2
    import importlib
    try:
        fetch_market = importlib.import_module(f"{pkg_name}.fetch_market")
        fetch_cb = importlib.import_module(f"{pkg_name}.fetch_cb")
        fetch_indices = importlib.import_module(f"{pkg_name}.fetch_indices")
        grid_engine = importlib.import_module(f"{pkg_name}.grid_engine")
        cb_engine = importlib.import_module(f"{pkg_name}.cb_engine")
        risk_gate = importlib.import_module(f"{pkg_name}.risk_gate")
    except ModuleNotFoundError as e:
        print(f"[谋定] 依赖缺失：{e.name}。请 pip3 install akshare baostock", file=sys.stderr)
        return 2

    warnings: list[str] = []

    # ── 1/2. 读参数与持仓 ──────────────────────────────────
    cfg = _load_json(wd / "data" / "config.json", None)
    if not isinstance(cfg, dict) or "capital" not in cfg:
        cfg = DEFAULT_CFG
        warnings.append("config.json 缺失/损坏，用默认参数")
    hd = _load_json(wd / "data" / "holdings.json", {"positions": []})
    # 关注池（@22 起）：盯着的、还没纳入网格的标的——行情与因子一并拉，阶梯预览由页面算
    wl = _load_json(wd / "data" / "watchlist.json", {"watch": []})
    watch_items = [{"symbol": str(w.get("symbol", "")), "name": w.get("name", ""),
                    "type": w.get("type", "stock")} for w in wl.get("watch", [])
                   if isinstance(w, dict) and str(w.get("symbol", "")).isdigit()]
    try:
        positions = [
            {"type": p.get("type", "stock"), "code": str(p.get("code", "")), "name": p.get("name", ""),
             "quantity": int(p.get("quantity") or 0), "cost_price": float(p.get("cost_price") or 0),
             "current_price": 0.0, "note": p.get("note", "")}
            for p in hd.get("positions", []) if isinstance(p, dict)
        ]
    except Exception:
        positions = []
        warnings.append("holdings.json 损坏，持仓按空处理")
    holdings = pd.DataFrame(positions, columns=HOLDINGS_COLS) if positions else pd.DataFrame(columns=HOLDINGS_COLS)

    # ── 目录 ──────────────────────────────────────────────
    market_dir = wd / "data" / "market"
    market_dir.mkdir(parents=True, exist_ok=True)
    cb_file = wd / "data" / "cb.parquet"
    out_dir = wd / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    # ── 3/4/5. 拉行情与转债（并发 4 路：akshare 慢时总耗时≈单标的 × 批数，不再串行累加） ──
    health_markets: dict = {}
    targets = cfg["grid"].get("targets", [])
    # @22：关注池标的并入拉取（行情/因子全覆盖；与 targets 同代码去重，不重复拉）
    fetch_list = list(targets) + [w for w in watch_items
                                  if not any(str(t.get("symbol")) == w["symbol"] for t in targets)]

    def _fetch_one(t):
        symbol, mtype = str(t["symbol"]), t.get("type", "etf")
        try:
            status = fetch_market.fetch(symbol, mtype, market_dir / f"{symbol}.parquet")
        except Exception as e:
            status = {"ok": False, "source": "none", "last_date": "", "stale": True, "warnings": [str(e)]}
        return symbol, status

    if len(targets) > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=min(4, len(targets))) as ex:
            for symbol, status in ex.map(_fetch_one, targets):
                health_markets[symbol] = status
    else:
        for t in targets:
            symbol, status = _fetch_one(t)
            health_markets[symbol] = status
    # @22：关注池标的（仅新增部分）同样并发拉行情
    if len(fetch_list) > len(targets):
        extra = fetch_list[len(targets):]
        from concurrent.futures import ThreadPoolExecutor as _TPE
        with _TPE(max_workers=min(4, len(extra))) as ex:
            for symbol, status in ex.map(_fetch_one, extra):
                health_markets[symbol] = status
    for symbol, status in health_markets.items():
        for w in status.get("warnings", []):
            warnings.append(f"[{symbol}] {w}")

    try:
        health_cb = fetch_cb.fetch(cb_file, stale_days=7)
    except Exception as e:
        health_cb = {"ok": False, "warnings": [str(e)]}
    for w in health_cb.get("warnings", []):
        warnings.append(f"[cb] {w}")

    # ── 5.5 大盘指数（A股/港股/美股，新浪轻量源 + BaoStock 备源） ──
    try:
        idx_list, idx_vals, idx_warns = fetch_indices.fetch()
    except Exception as e:
        idx_list, idx_vals, idx_warns = [], [], [f"指数拉取失败：{e}"]
    warnings.extend(f"[index] {w}" for w in idx_warns)

    # ── 5.6 基本面因子打分卡（@22 起）：akshare 免费源，免 cookie；个股才有 PE/PB 因子 ──
    factors, factor_warns = _load_factors(fetch_list)
    warnings.extend(f"[factor] {w}" for w in factor_warns)

    # ── 6. 引擎计算 ───────────────────────────────────────
    levels, grid_sigs = grid_engine.run(cfg, market_dir, holdings)
    try:
        cb_sigs = cb_engine.run(cfg, cb_file, holdings)
    except Exception as e:
        cb_sigs = pd.DataFrame()
        warnings.append(f"转债引擎异常，本轮跳过转债信号：{e}")
    frames = [f for f in (grid_sigs, cb_sigs) if not f.empty]
    if frames:
        signals = pd.concat(frames, ignore_index=True)
    else:
        signals = pd.DataFrame(columns=["priority", "target_type", "target_code", "target_name",
                                        "action", "amount", "trigger_reason", "risk_status",
                                        "source", "date"])
    signals = risk_gate.check(cfg, signals, holdings, market_dir)
    try:
        snap = risk_gate.snapshot(cfg, holdings, market_dir)
    except Exception as e:
        snap = {}
        warnings.append(f"组合快照失败：{e}")

    # ── 7. 聚合 signals.json（字段契约 data-contract.md 4.3） ──
    def _records(df) -> list[dict]:
        out = []
        for _, row in df.iterrows():
            rec = {}
            for k, v in row.items():
                if hasattr(v, "isoformat"):
                    rec[str(k)] = v.isoformat()
                elif hasattr(v, "item"):
                    rec[str(k)] = v.item()
                else:
                    rec[str(k)] = v
            out.append(rec)
        return out

    quotes = {}
    for t in fetch_list:
        symbol = str(t["symbol"])
        close, date_str, pct = _last_close(market_dir, symbol)
        if close is not None:
            quotes[symbol] = {"price": close, "date": date_str or "",
                              "pct_change": pct,
                              "src": health_markets.get(symbol, {}).get("source", "unknown")}

    risk_statuses = [str(s.get("risk_status", "pass")) for s in _records(signals)]
    market_status = "normal"
    if "blocked" in risk_statuses:
        market_status = "blocked"
    elif "observe" in risk_statuses:
        market_status = "observe"

    health_payload = {
        "ok": bool(health_markets) and all(bool(m.get("ok")) for m in health_markets.values())
              and bool(health_cb.get("ok")),
        # @114 健康面板触发时间（本次刷新完成时刻，页面据此展示「最近刷新」）
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "markets": {sym: {"source": st.get("source", "unknown"),
                          "stale": bool(st.get("stale")),
                          "last_success": st.get("last_success"),   # @44 最近成功拉取时间 HH:MM:SS
                          "warnings": st.get("warnings", [])}
                    for sym, st in health_markets.items()},
        "cb": {"source": health_cb.get("source", "unknown"),
               "last_success": health_cb.get("last_success"),
               "warnings": health_cb.get("warnings", [])},
    }
    if warnings:
        health_payload.setdefault("global_warnings", warnings)

    # ── 6.6 转债轮动排行（@125 起）：全量双低排序前 20，供页面轮动排序器多维排序 ──
    cb_ranking = []
    cb_updated = ""   # @126 转债数据文件修改时刻（数据可信度标注，缺失留空）
    try:
        if cb_file.exists():
            import pandas as pd
            cb_updated = datetime.fromtimestamp(cb_file.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            _cdf = pd.read_parquet(cb_file)
            _cols = [c for c in ["code", "name", "price", "premium_rt", "double_low", "ytm"] if c in _cdf.columns]
            if _cols:
                _cdf = _cdf[_cols].copy()
                for _c in ["price", "premium_rt", "double_low", "ytm"]:
                    if _c in _cdf.columns:
                        _cdf[_c] = pd.to_numeric(_cdf[_c], errors="coerce")
                if "double_low" in _cdf.columns:
                    _cdf = _cdf.sort_values("double_low", na_position="last").head(20)
                cb_ranking = json.loads(_cdf.to_json(orient="records", force_ascii=False))
    except Exception:
        cb_ranking = []

    payload = {
        "version": _load_skill_version(Path(__file__).resolve()),
        "generated_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S%z") + "+08:00",
        "source": "RULE",
        "quotes": quotes,
        "market": {"indices": idx_list,
                   "valuations": idx_vals,
                   "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
        "signals": _records(signals),
        "levels": _records(levels),
        "factors": {"items": list(factors.values()), "warnings": factor_warns,
                    "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
        "portfolio": snap,
        "risk_gate": {"market_status": market_status,
                      "blocked": risk_statuses.count("blocked"),
                      "observe": risk_statuses.count("observe")},
        "cb": {"candidates": [r for r in _records(cb_sigs) if str(r.get("action", "")).lower() == "buy"],
               "sells": [r for r in _records(cb_sigs) if str(r.get("action", "")).lower() == "sell"],
               "ranking": cb_ranking,
               "source": "集思录",
               "updated_at": cb_updated},
        "health": health_payload,
        "ai_review": "",
    }

    # ── 8. 原子落盘（覆写前旧档滚动备份）──────────────────
    tmp = out_dir / "signals.json.tmp"
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _backup(wd, out_dir / "signals.json")  # 旧档先留备份再覆盖
    os.replace(tmp, out_dir / "signals.json")

    # ── 9. 收尾摘要 ───────────────────────────────────────
    n = len(payload["signals"])
    print(f"[谋定] 已刷新：{n} 条操作、风控状态 {market_status}、"
          f"健康警告 {len(warnings)} 条 → {out_dir / 'signals.json'}（页面刷新即见）")
    for s in payload["signals"][:10]:
        print(f"  · [{s.get('priority', '?')}] {s.get('action', '?').upper()} {s.get('target_name', '')} "
              f"| {s.get('trigger_reason', '')} | {s.get('risk_status', '?')}")

    # ── 9.5 推送通道（@123 起）：到价提醒 + 计划偏离，未配置静默跳过 ──
    _push_alerts(wd, cfg, payload)
    _push_report(wd, cfg, payload)  # @148 每日复盘推送（report_daily 开启时每天最多一次）

    return 0


if __name__ == "__main__":
    sys.exit(main())
