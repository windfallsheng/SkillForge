"""谋定 · 全链路编排器。

每日收盘后执行一次：
  python -m core.main [--ai] [--preset 方案名]

链路：拉数据（多标的行情 + 可转债）→ 规则引擎（多标的网格 + 双低）→ 风控闸门 → 信号落盘 → AI 附注（可选）

铁律：
- 规则信号先跑完先落盘，AI 后置异步可选，失败不阻塞；
- 数据缺失时明确告警，绝不硬算；
- 系统永不触碰下单，一切信号由你在券商 APP 亲手执行。
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import socket
import sys
from pathlib import Path

import pandas as pd
import yaml

from core import ai_review, cb_engine, fetch_cb, fetch_market, grid_engine, risk_gate

ROOT = Path(__file__).resolve().parent.parent


def load_config(path: Path | None = None) -> dict:
    """读规则配置；path 缺省读当前生效镜像 config.yaml（可传 presets/ 下方案文件临时跑）。"""
    src = path or (ROOT / "config.yaml")
    with open(src, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_holdings(path: Path) -> pd.DataFrame:
    cols = ["type", "code", "name", "quantity", "cost_price", "current_price", "note"]
    if not path.exists():
        return pd.DataFrame(columns=cols)
    df = pd.read_csv(path, dtype={"code": str})
    df["quantity"] = pd.to_numeric(df.get("quantity", 0), errors="coerce").fillna(0)
    df["cost_price"] = pd.to_numeric(df.get("cost_price", 0), errors="coerce").fillna(0)
    df["current_price"] = pd.to_numeric(df.get("current_price", 0), errors="coerce").fillna(0)
    return df


def setup_logging() -> None:
    logs_dir = ROOT / "logs"
    logs_dir.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s %(message)s",
        handlers=[
            logging.FileHandler(logs_dir / f"run_{stamp}.log", encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def setup_network_timeout(seconds: int = 20) -> None:
    """全局 socket 超时保险丝：akshare 内部请求无超时，网络故障时会挂死整个任务。"""
    socket.setdefaulttimeout(seconds)


def main() -> int:
    parser = argparse.ArgumentParser(description="谋定 · 每日信号生成")
    parser.add_argument("--ai", action="store_true", help="规则落盘后追加 AI 审查附注")
    parser.add_argument("--preset", metavar="方案名", help="用 presets/ 下的指定方案跑本次（不改变当前生效配置）")
    args = parser.parse_args()

    setup_logging()
    setup_network_timeout()
    log = logging.getLogger("core.main")
    if args.preset:
        preset_file = ROOT / "presets" / f"{args.preset}.yaml"
        if not preset_file.exists():
            log.error("方案不存在：%s", preset_file.relative_to(ROOT))
            return 2
        cfg = load_config(preset_file)
        log.info("使用方案「%s」跑本次（当前生效配置不变）", args.preset)
    else:
        cfg = load_config()
    data_cfg, out_cfg = cfg["data"], cfg["outputs"]

    today = dt.date.today()
    out_dir = ROOT / out_cfg["dir"]
    out_dir.mkdir(exist_ok=True)

    log.info("═" * 60)
    log.info("谋定启动 · %s", today)

    # ── L2 数据层：多标的行情 + 可转债 ──────────────────────
    health: dict = {"markets": {}, "cb": {}}
    market_dir = ROOT / data_cfg["market_dir"]
    market_dir.mkdir(parents=True, exist_ok=True)
    cb_file = ROOT / data_cfg["cb_file"]

    for t in cfg["grid"].get("targets", []):
        symbol, mtype = str(t["symbol"]), t.get("type", "etf")
        status = fetch_market.fetch(symbol, mtype, market_dir / f"{symbol}.parquet",
                                    int(data_cfg["stale_days"]))
        health["markets"][symbol] = status
        for w in status.get("warnings", []):
            log.warning("[%s] %s", symbol, w)
        log.info("[%s] %s 拉取完成 · 源=%s · 最新=%s",
                 symbol, t.get("name", symbol), status["source"], status["last_date"])

    health["cb"] = fetch_cb.fetch(cb_file, stale_days=7)
    for w in health["cb"].get("warnings", []):
        log.warning("[cb] %s", w)

    holdings = load_holdings(ROOT / data_cfg["holdings_file"])

    # ── L3 规则引擎 ────────────────────────────────────────
    levels, grid_sigs = grid_engine.run(cfg, market_dir, holdings)
    cb_sigs = cb_engine.run(cfg, cb_file, holdings)

    signal_cols = ["priority", "target_type", "target_code", "target_name", "action",
                   "amount", "trigger_reason", "risk_status", "source", "date"]
    frames = [f for f in (grid_sigs, cb_sigs) if not f.empty]
    signals = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=signal_cols)
    signals = risk_gate.check(cfg, signals, holdings, market_dir)

    # ── L4 输出层（来源=RULE） ─────────────────────────────
    signal_file = out_dir / f"{out_cfg['signal_prefix']}_{today.strftime('%Y%m%d')}.csv"
    signals.to_csv(signal_file, index=False, encoding="utf-8-sig")
    log.info("规则信号落盘: %s（%d 条）", signal_file.name, len(signals))

    if not levels.empty:
        levels.to_csv(out_dir / "levels.csv", index=False, encoding="utf-8-sig")

    snap = risk_gate.snapshot(cfg, holdings, market_dir)
    pd.DataFrame([snap]).to_csv(out_dir / "portfolio.csv", index=False, encoding="utf-8-sig")

    def _jsonable(v):
        # list/dict/str 原样保留（warnings 是 list，str() 会毁掉结构）
        return v if isinstance(v, (list, dict, str)) else str(v)

    health_payload = {
        "date": today.strftime("%Y-%m-%d"),
        # @114 健康面板触发时间（本次运行完成时刻，页面据此展示「最近刷新」）
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "markets": {sym: {k: _jsonable(v) for k, v in st.items()} for sym, st in health["markets"].items()},
        "cb": {k: _jsonable(v) for k, v in health["cb"].items()},
        "signal_file": signal_file.name,
        "signals_count": int(len(signals)),
    }
    (out_dir / "health.json").write_text(json.dumps(health_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # ── AI 审查层（后置、可选、隔离） ──────────────────────
    if args.ai:
        ai_file = out_dir / f"{out_cfg['ai_prefix']}_{today.strftime('%Y%m%d')}.txt"
        r = ai_review.run(cfg, signal_file, holdings, snap, health_payload, ai_file)
        log.info("AI 审查: %s → %s", r["note"], r["file"])
    else:
        log.info("未加 --ai，跳过 AI 审查附注（规则信号不受影响）")

    # 收尾摘要
    log.info("─" * 60)
    for _, s in signals.iterrows():
        mark = {"pass": "✓", "observe": "△", "skipped": "✗", "paused": "⛔"}.get(s["risk_status"], "?")
        log.info("[%s] %s %s %s | %s", mark, s["action"].upper(), s["target_name"], s["trigger_reason"], s["risk_status"])
    log.info("═" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
