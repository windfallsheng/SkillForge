"""L2 数据层 · 盘中实时快照（腾讯行情，独立于日线主链路）。

每日盘中由 crontab 每 5 分钟执行一次：
  python -m core.realtime

链路：读 config targets → 腾讯行情一次拉全部标的实时价 → 对齐 outputs/levels.csv
最近档位（level 最小行）→ 落盘 outputs/realtime.json（页面「实时快照」区块读取）。
腾讯接口轻量免认证；失败不阻塞主链路、保留上一份快照。
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd
import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent


def _tx_code(symbol: str, mtype: str) -> str:
    """腾讯行情代码前缀：指数 000xxx→sh；其余 5/6/9→sh，0/1/2/3→sz。"""
    if mtype == "index":
        return f"sh{symbol}" if symbol.startswith("000") else f"sz{symbol}"
    return f"sh{symbol}" if symbol.startswith(("5", "6", "9")) else f"sz{symbol}"


def fetch_quotes(tx_codes: list[str], timeout: float = 10.0) -> dict:
    """腾讯行情一次多代码：返回 {tx_code: {...}}，GBK 解码。"""
    url = "http://qt.gtimg.cn/q=" + ",".join(tx_codes)
    resp = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
    resp.encoding = "gbk"
    out: dict = {}
    for line in resp.text.strip().split(";"):
        if "=" not in line or '"' not in line:
            continue
        var, payload = line.split("=", 1)
        code = var.strip().split("_")[-1]
        f = payload.strip().strip('"').split("~")
        if len(f) < 33:
            continue
        try:
            out[code] = {
                "name": f[1], "code": f[2],
                "price": float(f[3]), "prev_close": float(f[4]),
                "pct_chg": float(f[32]),
            }
        except ValueError:
            continue
    return out


def main() -> int:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    targets = cfg.get("grid", {}).get("targets", [])
    tx_map = {_tx_code(str(t["symbol"]), t.get("type", "etf")): t for t in targets}

    quotes = fetch_quotes(list(tx_map))

    levels_file = ROOT / "outputs" / "levels.csv"
    levels = pd.read_csv(levels_file, dtype={"symbol": str}) if levels_file.exists() else pd.DataFrame()

    out_quotes = []
    for t in targets:
        sym = str(t["symbol"])
        q = quotes.get(_tx_code(sym, t.get("type", "etf")))
        if not q:
            continue
        item = {"symbol": sym, "type": t.get("type", "etf"), "name": t.get("name", q["name"]),
                "price": q["price"], "pct_chg": q["pct_chg"]}
        if not levels.empty:
            sub = levels[levels["symbol"].astype(str).eq(sym)].sort_values("level")
            if not sub.empty:
                row = sub.iloc[0]
                up, low = float(row["upper_sell"]), float(row["lower_buy"])
                item.update({
                    "upper_sell": up, "lower_buy": low,
                    "to_upper_pct": round((up - q["price"]) / q["price"] * 100, 2),
                    "to_lower_pct": round((low - q["price"]) / q["price"] * 100, 2),
                })
        out_quotes.append(item)

    if not out_quotes:
        print("[realtime] 未取到任何标的行情，保留旧快照", file=sys.stderr)
        return 1

    payload = {"ts": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "quotes": out_quotes}
    out_dir = ROOT / "outputs"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "realtime.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[realtime] {len(out_quotes)} 个标的快照已落盘 · {payload['ts']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
