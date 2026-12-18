"""L3 规则引擎 · 可转债双低轮动。

双低 = 价格 + 溢价率 × 100。每周一轮：
- 持有检查：价格 > 130 或溢价率 > 30 → 卖出；双低跌出全市场前 20% → 轮换卖出
- 新买候选：价格 < 124 且溢价率 < 20 且双低排名前 N
数据不足（免 cookie 受限）时拒绝出信号，绝不硬算。
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger("core.cb_engine")

_SIGNAL_COLS = ["priority", "target_type", "target_code", "target_name", "action",
                "amount", "trigger_reason", "risk_status", "source"]


def run(cfg: dict, data_file: Path, holdings: pd.DataFrame) -> pd.DataFrame:
    b = cfg["convertible_bond"]
    signals = pd.DataFrame(columns=_SIGNAL_COLS)
    if not data_file.exists():
        log.warning("可转债数据文件不存在，跳过双低引擎")
        return signals

    df = pd.read_parquet(data_file)
    if df.empty or len(df) < 100:
        # 数据不足：拒绝出信号（fetch 层已告警，这里静默跳过，保证不硬算）
        log.warning("可转债数据不足 100 行，双低引擎不出信号")
        return signals

    df = df.sort_values("double_low").reset_index(drop=True)
    top_n = int(b["double_low_top"])
    top20_pct = max(1, int(len(df) * float(b["sell_double_low_pct"])))
    today = pd.Timestamp(df["fetch_date"].iloc[0]).date() if "fetch_date" in df.columns else pd.Timestamp.now().date()

    cb_hold = holdings[holdings["type"].eq("cb")]
    held_codes = set(cb_hold["code"].astype(str))

    rows = []

    def sig(code: str, name: str, action: str, amount: float, reason: str, priority: int) -> dict:
        return {"priority": priority, "target_type": "cb", "target_code": str(code),
                "target_name": name, "action": action, "amount": round(amount, 2),
                "trigger_reason": reason, "risk_status": "pending", "source": "RULE"}

    # ── 持有检查：卖出条件 ──
    if held_codes:
        for code in held_codes:
            row = df[df["code"].astype(str).eq(code)]
            if row.empty:
                continue
            r = row.iloc[0]
            price, prem, dl = float(r["price"]), float(r["premium_rt"]), float(r["double_low"])
            name = str(r["name"])
            if price > float(b["sell_price_gt"]):
                rows.append(sig(code, name, "sell", float(b["per_amount"]), f"价格 {price:.1f} > {b['sell_price_gt']}，触发卖出", priority=2))
            elif prem > float(b["sell_premium_gt"]):
                rows.append(sig(code, name, "sell", float(b["per_amount"]), f"溢价率 {prem:.1f}% > {b['sell_premium_gt']}%，触发卖出", priority=2))
            else:
                rank = int(df.index[df["code"].astype(str).eq(code)][0]) + 1
                if rank > top20_pct:
                    rows.append(sig(code, name, "sell", float(b["per_amount"]), f"双低排名第 {rank}，跌出全市场前 {float(b['sell_double_low_pct'])*100:.0f}%，轮换卖出", priority=2))

    # ── 新买候选：双低前 N 且满足买入条件 ──
    if len(held_codes) < int(b["max_holdings"]):
        for _, r in df.head(top_n).iterrows():
            code, name = str(r["code"]), str(r["name"])
            if code in held_codes:
                continue
            price, prem = float(r["price"]), float(r["premium_rt"])
            if price < float(b["buy_price_max"]) and prem < float(b["buy_premium_max"]):
                rows.append(sig(code, name, "buy", float(b["per_amount"]),
                                f"双低 {float(r['double_low']):.1f}（价格 {price:.1f} < {float(b['buy_price_max']):g}，溢价 {prem:.1f}% < {float(b['buy_premium_max']):g}%），进入买入候选", priority=3))

    if not rows:
        rows.append(sig("-", "-", "hold", 0.0, "持仓均未触发卖出，无新增双低候选 —— 不操作", priority=4))

    out = pd.DataFrame(rows)
    out["date"] = today
    return out
