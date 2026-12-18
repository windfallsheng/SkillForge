"""L3 规则引擎 · 多标的网格档位触发（ETF / 指数 / 个股）。

输入：config（grid.targets 标的池）+ 各标的日线（data/market/{symbol}.parquet）+ 持仓。
输出：档位表 levels + 规则信号 signals（来源恒为 RULE）。

原则：网格只负责「触发」，每条信号必须携带可追溯的 trigger_reason。
指数（index）类标的信号仅供择时参考——指数不可直接交易，提示执行对应 ETF。
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger("core.grid_engine")

_SIGNAL_COLS = ["priority", "target_type", "target_code", "target_name", "action",
                "amount", "trigger_reason", "risk_status", "source", "date"]


def run(cfg: dict, market_dir: Path, holdings: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """对 grid.targets 逐标的计算网格档位与触发信号。返回 (levels, signals)。"""
    g = cfg["grid"]
    targets = g.get("targets", [])
    if not targets:
        log.warning("grid.targets 为空，网格引擎静默跳过")
        return pd.DataFrame(), pd.DataFrame(columns=_SIGNAL_COLS)

    levels_rows: list[dict] = []
    signal_rows: list[dict] = []

    for t in targets:
        symbol = str(t["symbol"])
        mtype = t.get("type", "etf")
        name = t.get("name", symbol)
        step = float(t.get("grid_step", g["grid_step"]))
        level_amount = float(t.get("level_amount", g["level_amount"]))
        stop_loss = float(t.get("stop_loss_ratio", g["stop_loss_ratio"]))
        floor_buffer = float(t.get("floor_buffer", g["floor_buffer"]))
        lookback = int(t.get("lookback_days", g["lookback_days"]))
        levels_n = int(t.get("levels", g["levels"]))

        data_file = market_dir / f"{symbol}.parquet"
        if not data_file.exists():
            log.warning("[%s] 数据文件不存在，跳过该标的网格", symbol)
            continue
        df = pd.read_parquet(data_file)
        if df.empty or len(df) < 2:
            log.warning("[%s] 数据不足 2 行，跳过该标的网格", symbol)
            continue

        current_price = float(df["close"].iloc[-1])
        today = pd.Timestamp(df["date"].iloc[-1]).date()

        # 价格下限：近 lookback 日低点再留缓冲，跌破即暂停该标的买入
        window = df.tail(lookback)
        floor = float(window["low"].min()) * (1 + floor_buffer)

        # 档位表：以上一档卖出、下一档买入为基准铺开
        for i in range(1, levels_n + 1):
            levels_rows.append({
                "type": mtype, "symbol": symbol, "name": name,
                "current_price": round(current_price, 3),
                "level": i,
                "upper_sell": round(current_price * (1 + step * i), 3),
                "lower_buy": round(current_price * (1 - step * i), 3),
                "distance_pct": round(step * i * 100, 2),
                "level_amount": level_amount,
                "floor_price": round(floor, 3),
            })

        # 持仓现状（用于 trigger_reason 与风控提示）
        hold = holdings[holdings["type"].eq(mtype) & holdings["code"].astype(str).eq(symbol)]
        hold_qty = int(hold["quantity"].sum()) if not hold.empty else 0
        cost = float(hold["cost_price"].iloc[0]) if (not hold.empty and hold["cost_price"].iloc[0]) else 0.0
        pnl_pct = (current_price / cost - 1) if cost else 0.0

        def sig(action: str, amount: float, reason: str, priority: int = 3) -> dict:
            return {"priority": priority, "target_type": mtype, "target_code": symbol,
                    "target_name": name, "action": action, "amount": round(amount, 2),
                    "trigger_reason": reason, "risk_status": "pending", "source": "RULE"}

        if current_price <= floor:
            s = sig("paused", 0.0, f"现价 {current_price:.3f} 已跌破下限 {floor:.3f}，暂停该标的买入", priority=1)
        elif pnl_pct and pnl_pct <= -stop_loss:
            s = sig("paused", 0.0, f"{name} 浮亏 {pnl_pct*100:.1f}% 达暂停线，暂停买入", priority=1)
        else:
            # 网格触发：以最近一根 K 线的相对位置判断
            up_1 = current_price * (1 + step)
            down_1 = current_price * (1 - step)
            if current_price >= up_1 and hold_qty > 0:
                s = sig("sell", level_amount, f"现价 {current_price:.3f} 触及上档卖出线 {up_1:.3f}，卖出 1 档", priority=2)
            elif current_price <= down_1:
                s = sig("buy", level_amount, f"现价 {current_price:.3f} 触及下档买入线 {down_1:.3f}，买入 1 档", priority=3)
            else:
                s = sig("hold", 0.0, f"现价 {current_price:.3f} 位于网格中枢，上下档均未触及 —— 不操作", priority=4)

        # 指数不可直接交易：非 hold 信号追加参考提示
        if mtype == "index" and s["action"] in ("buy", "sell", "paused"):
            s["trigger_reason"] += "（指数不可直接交易，请执行对应 ETF）"

        s["date"] = today
        signal_rows.append(s)

    levels = pd.DataFrame(levels_rows)
    signals = pd.DataFrame(signal_rows, columns=_SIGNAL_COLS) if signal_rows \
        else pd.DataFrame(columns=_SIGNAL_COLS)
    return levels, signals
