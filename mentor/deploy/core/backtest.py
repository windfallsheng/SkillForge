# -*- coding: utf-8 -*-
"""L4 回测 · 网格规则重放（风控导向压力测试，非量化寻优）。

重放 config.yaml 当前生效的网格规则，回答三个问题：
- Q1 最坏亏多少（最大回撤 + 回撤持续时间）
- Q2 什么行情失效（分年收益 vs 买入持有基准）
- Q3 风控起了什么作用（风险事件账本）

网格语义（与看板档位表一致）：锚定网格——现价触上档（锚价 ×(1+step)）卖出 1 档、
触下档买入 1 档，成交后锚点重置为成交价。风控闸门与实盘同源：
单标的上限 / 总仓位上限 / 预留流动性 / floor 跌破暂停 / 浮亏止损暂停。

简化假设（报告必声明）：T+1 成交、按当日收盘价成交、双边成本 0.1%、100 股整手、
停牌/涨跌停不建模、分红忽略。

用法：
    python -m core.backtest --config config.yaml --out outputs/backtest_default.json
    python -m core.backtest --html --out outputs/backtest_default.html
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

import pandas as pd
import yaml

COST = 0.001          # 双边成本（单边千一）
LOT = 100             # 整手股数
TRADING_DAYS = 252    # 年化折算


# ── 回测引擎 ────────────────────────────────────────────────
def _load_series(targets, market_dir) -> tuple[dict, list]:
    """载入标的日线，取所有标的日期交集。返回 {symbol: df} 与日期列表。"""
    series: dict = {}
    for t in targets:
        sym = str(t["symbol"])
        f = Path(market_dir) / f"{sym}.parquet"
        if not f.exists():
            continue
        df = pd.read_parquet(f).sort_values("date").reset_index(drop=True)
        df.attrs["mtype"] = t.get("type", "etf")
        series[sym] = df
    if not series:
        raise RuntimeError("无可用日线数据（data/market/*.parquet）")
    dates = None
    for df in series.values():
        d = pd.Index(df["date"])
        dates = d if dates is None else dates.intersection(d)
    return series, [str(x)[:10] for x in sorted(dates)]


def run(cfg: dict, market_dir: str) -> dict:
    capital = float(cfg["capital"])
    g = cfg["grid"]
    risk = cfg["risk"]
    targets = g.get("targets", [])
    step = float(g["grid_step"])
    base_ratio = float(g["base_ratio"])
    stop_loss = float(g["stop_loss_ratio"])
    floor_buffer = float(g["floor_buffer"])
    lookback = int(g["lookback_days"])
    max_pos = float(g["max_position_ratio"])
    max_total = float(risk["max_total_position"])
    reserve = float(risk["reserve_liquidity"])
    level_amt = {str(t["symbol"]): float(t.get("level_amount", g["level_amount"]))
                 for t in targets}

    series, dates = _load_series(targets, market_dir)

    # ── 账户状态 ──
    cash = capital
    pos = {s: {"qty": 0, "cost": 0.0, "anchor": 0.0} for s in series}
    ev = {"buys": 0, "sells": 0, "floor_pause": 0, "stop_pause": 0,
          "cap_skip": 0, "total_skip": 0}
    per = {s: {"buys": 0, "sells": 0, "floor_pause": 0, "stop_pause": 0} for s in series}
    init_skip = []  # 底仓建仓失败记录（买不起一手）
    skip_types = {"index"}  # 指数不可直接交易（实盘同语义：仅择时参考）

    def px(sym: str, d: str) -> float:
        df = series[sym]
        row = df[df["date"] == d]
        return float(row["close"].iloc[0])

    def buy(sym: str, d: str, amount: float) -> bool:
        nonlocal cash
        p = px(sym, d)
        qty = int(amount / p / LOT) * LOT
        if qty <= 0:
            return False
        cost = qty * p * (1 + COST)
        if cash < cost:
            return False
        cash -= cost
        st = pos[sym]
        tot = st["qty"] + qty
        st["cost"] = (st["cost"] * st["qty"] + cost) / tot
        st["qty"] = tot
        st["anchor"] = p
        ev["buys"] += 1
        per[sym]["buys"] += 1
        return True

    def sell(sym: str, d: str, amount: float) -> bool:
        nonlocal cash
        p = px(sym, d)
        st = pos[sym]
        if st["qty"] <= 0:
            return False
        qty = min(int(amount / p / LOT) * LOT, st["qty"])
        if qty <= 0:
            qty = st["qty"]  # 不足一手：清仓
        cash += qty * p * (1 - COST)
        st["qty"] -= qty
        if st["qty"] == 0:
            st["cost"] = 0.0
        st["anchor"] = p
        ev["sells"] += 1
        per[sym]["sells"] += 1
        return True

    # ── 起始日建仓：每标的底仓 = max(base_ratio 等权金额, 标的每档金额)，保证至少一手 ──
    d0 = dates[0]
    n = max(len(series), 1)
    for sym in series:
        if series[sym].attrs.get("mtype") in skip_types:
            continue
        amt = max(capital * base_ratio / n, level_amt.get(sym, 0.0))
        if not buy(sym, d0, amt):
            init_skip.append(sym)

    # ── 基准（买入持有）：max_total 等权建仓（同样跳过指数）──
    bh_cash, bh_pos = capital, {}
    tradable = [s for s in series if series[s].attrs.get("mtype") not in skip_types]
    n2 = max(len(tradable), 1)
    for sym in tradable:
        p = px(sym, d0)
        qty = int(capital * max_total / n2 / p / LOT) * LOT
        if qty > 0:
            bh_cash -= qty * p * (1 + COST)
            bh_pos[sym] = qty

    def equity_at(d: str) -> float:
        return cash + sum(st["qty"] * px(s, d) for s, st in pos.items())

    def bh_equity_at(d: str) -> float:
        return bh_cash + sum(qty * px(s, d) for s, qty in bh_pos.items())

    # ── 逐日重放 ──
    eq_dates, eq, bh_eq, dd_series = [], [], [], []
    daily_events = []   # 逐日事件流水（周期统计用：当日增量 = 循环前后累计值差分）
    peak = -1e18
    for d in dates:
        snap = dict(ev)
        for t in targets:
            sym = str(t["symbol"])
            if sym not in series:
                continue
            if series[sym].attrs.get("mtype") in skip_types:
                continue  # 指数标的：不可直接交易，跳过（实盘仅作择时参考）
            st = pos[sym]
            p = px(sym, d)
            anchor = st["anchor"] or p
            if st["qty"] > 0 and p >= anchor * (1 + step):
                sell(sym, d, level_amt[sym])
            elif p <= anchor * (1 - step):
                # 风控闸门（与实盘 risk_gate 同源语义）
                window = series[sym][series[sym]["date"] <= d].tail(lookback)
                floor = float(window["low"].min()) * (1 + floor_buffer)
                if p < floor:
                    ev["floor_pause"] += 1
                    per[sym]["floor_pause"] += 1
                    continue
                if st["cost"] and (p / st["cost"] - 1) <= -stop_loss:
                    ev["stop_pause"] += 1
                    per[sym]["stop_pause"] += 1
                    continue
                if st["qty"] * p + level_amt[sym] > capital * max_pos:
                    ev["cap_skip"] += 1
                    continue
                total_val = sum(x["qty"] * px(s2, d) for s2, x in pos.items())
                if total_val + level_amt[sym] > capital * max_total:
                    ev["total_skip"] += 1
                    continue
                if cash - level_amt[sym] * (1 + COST) < capital * reserve:
                    ev["total_skip"] += 1
                    continue
                buy(sym, d, level_amt[sym])
        v = equity_at(d)
        eq_dates.append(d)
        eq.append(round(v, 2))
        bh_eq.append(round(bh_equity_at(d), 2))
        peak = max(peak, v)
        dd_series.append(round((v / peak - 1) * 100, 2))
        daily_events.append({
            "date": d,
            "buys": ev["buys"] - snap["buys"],
            "sells": ev["sells"] - snap["sells"],
            "floor_pause": ev["floor_pause"] - snap["floor_pause"],
            "stop_pause": ev["stop_pause"] - snap["stop_pause"],
            "cap_skip": ev["cap_skip"] - snap["cap_skip"],
            "total_skip": ev["total_skip"] - snap["total_skip"],
        })

    # ── 汇总 ──
    final, bh_final = eq[-1], bh_eq[-1]
    total_ret = final / capital - 1
    annual = (final / capital) ** (TRADING_DAYS / len(dates)) - 1
    max_dd = min(dd_series)
    dd_trough = dd_series.index(max_dd)
    # 回撤持续时间：从该谷之前最近峰值到谷底
    peak_i = 0
    for i in range(dd_trough, -1, -1):
        if dd_series[i] == 0.0:
            peak_i = i
            break
    dd_days = dd_trough - peak_i

    def yearly(eq_list):
        df = pd.DataFrame({"date": pd.to_datetime(eq_dates), "eq": eq_list})
        df["year"] = df["date"].dt.year
        rows = []
        for y, grp in df.groupby("year"):
            rows.append({"year": int(y), "ret": round(grp["eq"].iloc[-1] / grp["eq"].iloc[0] - 1, 4)})
        return rows

    per_symbol = []
    for sym, st in pos.items():
        name = next((str(t.get("name", sym)) for t in targets if str(t["symbol"]) == sym), sym)
        per_symbol.append({
            "symbol": sym, "name": name,
            "buys": per[sym]["buys"], "sells": per[sym]["sells"],
            "floor_pause": per[sym]["floor_pause"], "stop_pause": per[sym]["stop_pause"],
            "end_qty": st["qty"],
            "end_value": round(st["qty"] * px(sym, dates[-1]), 2),
        })

    if init_skip:
        init_note = "底仓建仓失败（买不起一手，回测内零交易）：" + "、".join(init_skip)
    else:
        init_note = ""
    return {
        "meta": {
            "preset": str(cfg.get("preset", "default")),
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "capital": capital,
            "init_note": init_note,
            "start": dates[0], "end": dates[-1], "days": len(dates),
            "params": {
                "grid_step": step, "base_ratio": base_ratio, "levels": int(g["levels"]),
                "level_amount": float(g["level_amount"]),
                "max_position_ratio": max_pos, "stop_loss_ratio": stop_loss,
                "floor_buffer": floor_buffer, "lookback_days": lookback,
                "max_total_position": max_total, "reserve_liquidity": reserve,
            },
            "targets": [{"symbol": str(t["symbol"]), "name": str(t.get("name", "")),
                         "type": t.get("type", "etf")} for t in targets if str(t["symbol"]) in series],
            "assumptions": [
                "T+1 成交，按当日收盘价成交", "双边成本 0.1%（单边千一）",
                "100 股整手交易（不足一手按清仓/跳过处理）",
                "停牌、涨跌停不可成交、分红送转不建模",
                "基准「买入持有」= 起始日按总仓位上限等权建仓后不动；「空仓」= 现金不动",
                "历史回测 ≠ 未来收益；本报告用于压力测试与风控认知",
            ],
        },
        "summary": {
            "total_return": round(total_ret, 4),
            "annual_return": round(annual, 4),
            "bh_total_return": round(bh_final / capital - 1, 4),
            "bh_annual_return": round((bh_final / capital) ** (TRADING_DAYS / len(dates)) - 1, 4),
            "max_drawdown": round(max_dd, 2),
            "dd_days": int(dd_days),
            "end_equity": round(final, 2),
            "end_position_pct": round((final - cash) / final * 100, 1),
        },
        "equity": {"dates": eq_dates, "strategy": eq, "buy_hold": bh_eq,
                   "cashline": [round(capital, 2)] * len(eq_dates)},
        "drawdown": {"dates": eq_dates, "dd": dd_series},
        "daily_events": daily_events,
        "yearly": {
            "strategy": yearly(eq),
            "buy_hold": yearly(bh_eq),
        },
        "events": ev,
        "per_symbol": per_symbol,
    }


# ── 独立 HTML 报告（谋定视觉语言 · 夜空金）────────────────────
_CSS = """
/* ── @38 语义四色（与主看板 @37 同源：暗主题亮色相 / 亮主题深色相）── */
:root, [data-theme="night-gold"], [data-theme="tech-blue"], [data-theme="warm-gold"], [data-theme="bull-red"], [data-theme="terminal"] {
  --px-acc-info: #38bdf8;   /* 信息流：分年收益 / 周期统计 */
  --px-acc-core: #fbbf24;   /* 决策核心：最大回撤 / 风险事件账本 */
  --px-acc-asset: #34d399;  /* 资产表现：净值曲线 */
  --px-acc-tool: #a78bfa;   /* 特色工具：参数与假设 */
}
[data-theme="mint"], [data-theme="paper"] {
  --px-acc-info: #0284c7;
  --px-acc-core: #d97706;
  --px-acc-asset: #059669;
  --px-acc-tool: #7c3aed;
}

/* ── 七套主题变量（与主看板同源） ── */
:root, [data-theme="night-gold"] {
  --px-bg: #0a1929; --px-card: #0b1e37; --px-border: #0f3350;
  --px-accent: #f0b90b; --px-accent-2: #fbbf24;
  --px-text: #f8fafc; --px-sub: #94a3b8; --px-muted: #64748b;
  --px-metric-bg: rgba(240,185,11,.05); --px-metric-border: rgba(240,185,11,.16);
  --px-stripes: rgba(255,255,255,.014); --px-shadow: 0 4px 18px rgba(0,0,0,.35);
  --px-grid-line: rgba(240,185,11,.025);
  --px-table-head-bg: rgba(240,185,11,.09); --px-table-head-text: #fbbf24; --px-table-text: #cbd5e1;
  --px-hover: rgba(240,185,11,.05);
  --px-up: #f87171; --px-down: #4ade80;
}
[data-theme="tech-blue"] {
  --px-bg: #06121f; --px-card: #08243a; --px-border: #0b3a5e;
  --px-accent: #00e5ff; --px-accent-2: #67e8f9;
  --px-text: #e6fbff; --px-sub: #7ea8bd; --px-muted: #56788c;
  --px-metric-bg: rgba(0,229,255,.06); --px-metric-border: rgba(0,229,255,.2);
  --px-stripes: rgba(255,255,255,.014); --px-shadow: 0 4px 18px rgba(0,0,0,.4);
  --px-grid-line: rgba(0,240,255,.03);
  --px-table-head-bg: rgba(0,229,255,.08); --px-table-head-text: #67e8f9; --px-table-text: #b7dbe8;
  --px-hover: rgba(0,229,255,.06);
  --px-up: #f87171; --px-down: #4ade80;
}
[data-theme="warm-gold"] {
  --px-bg: #191309; --px-card: #261d10; --px-border: #453218;
  --px-accent: #e8a33d; --px-accent-2: #f5c06a;
  --px-text: #fdf6e9; --px-sub: #b09c7e; --px-muted: #827152;
  --px-metric-bg: rgba(232,163,61,.06); --px-metric-border: rgba(232,163,61,.2);
  --px-stripes: rgba(255,255,255,.014); --px-shadow: 0 4px 18px rgba(0,0,0,.4);
  --px-grid-line: rgba(232,163,61,.03);
  --px-table-head-bg: rgba(232,163,61,.09); --px-table-head-text: #f5c06a; --px-table-text: #d9c9a8;
  --px-hover: rgba(232,163,61,.06);
  --px-up: #f87171; --px-down: #4ade80;
}
[data-theme="mint"] {
  --px-bg: #eef4f1; --px-card: #ffffff; --px-border: #c9dcd1;
  --px-accent: #0ea371; --px-accent-2: #0d9c6b;
  --px-text: #1a2e26; --px-sub: #5b6f66; --px-muted: #84958c;
  --px-metric-bg: rgba(14,163,113,.07); --px-metric-border: rgba(14,163,113,.25);
  --px-stripes: rgba(14,163,113,.03); --px-shadow: 0 3px 12px rgba(26,46,38,.08);
  --px-grid-line: rgba(14,163,113,.05);
  --px-table-head-bg: rgba(14,163,113,.08); --px-table-head-text: #0e9f6e; --px-table-text: #33473d;
  --px-hover: rgba(14,163,113,.06);
  --px-up: #f87171; --px-down: #4ade80;
}
[data-theme="paper"] {
  --px-bg: #f6f7f9; --px-card: #ffffff; --px-border: #dfe3ea;
  --px-accent: #2563eb; --px-accent-2: #1d4ed8;
  --px-text: #17233a; --px-sub: #5b6b84; --px-muted: #8593a8;
  --px-metric-bg: rgba(37,99,235,.06); --px-metric-border: rgba(37,99,235,.22);
  --px-stripes: rgba(37,99,235,.025); --px-shadow: 0 3px 12px rgba(23,35,58,.08);
  --px-grid-line: rgba(37,99,235,.05);
  --px-table-head-bg: rgba(37,99,235,.07); --px-table-head-text: #2563eb; --px-table-text: #33405a;
  --px-hover: rgba(37,99,235,.05);
  --px-up: #f87171; --px-down: #4ade80;
}
[data-theme="bull-red"] {
  --px-bg: #150a0d; --px-card: #221014; --px-border: #4a1f26;
  --px-accent: #e53935; --px-accent-2: #ff6b5e;
  --px-text: #fdf2f2; --px-sub: #b98b90; --px-muted: #8a5f65;
  --px-metric-bg: rgba(229,57,53,.07); --px-metric-border: rgba(229,57,53,.22);
  --px-stripes: rgba(255,255,255,.014); --px-shadow: 0 4px 18px rgba(0,0,0,.42);
  --px-grid-line: rgba(229,57,53,.04);
  --px-table-head-bg: rgba(229,57,53,.10); --px-table-head-text: #ff6b5e; --px-table-text: #d9b8bc;
  --px-hover: rgba(229,57,53,.06);
  --px-up: #ff5b52; --px-down: #4ade80;
}
[data-theme="terminal"] {
  --px-bg: #060906; --px-card: #0c100c; --px-border: #1f2b1f;
  --px-accent: #ffb000; --px-accent-2: #ffcf4d;
  --px-text: #e9f2e9; --px-sub: #8fa38f; --px-muted: #5d705d;
  --px-metric-bg: rgba(0,230,118,.05); --px-metric-border: rgba(0,230,118,.16);
  --px-stripes: rgba(255,255,255,.012); --px-shadow: 0 4px 18px rgba(0,0,0,.5);
  --px-grid-line: rgba(0,230,118,.03);
  --px-table-head-bg: rgba(0,230,118,.08); --px-table-head-text: #34d399; --px-table-text: #b6c9b6;
  --px-hover: rgba(0,230,118,.05);
  --px-up: #ff5252; --px-down: #00e676;
}

* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  background-color: var(--px-bg); color: var(--px-text); min-height: 100vh; overflow-x: hidden;
  font-family: -apple-system, "PingFang SC", "Source Han Sans SC", sans-serif;
  /* @59 同主看板五层科技氛围（纯背景多层合成，无额外 DOM）：星点×8 + 顶部光晕 + 网格×2 + 细条纹 */
  background-image:
    radial-gradient(1px 1px at 18% 22%, color-mix(in srgb, var(--px-accent) 42%, transparent), transparent),
    radial-gradient(1px 1px at 64% 12%, color-mix(in srgb, var(--px-accent) 50%, transparent), transparent),
    radial-gradient(1.5px 1.5px at 82% 38%, rgba(255,255,255,.24), transparent),
    radial-gradient(1px 1px at 36% 62%, rgba(168,85,247,.38), transparent),
    radial-gradient(1px 1px at 52% 82%, color-mix(in srgb, var(--px-accent) 45%, transparent), transparent),
    radial-gradient(1px 1px at 12% 88%, rgba(255,255,255,.22), transparent),
    radial-gradient(1px 1px at 74% 70%, rgba(0,255,136,.3), transparent),
    radial-gradient(1px 1px at 42% 34%, color-mix(in srgb, var(--px-accent) 35%, transparent), transparent),
    radial-gradient(640px 300px at 50% -120px, color-mix(in srgb, var(--px-accent) 10%, transparent), transparent),
    linear-gradient(var(--px-grid-line) 1px, transparent 1px),
    linear-gradient(90deg, var(--px-grid-line) 1px, transparent 1px),
    repeating-linear-gradient(0deg, var(--px-stripes) 0 1px, transparent 1px 8px);
  background-size:
    220px 220px, 220px 220px, 220px 220px, 220px 220px,
    220px 220px, 220px 220px, 220px 220px, 220px 220px,
    100% 100%,
    60px 60px, 60px 60px,
    100% 8px;
  transition: background .2s, color .2s;
}
/* @59 移动光带（同主看板 bg-band）：自上而下缓扫，reduced-motion 关闭 */
body::before {
  content: ""; position: fixed; left: 0; right: 0; height: 150px; z-index: 0; pointer-events: none;
  background: linear-gradient(180deg, transparent, color-mix(in srgb, var(--px-accent) 6%, transparent) 50%, transparent);
  animation: bt-band 11s linear infinite;
}
@keyframes bt-band { from { top: -22%; } to { top: 112%; } }
@media (prefers-reduced-motion: reduce) { body::before { animation: none; } }
.wrap { position: relative; z-index: 1; max-width: 1080px; margin: 0 auto; padding: 0 20px 90px; }
.hero { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; padding: 26px 0 14px; }
.hero .logo { width: 48px; height: 48px; flex: 0 0 auto; }
.hero h1 { font-size: 1.7rem; letter-spacing: .5px; }
.hero .sub { color: var(--px-sub); font-size: .88rem; margin-top: 4px; }

/* KPI 总览条 */
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin: 4px 0 14px; }
.kpi { background: var(--px-metric-bg); border: 1px solid var(--px-metric-border); border-radius: 10px; padding: 12px 14px; }
.kpi .lab { color: var(--px-sub); font-size: .74rem; margin-bottom: 5px; white-space: nowrap; }
.kpi .num { font-size: 1.45rem; font-weight: 700; color: var(--px-text); }
.kpi .num.up { color: var(--px-up); }
.kpi .num.down { color: var(--px-down); }
.kpi .num.acc { color: var(--px-accent-2); }

.disclaimer {
  border: 1px solid var(--px-metric-border); border-left: 3px solid var(--px-accent);
  background: var(--px-metric-bg); color: var(--px-sub); border-radius: 8px;
  padding: 10px 14px; font-size: .82rem; margin: 10px 0 18px;
}
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.grid .wide { grid-column: 1 / -1; }
/* @60 网格列可收缩：echarts canvas 不再撑宽列，视口收缩后卡片正常回缩 */
.grid > .card { min-width: 0; }
@media (max-width: 860px) { .grid { grid-template-columns: 1fr; } }
.card {
  background: var(--px-card); border: 1px solid var(--px-border);
  border-left: 3px solid var(--acc, var(--px-accent));
  border-radius: 8px; box-shadow: var(--px-shadow); padding: 16px 18px;
  background-image: repeating-linear-gradient(0deg, var(--px-stripes) 0 1px, transparent 1px 8px);
  transition: border-color .2s, transform .2s, box-shadow .25s;
}
.card:hover {
  border-color: var(--acc, var(--px-accent));
  transform: translateY(-2px);
  box-shadow: 0 10px 26px color-mix(in srgb, var(--acc, var(--px-accent)) 17%, transparent);
}
.card h2 { font-size: .98rem; color: var(--acc, var(--px-accent-2)); margin-bottom: 10px; letter-spacing: .4px; display: flex; align-items: center; gap: 8px; cursor: pointer; flex-wrap: wrap; transition: color .2s; }
.card .hint { color: var(--px-sub); font-size: .76rem; margin-bottom: 8px; }
/* @59 卡片折叠与全屏（同主看板 @41/@44）：h2 可点折叠，h-spacer 把箭头/按钮顶到标题最右；
   全屏按钮默认零宽隐藏，hover/全屏态从右滑出把箭头向左顶——箭头永远贴右缘 */
.fold-arw { margin-left: 4px; margin-right: -4px; flex: 0 0 auto; width: 1em; height: 1em; display: inline-flex; align-items: center; justify-content: center; opacity: .55; transition: transform .3s cubic-bezier(.4,0,.2,1); }
.fold-arw::before { content: ""; width: .5em; height: .5em; margin-top: -.2em; border-right: 1.6px solid currentColor; border-bottom: 1.6px solid currentColor; transform: rotate(45deg); }
.card.folded .fold-arw { transform: rotate(-90deg); }
.card.folded .card-body { display: none; }
.h-spacer { flex: 1 1 4px; min-width: 4px; }
.fs-btn {
  flex: 0 0 auto; width: 0; height: 26px; margin-left: 0;
  display: inline-flex; align-items: center; justify-content: center;
  border-style: solid; border-color: var(--px-border); border-width: 0; border-radius: 7px;
  background: var(--px-metric-bg); color: var(--px-sub);
  font-size: .9rem; cursor: pointer; opacity: 0; overflow: hidden;
  transition: width .22s cubic-bezier(.22,1,.36,1), margin-left .22s cubic-bezier(.22,1,.36,1),
    opacity .18s, color .15s, border-color .15s;
}
.card:hover .fs-btn, .card.fs .fs-btn { width: 26px; margin-left: 0; opacity: 1; border-width: 1px; }
.fs-btn:hover { color: var(--px-accent-2); border-color: var(--px-accent); }
.card.fs {
  position: fixed; inset: 0; z-index: 180;
  border-radius: 0; border: none; overflow-y: auto;
  padding: 22px 28px 40px; background-color: var(--px-card);
  box-shadow: none; transform: none;
}
.card.fs .card-body { display: block; }
.card.fs .fs-btn { opacity: 1; width: 26px; margin-left: 0; border-width: 1px; }
.card.fs .chart { height: 420px; }
.card.fs .chart.tall { height: 480px; }
@media (prefers-reduced-motion: reduce) { .fold-arw, .fs-btn { transition: none; } }
/* @38 语义四色分组（风险=核心金 / 表现=资产绿 / 信息=流青蓝 / 说明=工具紫） */
.grid > .card:nth-child(1), .grid > .card:nth-child(4) { --acc: var(--px-acc-core); }
.grid > .card:nth-child(2) { --acc: var(--px-acc-asset); }
.grid > .card:nth-child(3), .grid > .card:nth-child(6) { --acc: var(--px-acc-info); }
.grid > .card:nth-child(5) { --acc: var(--px-acc-tool); }
/* @38 入场 stagger（与主看板同款，动画结束交还 hover） */
.card.ci-run { opacity: 0; transform: translateY(14px); animation: card-in .55s cubic-bezier(.22, 1, .36, 1) both; }
@keyframes card-in { to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) {
  .card.ci-run { animation: none; opacity: 1; transform: none; }
  .card:hover { transform: none; }
}
/* @60 徽章行 + 锚点导航 + 斑马纹 + 历史下拉（同主看板视觉语言；入场动画见 @38） */
.hero-badges { position: relative; display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin: 2px 0 4px; }
.hero-badges .bd.clickable { cursor: pointer; }
.hero-badges .bd.clickable:hover { border-color: var(--px-accent); color: var(--px-text); }
.anchor-nav { display: flex; gap: 6px; flex-wrap: wrap; margin: 6px 0 12px; }
.anchor-btn { border: 1px solid var(--px-border); background: var(--px-metric-bg); color: var(--px-sub); padding: 4px 12px; border-radius: 999px; font-size: .76rem; cursor: pointer; white-space: nowrap; }
.anchor-btn:hover { border-color: var(--px-accent); color: var(--px-text); }
.anchor-btn.on { color: var(--px-accent-2); border-color: var(--px-accent); background: color-mix(in srgb, var(--px-accent) 12%, transparent); font-weight: 700; }
.tb tr:nth-child(even) td { background: var(--px-hover); }
.bt-pop {
  position: fixed; z-index: 300; min-width: 220px; max-width: 300px;
  max-height: 320px; overflow-y: auto; scrollbar-width: thin; padding: 6px;
  background: var(--px-card); border: 1px solid var(--px-border); border-radius: 10px;
  box-shadow: var(--px-shadow);
}
.bt-pop a { display: block; padding: 7px 10px; border-radius: 7px; color: var(--px-sub); font-size: .78rem; text-decoration: none; }
.bt-pop a:hover { background: var(--px-hover); color: var(--px-text); }
.bt-pop a b { display: block; color: var(--px-accent-2); font-weight: 700; font-size: .8rem; }
.bt-pop-empty { display: block; padding: 8px 10px; color: var(--px-muted); font-size: .78rem; }
.chart { width: 100%; height: 300px; }
.chart.tall { height: 360px; }
.metric { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; margin-bottom: 8px; }
.metric .num { font-size: 2rem; font-weight: 700; color: var(--px-accent-2); }
.metric .num.down { color: var(--px-up); }
.metric .num.up { color: var(--px-down); }
.metric .lab { color: var(--px-sub); font-size: .82rem; }
.tb-wrap { overflow-x: auto; }
table.tb { width: 100%; border-collapse: collapse; font-size: .82rem; }
.tb th { background: var(--px-table-head-bg); color: var(--px-table-head-text); text-align: left; padding: 7px 9px; border-bottom: 1px solid var(--px-border); white-space: nowrap; }
.tb td { padding: 7px 9px; border-bottom: 1px solid var(--px-border); color: var(--px-table-text); }
.tb td.pos { color: var(--px-up); } .tb td.neg { color: var(--px-down); }
.bd {
  display: inline-flex; align-items: center; gap: 6px; padding: 3px 11px;
  border-radius: 999px; font-size: .78rem; border: 1px solid var(--px-border); color: var(--px-sub); white-space: nowrap;
}
.bd::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: var(--px-accent); box-shadow: 0 0 6px var(--px-accent); }
.foot { color: var(--px-muted); font-size: .76rem; margin-top: 26px; text-align: center; }

/* 周期统计：Tab + 卡片流 + 导出 */
.tabs { display: flex; gap: 8px; margin: 4px 0 12px; align-items: center; flex-wrap: wrap; }
.tab { padding: 7px 18px; border-radius: 999px; border: 1px solid var(--px-border); background: var(--px-card); color: var(--px-sub); cursor: pointer; font-size: .86rem; }
.tab:hover { border-color: var(--px-accent); }
.tab.on { background: var(--px-accent); border-color: var(--px-accent); color: var(--px-bg); font-weight: 700; }
.export-btn { margin-left: auto; padding: 7px 16px; border-radius: 999px; border: 1px solid var(--px-border); background: transparent; color: var(--px-accent-2); cursor: pointer; font-size: .84rem; }
.export-btn:hover { border-color: var(--px-accent); }
.stat-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 10px; }
.sc { background: var(--px-card); border: 1px solid var(--px-border); border-radius: 10px; padding: 12px 14px; transition: border-color .15s; }
.sc:hover { border-color: var(--px-accent); }
.sc .p-name { color: var(--px-sub); font-size: .8rem; margin-bottom: 4px; }
.sc .p-ret { font-size: 1.5rem; font-weight: 700; }
.sc .p-ret.up { color: var(--px-up); }
.sc .p-ret.down { color: var(--px-down); }
.sc .p-range { color: var(--px-muted); font-size: .7rem; margin-bottom: 8px; }
.sc .p-meta { display: flex; flex-wrap: wrap; gap: 4px 10px; font-size: .74rem; color: var(--px-sub); }
.sc .p-meta b { color: var(--px-text); font-weight: 600; }
.sc .p-ex { margin-top: 7px; padding-top: 7px; border-top: 1px dashed var(--px-border); font-size: .74rem; color: var(--px-sub); }

/* 换肤坞（右下角） */
.dock { position: fixed; right: 22px; bottom: 22px; z-index: 90; display: flex; flex-direction: column; align-items: stretch; gap: 8px; }
.dock-btn { height: 40px; padding: 0 14px 0 12px; border-radius: 999px; cursor: pointer; border: 1px solid var(--px-border); background: var(--px-card); color: var(--px-accent-2); font-size: 1.05rem; box-shadow: var(--px-shadow); display: inline-flex; align-items: center; gap: 8px; transition: color .15s, border-color .15s, transform .15s; }
.dock-btn svg { width: 1.15rem; height: 1.15rem; display: block; flex: 0 0 auto; }
.dock-btn span { font-size: .8rem; color: var(--px-sub); letter-spacing: .5px; white-space: nowrap; }
.dock-btn:hover { transform: translateY(-2px); border-color: var(--px-accent); }
.skin-panel { align-self: flex-start; display: none; flex-direction: column; gap: 8px; background: var(--px-card); border: 1px solid var(--px-border); border-radius: 12px; padding: 10px; box-shadow: var(--px-shadow); }
.skin-panel.open { display: flex; }
.skin-dot { width: 24px; height: 24px; border-radius: 50%; cursor: pointer; border: 2px solid transparent; }
.skin-dot:hover, .skin-dot.on { border-color: var(--px-text); }

@media (max-width: 640px) {
  .wrap { padding: 0 12px 90px; }
  .hero { padding: 18px 0 12px; }
  .hero .logo { width: 38px; height: 38px; }
  .hero h1 { font-size: 1.5rem; }
  .kpis { grid-template-columns: repeat(3, 1fr); }
  .kpi .num { font-size: 1.2rem; }
  .card { padding: 14px 14px; }
  .chart { height: 240px; }
  .chart.tall { height: 280px; }
  .stat-cards { grid-template-columns: repeat(2, 1fr); }
  .dock { right: 12px; bottom: 12px; }
  .dock-btn { width: 40px; padding: 0; justify-content: center; }
  .dock-btn span { display: none; }
}
"""

_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>谋定 · 网格回测报告</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0' stop-color='%23f9dd7d'/%3E%3Cstop offset='1' stop-color='%23c98a12'/%3E%3C/linearGradient%3E%3C/defs%3E%3Ccircle cx='24' cy='24' r='21.5' fill='%232b251f' stroke='%23f0b90b' stroke-width='2.5'/%3E%3Ctext x='24' y='24.5' text-anchor='middle' dominant-baseline='central' font-size='18' font-weight='800' fill='url(%23g)'%3E谋%3C/text%3E%3C/svg%3E">
<style>__CSS__</style>
<script src="assets/echarts.min.js"></script>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <svg class="logo" viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">
      <defs><linearGradient id="bt-g" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#f9dd7d"/><stop offset="1" stop-color="#c98a12"/>
      </linearGradient></defs>
      <circle cx="24" cy="24" r="22" fill="none" stroke="var(--px-accent)" stroke-opacity=".9" stroke-width="1.6"/>
      <circle cx="24" cy="24" r="16.5" fill="none" stroke="var(--px-accent)" stroke-opacity=".28" stroke-width="1"/>
      <circle cx="24" cy="4.2" r="1.7" fill="var(--px-accent)"/>
      <circle cx="24" cy="43.8" r="1.1" fill="var(--px-accent)" opacity=".5"/>
      <circle cx="4.2" cy="24" r="1.1" fill="var(--px-accent)" opacity=".5"/>
      <circle cx="43.8" cy="24" r="1.1" fill="var(--px-accent)" opacity=".5"/>
      <path d="M10 33 Q14 30 18 33 T26 33 T34 33" fill="none" stroke="var(--px-accent)" stroke-opacity=".5" stroke-width="1.4" stroke-linecap="round"/>
      <path d="M12.5 37.5 Q16.5 34.5 20.5 37.5 T28.5 37.5 T35.5 37.5" fill="none" stroke="var(--px-accent)" stroke-opacity=".26" stroke-width="1.2" stroke-linecap="round"/>
      <text x="24" y="21.5" text-anchor="middle" dominant-baseline="central" font-size="16.5" font-weight="800" fill="url(#bt-g)">谋</text>
    </svg>
    <div>
      <h1>谋定 · 网格回测报告</h1>
      <div class="sub">方案 <b id="preset"></b> · <span id="range"></span> · <span id="days"></span> 个交易日 · 规则重放（风控导向压力测试）</div>
    </div>
  </div>
  <div class="hero-badges">
    <span class="bd" id="bt-gen" title="报告生成时间">生成 —</span>
    <span class="bd clickable" id="bt-fold-all" style="cursor:pointer" title="展开 / 收起全部卡片">展开全部 ▸</span>
    <span class="bd clickable" id="bt-history" style="display:none;cursor:pointer" title="查看历史回测报告">📜 历史 ▾</span>
    <div class="bt-pop" id="btHistoryPop" hidden></div>
  </div>
  <nav class="anchor-nav" id="bt-anchor"></nav>
  <div class="kpis" id="kpis"></div>
  <div class="disclaimer">⚠ 历史回测 ≠ 未来收益。本报告回答三个问题：最坏亏多少、什么行情失效、风控起了什么作用——用于压力测试与风控认知，不构成投资建议，不是参数寻优。</div>

  <div class="grid">
    <div class="card" id="sec-dd">
      <h2>① 最坏亏多少 · 最大回撤</h2>
      <div class="metric"><span class="num down" id="mdd"></span><span class="lab">峰值到谷底最大跌幅</span></div>
      <div class="metric"><span class="num" id="mdd-days" style="font-size:1.2rem"></span><span class="lab">回撤持续天数（峰→谷）</span></div>
      <div id="ch-dd" class="chart tall"></div>
    </div>
    <div class="card" id="sec-eq">
      <h2>② 净值曲线 · 策略 vs 基准</h2>
      <div class="hint">基准一「买入持有」= 起始日按总仓位上限等权建仓后不动；基准二「空仓」= 现金不动</div>
      <div id="ch-eq" class="chart tall"></div>
    </div>
    <div class="card wide" id="sec-year">
      <h2>③ 分年收益 · 什么行情失效</h2>
      <div id="ch-year" class="chart"></div>
      <div class="tb-wrap"><table class="tb" id="tbl-year"></table></div>
    </div>
    <div class="card" id="sec-ev">
      <h2>④ 风险事件账本 · 风控起了什么作用</h2>
      <div class="tb-wrap"><table class="tb" id="tbl-events"></table></div>
      <div class="hint" style="margin-top:8px">floor 跌破暂停 = 价格跌破近回看期低点缓冲；止损暂停 = 持仓浮亏达线停止加仓；拦截 = 仓位闸门按下</div>
    </div>
    <div class="card" id="sec-params">
      <h2>⑤ 参数与简化假设</h2>
      <div class="tb-wrap"><table class="tb" id="tbl-params"></table></div>
      <div class="hint" style="margin-top:8px" id="assumptions"></div>
    </div>
    <div class="card wide" id="sec-stats">
      <h2>⑥ 周期统计 · 周 / 月 / 季 / 年</h2>
      <div class="hint">按回测逐日数据聚合：期间收益 = 周期末净值环比；超额 = 策略 − 买入持有；风控事件 = 暂停 + 拦截次数。涨红跌绿（A 股惯例）。</div>
      <div class="tabs" id="stat-tabs"></div>
      <div class="stat-cards" id="stat-cards"></div>
    </div>
  </div>
  <div class="foot">谋定 · 个人投资罗盘 · 规则出指令，人工执行，AI 附注 —— 回测引擎 <span id="engine"></span></div>
</div>
<div class="dock">
  <div class="skin-panel" id="skinPanel"></div>
  <button class="dock-btn" id="skinBtn" title="换肤"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3.5a8.5 8.5 0 1 0 0 17c1.4 0 2.2-.8 2.2-1.8 0-1.4-1-2-1-3.3 0-1.2 1-1.9 2.3-1.9h1.3a2.6 2.6 0 0 0 2.6-2.6c0-4.1-3.3-7.4-7.4-7.4z"/><circle cx="7.8" cy="11" r="1" fill="currentColor" stroke="none"/><circle cx="10.6" cy="7.4" r="1" fill="currentColor" stroke="none"/><circle cx="14.8" cy="7.2" r="1" fill="currentColor" stroke="none"/></svg><span>换肤</span></button>
</div>
<script>
const DATA = __DATA__;
</script>
<script>__PLOT__</script>
</body>
</html>
"""

_PLOT = """
/* @59 卡片折叠与全屏（同主看板 @41/@44）：h2 外的节点收进 .card-body，h2 点击展开/收起；
   h2 尾部加弹性占位把箭头/全屏按钮顶到标题最右；展开/全屏态对卡内 echarts 实例 resize；
   全屏按钮 ⛶ 点击切换，Esc 退出 */
(function () {
  function btResize(body) {
    Array.prototype.forEach.call(body.querySelectorAll("[_echarts_instance_]"), function (el) {
      try { var ch = echarts.getInstanceByDom(el); if (ch) ch.resize(); } catch (e) {}
    });
  }
  document.querySelectorAll(".grid > .card").forEach(function (c) {
    var h2 = c.querySelector("h2");
    if (!h2) return;
    var spacer = document.createElement("span");
    spacer.className = "h-spacer";
    h2.appendChild(spacer);
    var arw = document.createElement("span");
    arw.className = "fold-arw";
    arw.title = "收起 / 展开";
    h2.appendChild(arw);
    var fsb = document.createElement("span");
    fsb.className = "fs-btn";
    fsb.title = "全屏查看";
    fsb.textContent = "⛶";
    h2.appendChild(fsb);
    var body = document.createElement("div");
    body.className = "card-body";
    var node = c.firstChild;
    while (node) {
      var next = node.nextSibling;
      if (node !== h2) body.appendChild(node);
      node = next;
    }
    c.appendChild(body);
    h2.addEventListener("click", function (e) {
      /* 全屏按钮自己处理，不触发折叠 */
      if (e.target && e.target.closest && e.target.closest(".fs-btn")) return;
      var folded = c.classList.toggle("folded");
      if (!folded) btResize(body);
    });
    fsb.addEventListener("click", function (e) {
      e.stopPropagation();
      var on = !c.classList.contains("fs");
      c.classList.toggle("fs", on);
      fsb.textContent = on ? "⤡" : "⛶";
      fsb.title = on ? "退出全屏（Esc）" : "全屏查看";
      /* 全屏容器尺寸变化，等布局稳定后重建图表 */
      if (on) setTimeout(function () { btResize(body); }, 90);
      else btResize(body);
    });
  });
  /* @60 展开 / 收起全部（同主看板「展开全部」徽章） */
  var foldAll = document.getElementById("bt-fold-all");
  if (foldAll) {
    foldAll.addEventListener("click", function () {
      var cards = document.querySelectorAll(".grid > .card");
      var anyOpen = Array.prototype.some.call(cards, function (c) { return !c.classList.contains("folded"); });
      cards.forEach(function (c) {
        var was = c.classList.contains("folded");
        c.classList.toggle("folded", anyOpen);
        if (!anyOpen && !was) setTimeout(function () { btResize(c.querySelector(".card-body")); }, 60);
      });
      foldAll.textContent = anyOpen ? "收起全部 ▾" : "展开全部 ▸";
      foldAll.title = anyOpen ? "收起全部卡片" : "展开全部卡片";
    });
  }
  /* Esc 退出卡片全屏 */
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    var f = document.querySelector(".grid > .card.fs");
    if (f) {
      f.classList.remove("fs");
      var b = f.querySelector(".fs-btn");
      if (b) { b.textContent = "⛶"; b.title = "全屏查看"; }
      var body = f.querySelector(".card-body");
      if (body) setTimeout(function () { btResize(body); }, 60);
    }
  });
})();

/* @60 锚点导航 + 生成时间徽章 + 历史报告下拉（同主看板视觉语言） */
function escHtml(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
  });
}
(function () {
  var nav = document.getElementById("bt-anchor");
  if (!nav) return;
  var items = [
    ["sec-dd", "① 最大回撤"], ["sec-eq", "② 净值曲线"], ["sec-year", "③ 分年收益"],
    ["sec-ev", "④ 风险账本"], ["sec-params", "⑤ 参数假设"], ["sec-stats", "⑥ 周期统计"]
  ];
  nav.innerHTML = items.map(function (x) {
    return '<button type="button" class="anchor-btn" data-sec="' + x[0] + '">' + x[1] + '</button>';
  }).join("");
  nav.addEventListener("click", function (e) {
    var b = e.target && e.target.closest ? e.target.closest(".anchor-btn") : null;
    if (!b) return;
    var sec = document.getElementById(b.getAttribute("data-sec"));
    if (!sec) return;
    nav.querySelectorAll(".anchor-btn").forEach(function (x) { x.classList.toggle("on", x === b); });
    sec.scrollIntoView({ behavior: "smooth", block: "start" });
  });
})();
(function () {
  var gt = document.getElementById("bt-gen");
  var ga = (DATA.meta && DATA.meta.generated_at) || "";
  gt.textContent = ga ? "生成 " + ga.replace("T", " ").slice(5, 16) : "生成 —";
})();
/* 历史报告下拉：fetch 报告同级的 backtest-history.json，失败（如 file:// 双击）自动隐藏 */
(function () {
  var btn = document.getElementById("bt-history");
  var pop = document.getElementById("btHistoryPop");
  if (!btn || !pop) return;
  var lst = [];
  function openBtHist() {
    pop.innerHTML = lst.length ? lst.map(function (x) {
      return '<a href="backtest-history/' + encodeURIComponent(x.file) + '">' +
        '<b>' + escHtml(x.at) + '</b>' + escHtml((x.range || "") + (x.ret ? " · " + x.ret : "")) + '</a>';
    }).join("") : '<span class="bt-pop-empty">（暂无历史报告，跑过一次回测后自动留档）</span>';
    pop.hidden = false;
    var r = btn.getBoundingClientRect();
    pop.style.left = Math.max(8, Math.min(r.right, window.innerWidth - 8) - pop.offsetWidth) + "px";
    pop.style.top = (r.bottom + 8) + "px";
  }
  fetch("backtest-history.json", { cache: "no-store" }).then(function (r) {
    if (!r.ok) throw new Error("no history");
    return r.json();
  }).then(function (j) {
    lst = (j && j.list) || [];
    if (lst.length) btn.style.display = "inline-flex";
    if (/[?&]hist=1/.test(location.search)) openBtHist();  /* ?hist=1 直达：自动展开历史（主看板 dock「历史」按钮） */
  }).catch(function () {});
  btn.addEventListener("click", function (e) {
    e.stopPropagation();
    if (pop.hidden) { openBtHist(); } else { pop.hidden = true; }
  });
  document.addEventListener("click", function () { if (!pop.hidden) pop.hidden = true; });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") pop.hidden = true; });
  window.addEventListener("scroll", function () { if (!pop.hidden) pop.hidden = true; }, true);
})();

/* ── 工具 ── */
const cssv = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const fmt = (v) => (v >= 0 ? "+" : "") + (v * 100).toFixed(1) + "%";

/* ── @38 卡片入场 stagger（与主看板同款；动画结束后交还 hover）── */
(function () {
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var cards = Array.prototype.slice.call(document.querySelectorAll(".grid > .card"));
  cards.forEach(function (c, i) {
    c.classList.add("ci-run");
    c.style.animationDelay = (i * 60) + "ms";
    c.addEventListener("animationend", function () {
      c.classList.remove("ci-run");
      c.style.animationDelay = "";
    }, { once: true });
  });
})();

/* ── @38 数字滚动 count-up（前缀 +/− 与后缀 %/天/万 保留）── */
function animNums(container) {
  if (!container) return;
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  Array.prototype.forEach.call(container.querySelectorAll("[data-cu]"), function (el) {
    var to = parseFloat(el.getAttribute("data-cu"));
    if (isNaN(to)) return;
    var dec = parseInt(el.getAttribute("data-cu-dec") || "0", 10);
    var pre = el.getAttribute("data-cu-pre") || "";
    var suf = el.getAttribute("data-cu-suffix") || "";
    var t0 = performance.now(), dur = 650;
    function step(t) {
      var k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3);
      el.textContent = pre + (to * e).toFixed(dec) + suf;
      if (k < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  });
}

/* ── 头部信息 ── */
document.getElementById("preset").textContent = DATA.meta.preset;
document.getElementById("range").textContent = DATA.meta.start + " → " + DATA.meta.end;
document.getElementById("days").textContent = DATA.meta.days;
document.getElementById("engine").textContent = "core/backtest.py（锚定网格规则重放 + 风控闸门同源）";
if (DATA.meta.init_note) {
  const el = document.createElement("div");
  el.className = "disclaimer";
  el.style.borderColor = "rgba(248,113,113,.4)";
  el.style.color = "#f5c6c6";
  el.style.background = "rgba(248,113,113,.05)";
  el.textContent = "⚠ " + DATA.meta.init_note;
  document.querySelector(".disclaimer").after(el);
}
document.getElementById("mdd").textContent = DATA.summary.max_drawdown.toFixed(1) + "%";
document.getElementById("mdd-days").textContent = DATA.summary.dd_days + " 天";

/* ── KPI 总览条 ── */
(function () {
  const s = DATA.summary;
  const kpi = [
    ["总收益", (s.total_return * 100).toFixed(1) + "%", s.total_return >= 0 ? "up" : "down"],
    ["年化收益", (s.annual_return * 100).toFixed(1) + "%", s.annual_return >= 0 ? "up" : "down"],
    ["买入持有", (s.bh_total_return * 100).toFixed(1) + "%", s.bh_total_return >= 0 ? "up" : "down"],
    ["超额（策略−持有）", ((s.total_return - s.bh_total_return) * 100).toFixed(1) + "%", s.total_return >= s.bh_total_return ? "up" : "down"],
    ["最大回撤", s.max_drawdown.toFixed(1) + "%", "down"],
    ["回撤持续", s.dd_days + " 天", ""],
    ["期末权益", (s.end_equity / 10000).toFixed(2) + " 万", "acc"],
    ["期末仓位", s.end_position_pct.toFixed(0) + "%", ""]
  ];
  document.getElementById("kpis").innerHTML = kpi.map(function (k) {
    var m = String(k[1]).match(/^([+-]?)([\d,]+(?:\.\d+)?)(.*)$/);
    var attrs = "";
    if (m) {
      var dec = m[2].indexOf(".") >= 0 ? m[2].split(".")[1].length : 0;
      attrs = ' data-cu="' + parseFloat(m[2].replace(/,/g, "")) + '" data-cu-dec="' + dec + '" data-cu-pre="' + m[1] + '" data-cu-suffix="' + m[3] + '"';
    }
    return '<div class="kpi"><div class="lab">' + k[0] + '</div><div class="num ' + k[2] + '"' + attrs + '>' + k[1] + '</div></div>';
  }).join("");
  animNums(document.getElementById("kpis"));
})();

/* ── 图表（主题感知：切肤后按 CSS 变量重绘） ── */
function renderCharts() {
  const upC = cssv("--px-up"), downC = cssv("--px-down");
  const accent = cssv("--px-accent"), subC = cssv("--px-sub"), mutedC = cssv("--px-muted");
  const bord = cssv("--px-border"), cardC = cssv("--px-card"), textC = cssv("--px-text");
  const axis = { axisLine: { lineStyle: { color: bord } }, axisLabel: { color: subC }, splitLine: { lineStyle: { color: bord } } };
  const tip = (vfmt) => ({ trigger: "axis", backgroundColor: cardC, borderColor: bord, textStyle: { color: textC }, valueFormatter: vfmt });
  ["ch-dd", "ch-eq", "ch-year"].forEach(function (id) {
    const old = echarts.getInstanceByDom(document.getElementById(id));
    if (old) { old.dispose(); }
  });

  echarts.init(document.getElementById("ch-dd")).setOption({
    backgroundColor: "transparent",
    grid: { left: 46, right: 16, top: 16, bottom: 26 },
    xAxis: Object.assign({ type: "category", data: DATA.drawdown.dates, boundaryGap: false }, axis),
    yAxis: Object.assign({ type: "value", axisLabel: { color: subC, formatter: "{value}%" } }, axis),
    tooltip: tip((v) => v + "%"),
    series: [{ type: "line", data: DATA.drawdown.dd, showSymbol: false, lineStyle: { color: upC, width: 1.5 }, areaStyle: { color: "rgba(248,113,113,.15)" } }]
  });

  echarts.init(document.getElementById("ch-eq")).setOption({
    backgroundColor: "transparent",
    grid: { left: 56, right: 16, top: 26, bottom: 26 },
    legend: { textStyle: { color: subC }, top: 0 },
    xAxis: Object.assign({ type: "category", data: DATA.equity.dates, boundaryGap: false }, axis),
    yAxis: Object.assign({ type: "value", scale: true }, axis),
    tooltip: tip(),
    series: [
      { name: "网格策略", type: "line", data: DATA.equity.strategy, showSymbol: false, lineStyle: { color: accent, width: 2 } },
      { name: "买入持有", type: "line", data: DATA.equity.buy_hold, showSymbol: false, lineStyle: { color: "#00e5ff", width: 1.5 } },
      { name: "空仓不动", type: "line", data: DATA.equity.cashline, showSymbol: false, lineStyle: { color: mutedC, width: 1, type: "dashed" } }
    ]
  });

  const ys = DATA.yearly.strategy, yb = DATA.yearly.buy_hold;
  const bmap = Object.fromEntries(yb.map(r => [r.year, r.ret]));
  echarts.init(document.getElementById("ch-year")).setOption({
    backgroundColor: "transparent",
    grid: { left: 46, right: 16, top: 30, bottom: 26 },
    legend: { textStyle: { color: subC }, top: 0 },
    xAxis: Object.assign({ type: "category", data: ys.map(r => String(r.year)) }, axis),
    yAxis: Object.assign({ type: "value", axisLabel: { color: subC, formatter: (v) => (v * 100).toFixed(0) + "%" } }, axis),
    tooltip: tip((v) => (v * 100).toFixed(1) + "%"),
    series: [
      { name: "网格策略", type: "bar", data: ys.map(r => ({ value: r.ret, itemStyle: { color: r.ret >= 0 ? upC : downC } })) },
      { name: "买入持有", type: "bar", data: ys.map(r => ({ value: bmap[r.year] ?? 0, itemStyle: { color: (bmap[r.year] ?? 0) >= 0 ? "#00b4d8" : "#0077b6" } })) }
    ]
  });
}
renderCharts();

/* ── 分年收益表 ── */
const ys0 = DATA.yearly.strategy, yb0 = DATA.yearly.buy_hold;
const bmap0 = Object.fromEntries(yb0.map(r => [r.year, r.ret]));
let th = "<tr><th>年份</th><th>网格策略</th><th>买入持有</th><th>空仓</th><th>策略-基准</th></tr>";
let tb = "";
for (const r of ys0) {
  const b = bmap0[r.year] ?? 0, diff = r.ret - b;
  tb += `<tr><td>${r.year}</td><td class="${r.ret >= 0 ? "pos" : "neg"}">${fmt(r.ret)}</td><td class="${b >= 0 ? "pos" : "neg"}">${fmt(b)}</td><td>0.0%</td><td class="${diff >= 0 ? "pos" : "neg"}">${fmt(diff)}</td></tr>`;
}
document.getElementById("tbl-year").innerHTML = th + tb;

/* ── 风险事件账本 ── */
const ev = DATA.events;
document.getElementById("tbl-events").innerHTML = `<tr><th>事件</th><th>次数</th><th>含义</th></tr>` + [
  ["跌破下限暂停", ev.floor_pause, "价格跌破近回看期低点缓冲，暂停该标的买入（网格最大死穴防御）"],
  ["浮亏止损暂停", ev.stop_pause, "持仓浮亏达止损线，停止加仓（防越跌越买）"],
  ["单标的仓位拦截", ev.cap_skip, "买入将超单标的上限，跳过"],
  ["总仓位/流动性拦截", ev.total_skip, "买入将超总仓位上限或挤占预留流动性，跳过"],
  ["买入成交", ev.buys, "网格买入 1 档"],
  ["卖出成交", ev.sells, "网格卖出 1 档"],
].map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td><td style="color:var(--px-sub)">${r[2]}</td></tr>`).join("");

/* ── 参数表 ── */
const p = DATA.meta.params;
document.getElementById("tbl-params").innerHTML = `<tr><th>参数</th><th>值</th><th>参数</th><th>值</th></tr>` + [
  ["网格间距 step", p.grid_step, "总仓位上限", (p.max_total_position * 100) + "%"],
  ["底仓占比", (p.base_ratio * 100) + "%", "预留流动性", (p.reserve_liquidity * 100) + "%"],
  ["每档金额", p.level_amount + " 元", "单标的上限", (p.max_position_ratio * 100) + "%"],
  ["止损暂停线", (p.stop_loss_ratio * 100) + "%", "下限缓冲", (p.floor_buffer * 100) + "%"],
  ["回看窗口", p.lookback_days + " 交易日", "档位数", p.levels],
].map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td><td>${r[2]}</td><td>${r[3]}</td></tr>`).join("");
document.getElementById("assumptions").textContent = "简化假设：" + DATA.meta.assumptions.join("；");

/* ── 周期统计（周/月/季/年）：Tab + 卡片流 + CSV 导出 ── */
function weekKey(ds) {
  const d = new Date(ds + "T00:00:00");
  const wd = (d.getDay() + 6) % 7;
  d.setDate(d.getDate() - wd);
  const y = d.getFullYear(), m = String(d.getMonth() + 1).padStart(2, "0"), day = String(d.getDate()).padStart(2, "0");
  return y + "-" + m + "-" + day;
}
function bucketKey(dim, ds) {
  if (dim === "week") { return weekKey(ds); }
  if (dim === "month") { return ds.slice(0, 7); }
  if (dim === "quarter") { return ds.slice(0, 4) + "-Q" + Math.ceil(parseInt(ds.slice(5, 7), 10) / 3); }
  return ds.slice(0, 4);
}
function agg(dim) {
  const dates = DATA.equity.dates, strat = DATA.equity.strategy, bh = DATA.equity.buy_hold;
  const dd = DATA.drawdown.dd, de = DATA.daily_events || [];
  const dem = Object.fromEntries(de.map((e) => [e.date, e]));
  const rows = [], seen = {};
  for (let i = 0; i < dates.length; i++) {
    const k = bucketKey(dim, dates[i]);
    let r = seen[k];
    if (!r) {
      r = seen[k] = {
        key: k, start: dates[i], end: dates[i], buys: 0, sells: 0, risk: 0, maxdd: 0, days: 0,
        strat0: i === 0 ? DATA.meta.capital : strat[i - 1],
        bh0: i === 0 ? DATA.meta.capital : bh[i - 1]
      };
      rows.push(r);
    }
    r.end = dates[i];
    r.days++;
    r.maxdd = Math.min(r.maxdd, dd[i]);
    const e = dem[dates[i]] || {};
    r.buys += e.buys || 0;
    r.sells += e.sells || 0;
    r.risk += (e.floor_pause || 0) + (e.stop_pause || 0) + (e.cap_skip || 0) + (e.total_skip || 0);
    r.ret = strat[i] / r.strat0 - 1;
    r.bhRet = bh[i] / r.bh0 - 1;
    r.endEq = strat[i];
  }
  return rows.map((r) => Object.assign({}, r, { excess: r.ret - r.bhRet }));
}
var curDim = "month";
function renderStats() {
  const rows = agg(curDim);
  const dims = [["week", "周"], ["month", "月"], ["quarter", "季"], ["year", "年"]];
  document.getElementById("stat-tabs").innerHTML = dims.map(function (d) {
    return '<button class="tab' + (d[0] === curDim ? " on" : "") + '" data-dim="' + d[0] + '">' + d[1] + '</button>';
  }).join("") + '<button class="export-btn" id="export-btn">导出 CSV</button>';
  document.getElementById("stat-cards").innerHTML = rows.map(function (r) {
    const up = r.ret >= 0;
    return '<div class="sc"><div class="p-name">' + r.key + '</div>' +
      '<div class="p-ret ' + (up ? "up" : "down") + '">' + fmt(r.ret) + '</div>' +
      '<div class="p-range">' + r.start + ' → ' + r.end + ' · ' + r.days + ' 交易日</div>' +
      '<div class="p-meta"><span>买 <b>' + r.buys + '</b></span><span>卖 <b>' + r.sells + '</b></span>' +
      '<span>风控 <b>' + r.risk + '</b></span><span>回撤 <b>' + r.maxdd.toFixed(1) + '%</b></span></div>' +
      '<div class="p-ex">超额 vs 买入持有：<b style="color:' + (r.excess >= 0 ? cssv("--px-up") : cssv("--px-down")) + '">' + fmt(r.excess) + '</b></div></div>';
  }).join("");
  document.querySelectorAll("#stat-tabs .tab").forEach(function (t) {
    t.addEventListener("click", function () { curDim = t.getAttribute("data-dim"); renderStats(); });
  });
  document.getElementById("export-btn").addEventListener("click", exportCSV);
}
function exportCSV() {
  const rows = agg(curDim);
  const head = ["周期", "起始日", "结束日", "交易日数", "期间收益%", "买入次数", "卖出次数", "风控事件", "期间最大回撤%", "期末权益", "买入持有收益%", "超额收益%"];
  const lines = [head.join(",")].concat(rows.map(function (r) {
    return [r.key, r.start, r.end, r.days, (r.ret * 100).toFixed(2), r.buys, r.sells, r.risk,
            r.maxdd.toFixed(2), r.endEq.toFixed(2), (r.bhRet * 100).toFixed(2), (r.excess * 100).toFixed(2)].join(",");
  }));
  const blob = new Blob(["\\uFEFF" + lines.join("\\n")], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "mentor_backtest_" + curDim + "_" + DATA.meta.preset + ".csv";
  a.click();
  URL.revokeObjectURL(a.href);
}
renderStats();

/* ── 主题与换肤坞（与主看板同源） ── */
var THEMES = [
  ["night-gold", "夜金", "#f0b90b"],
  ["tech-blue", "科技蓝", "#38bdf8"],
  ["warm-gold", "暖金", "#d4a574"],
  ["mint", "薄荷", "#6ee7b7"],
  ["paper", "素纸", "#e8e4dc"],
  ["bull-red", "红牛", "#ef4444"],
  ["terminal", "终端", "#ffb000"]
];
function applyTheme(name) {
  var hit = THEMES.some(function (t) { return t[0] === name; });
  document.documentElement.setAttribute("data-theme", hit ? name : "night-gold");
  try {
    /* @108 主题全局跟随：写同源共享 key（首页/二级页互通）；旧 key 保留兼容 */
    localStorage.setItem("mentor-theme", hit ? name : "night-gold");
    localStorage.setItem("mentor-bt-theme", hit ? name : "night-gold");
  } catch (e) {}
  markSkin();
  renderCharts();
}
function markSkin() {
  var cur = document.documentElement.getAttribute("data-theme") || "night-gold";
  document.querySelectorAll("#skinPanel .skin-dot").forEach(function (d) {
    d.classList.toggle("on", d.getAttribute("data-theme") === cur);
  });
}
function buildSkinPanel() {
  var p = document.getElementById("skinPanel");
  THEMES.forEach(function (t) {
    var d = document.createElement("div");
    d.className = "skin-dot";
    d.title = t[1];
    d.setAttribute("data-theme", t[0]);
    d.style.background = t[2];
    d.addEventListener("click", function () { applyTheme(t[0]); });
    p.appendChild(d);
  });
}
var savedTheme = null;
try { /* @108 全局跟随：mentor-theme 优先（首页切过主题则跟随），旧独立 key 兜底迁移 */
  savedTheme = localStorage.getItem("mentor-theme") || localStorage.getItem("mentor-bt-theme");
} catch (e) {}
applyTheme(savedTheme || "night-gold");
buildSkinPanel();
/* @108 跨页即时跟随：首页切换主题时本页即时同步（同值跳过防回声） */
try { window.addEventListener("storage", function (ev) {
  if (ev.key !== "mentor-theme" || !ev.newValue) return;
  if ((document.documentElement.getAttribute("data-theme") || "night-gold") === ev.newValue) return;
  applyTheme(ev.newValue);
}); } catch (e) {}
document.getElementById("skinBtn").addEventListener("click", function () {
  document.getElementById("skinPanel").classList.toggle("open");
});

window.addEventListener("resize", function () {
  ["ch-dd", "ch-eq", "ch-year"].forEach(function (id) {
    const c = echarts.getInstanceByDom(document.getElementById(id));
    if (c) { c.resize(); }
  });
});
"""


def render_html(data: dict) -> str:
    html = _HTML.replace("__CSS__", _CSS)
    html = html.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    html = html.replace("__PLOT__", _PLOT)
    return html


def _ensure_echarts(out_html: Path) -> None:
    """把 ECharts 本地文件放到报告同级 assets/（单文件双击即开）。"""
    candidates = [
        Path.home() / ".qoder-cn/skills/mentor/assets/echarts.min.js",
        Path(__file__).resolve().parent.parent / "vendor" / "echarts.min.js",
    ]
    assets_dir = out_html.parent / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    dst = assets_dir / "echarts.min.js"
    if dst.exists():
        return
    for src in candidates:
        if src.exists():
            shutil.copyfile(src, dst)
            return


# ── CLI ─────────────────────────────────────────────────────
def main() -> None:
    ap = argparse.ArgumentParser(description="谋定网格回测（风控导向压力测试）")
    ap.add_argument("--config", default="config.yaml", help="配置路径（默认 config.yaml）")
    ap.add_argument("--market-dir", default=None, help="日线目录（默认 config 的 data.market_dir）")
    ap.add_argument("--out", default=None, help="输出 JSON/HTML 路径")
    ap.add_argument("--html", action="store_true", help="生成独立 HTML 报告（谋定视觉语言）")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    market_dir = args.market_dir or cfg.get("data", {}).get("market_dir", "data/market")
    data = run(cfg, market_dir)

    if args.html:
        out = Path(args.out or "outputs/backtest_report.html")
        out.parent.mkdir(parents=True, exist_ok=True)
        _ensure_echarts(out)
        out.write_text(render_html(data), encoding="utf-8")
        print(f"HTML 报告已生成: {out}")
    else:
        out = Path(args.out or "outputs/backtest_result.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"JSON 结果已生成: {out}")

    s = data["summary"]
    print(f"区间 {data['meta']['start']} → {data['meta']['end']}（{data['meta']['days']} 交易日）")
    print(f"网格策略: 总收益 {s['total_return']*100:+.1f}%  年化 {s['annual_return']*100:+.1f}%  最大回撤 {s['max_drawdown']:.1f}%（持续 {s['dd_days']} 天）")
    print(f"买入持有: 总收益 {s['bh_total_return']*100:+.1f}%  年化 {s['bh_annual_return']*100:+.1f}%")
    ev = data["events"]
    print(f"事件账本: 买 {ev['buys']} / 卖 {ev['sells']} / 跌破下限暂停 {ev['floor_pause']} / 止损暂停 {ev['stop_pause']} / 仓位拦截 {ev['cap_skip'] + ev['total_skip']}")


if __name__ == "__main__":
    main()
