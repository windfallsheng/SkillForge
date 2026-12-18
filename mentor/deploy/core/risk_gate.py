"""L3 风控闸门 · 买入前校验（信号与真实资金之间的强制关卡）。

只拦截与标记，不产生新信号：
- 单标的仓位上限（网格类 20% / 可转债 15%）→ 超限 skip
- 总仓位上限（88%，保留 12% 流动性）→ 超限 skip
- 组合浮亏暂停线（网格标的 10% / 转债 8%）→ 对应标的 paused
- 单边下跌 N 日 → 对应标的标记 observe

原则：买入信号先过闸，过不去就不出买入指令。
多标的：浮亏暂停与单边下跌观察按标的（target_code）独立判定，互不连坐。
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger("core.risk_gate")

_GRID_TYPES = ("etf", "index", "stock")


def _held_value(holdings: pd.DataFrame, ttype: str) -> float:
    sub = holdings[holdings["type"].eq(ttype)]
    val = 0.0
    for _, h in sub.iterrows():
        qty = float(h["quantity"] or 0)
        price = float(h["current_price"] or 0) or float(h["cost_price"] or 0)
        val += qty * price
    return val


def check(cfg: dict, signals: pd.DataFrame, holdings: pd.DataFrame, market_dir: Path) -> pd.DataFrame:
    """对买入类信号逐一校验，改写 risk_status。返回校验后的信号表。"""
    if signals.empty:
        return signals

    capital = float(cfg["capital"])
    risk = cfg["risk"]
    g = cfg["grid"]
    b = cfg["convertible_bond"]
    max_total = float(risk["max_total_position"])
    down_days = int(risk["single_side_down_days"])

    # ── 组合现状 ──
    total_position = sum(_held_value(holdings, t) for t in _GRID_TYPES) + _held_value(holdings, "cb")

    # ── 网格标的逐标的：浮亏暂停 + 单边下跌 ──
    paused_codes: set[str] = set()
    pause_msgs: dict[str, str] = {}
    down_streaks: dict[str, int] = {}
    for t in g.get("targets", []):
        symbol, mtype = str(t["symbol"]), t.get("type", "etf")
        name = t.get("name", symbol)
        data_file = market_dir / f"{symbol}.parquet"
        if not data_file.exists():
            continue
        df = pd.read_parquet(data_file)
        if len(df) < 2:
            continue
        closes = df["close"].tail(down_days + 1)
        down_streaks[symbol] = int((closes.diff().dropna() < 0).sum())
        sub = holdings[holdings["type"].eq(mtype) & holdings["code"].astype(str).eq(symbol)]
        if sub.empty:
            continue
        cost = float(sub["cost_price"].iloc[0] or 0)
        if cost:
            pnl = float(closes.iloc[-1]) / cost - 1
            if pnl <= -float(g["stop_loss_ratio"]):
                paused_codes.add(symbol)
                pause_msgs[symbol] = f"{name} 浮亏 {pnl*100:.1f}% 达暂停线"

    # 转债组合浮亏（组合级暂停，全局生效）
    cb_pause = ""
    cb_sub = holdings[holdings["type"].eq("cb")]
    if not cb_sub.empty and (cb_sub["current_price"] > 0).any():
        cb_pnl = (cb_sub["current_price"] / cb_sub["cost_price"] - 1).mean()
        if cb_pnl <= -float(b["combo_stop_loss"]):
            cb_pause = f"转债组合浮亏 {cb_pnl*100:.1f}% 达暂停线"

    # ── 逐条校验 ──
    for idx, s in signals.iterrows():
        if s["action"] != "buy":
            signals.at[idx, "risk_status"] = "pass" if s["risk_status"] == "pending" else s["risk_status"]
            continue

        ttype, code = s["target_type"], str(s["target_code"])

        # 组合级暂停：转债浮亏（只影响转债买入）
        if ttype == "cb" and cb_pause:
            signals.at[idx, "risk_status"] = "paused"
            signals.at[idx, "trigger_reason"] += f"｜风控闸门拦截：{cb_pause}"
            continue

        # 标的级暂停：该网格标的浮亏达线（不影响其它标的）
        if code in paused_codes:
            signals.at[idx, "risk_status"] = "paused"
            signals.at[idx, "trigger_reason"] += f"｜风控闸门拦截：{pause_msgs[code]}"
            continue

        # 单标的仓位上限
        limit = float(g["max_position_ratio"]) if ttype in _GRID_TYPES else float(b["max_position_ratio"])
        sub = holdings[holdings["type"].eq(ttype) & holdings["code"].astype(str).eq(code)]
        pos_val = 0.0
        for _, h in sub.iterrows():
            qty = float(h["quantity"] or 0)
            price = float(h["current_price"] or 0) or float(h["cost_price"] or 0)
            pos_val += qty * price
        if pos_val + float(s["amount"]) > capital * limit:
            signals.at[idx, "risk_status"] = "skipped"
            signals.at[idx, "trigger_reason"] += f"｜风控闸门拦截：单标的上限 {limit*100:.0f}%（现 {pos_val/capital*100:.1f}%）"
            continue

        # 总仓位上限
        if total_position + float(s["amount"]) > capital * max_total:
            signals.at[idx, "risk_status"] = "skipped"
            signals.at[idx, "trigger_reason"] += f"｜风控闸门拦截：总仓位将超 {max_total*100:.0f}%（现 {total_position/capital*100:.1f}%）"
            continue

        # 单边下跌 → 观察（不拦截，但标记，按标的独立）
        if down_streaks.get(code, 0) >= down_days:
            signals.at[idx, "risk_status"] = "observe"
            signals.at[idx, "trigger_reason"] += f"｜连续下跌 {down_streaks[code]} 日，建议观察后再执行"
        else:
            signals.at[idx, "risk_status"] = "pass"

    return signals


def snapshot(cfg: dict, holdings: pd.DataFrame, market_dir: Path | None = None) -> dict:
    """组合总览快照（供 portfolio.csv 与看板）。"""
    capital = float(cfg["capital"])

    def held_value_cost(ttype: str) -> tuple[float, float]:
        sub = holdings[holdings["type"].eq(ttype)]
        val, cost = 0.0, 0.0
        for _, h in sub.iterrows():
            qty = float(h["quantity"] or 0)
            price = float(h["current_price"] or 0) or float(h["cost_price"] or 0)
            val += qty * price
            cost += qty * float(h["cost_price"] or 0)
        return val, cost

    grid_val = sum(held_value_cost(t)[0] for t in _GRID_TYPES)
    grid_cost = sum(held_value_cost(t)[1] for t in _GRID_TYPES)
    cb_val, cb_cost = held_value_cost("cb")
    pos_val = grid_val + cb_val
    cash = capital - grid_cost - cb_cost
    total_asset = cash + pos_val

    snap = {
        "total_asset": round(total_asset, 2),
        "cash": round(max(cash, 0.0), 2),
        "grid_value": round(grid_val, 2),
        "cb_value": round(cb_val, 2),
        "position_pct": round(pos_val / capital * 100, 1),
        "max_single": 0.0,
        "combo_pnl_pct": round((pos_val - grid_cost - cb_cost) / (grid_cost + cb_cost) * 100, 1) if (grid_cost + cb_cost) else 0.0,
    }
    for _, h in holdings.iterrows():
        qty = float(h["quantity"] or 0)
        price = float(h["current_price"] or 0) or float(h["cost_price"] or 0)
        if qty and price:
            snap["max_single"] = max(snap["max_single"], round(qty * price / capital * 100, 1))
    return snap
