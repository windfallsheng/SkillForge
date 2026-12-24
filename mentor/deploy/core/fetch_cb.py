"""L2 数据层 · 可转债双低拉取。

主源 AkShare（ak.bond_cb_jsl，集思录口径）。免 cookie 仅返回部分行（约 30 行），
全量需在环境变量 JSL_COOKIE 提供集思录 cookie；数据不足时明确告警，绝不硬算。
落盘 data/cb.parquet。
"""

from __future__ import annotations

import logging
import os
import threading
import time
from pathlib import Path

import pandas as pd

log = logging.getLogger("core.fetch_cb")

# 兼容不同版本 akshare 的中/英列名
_COL_MAP = {
    "代码": "code", "bond_id": "code",
    "转债名称": "name", "名称": "name", "bond_nm": "name",
    "现价": "price", "price": "price",
    "转股溢价率": "premium_rt", "溢价率": "premium_rt", "premium_rt": "premium_rt",
    "双低": "double_low", "dblow": "double_low",
    "转股价值": "convert_value", "convert_value": "convert_value",
    "到期税前收益": "ytm", "到期收益率": "ytm", "ytm_rt": "ytm", "ytm": "ytm",
}


def _call_jisilu(cookie: str | None):
    """在独立线程中调用集思录接口（akshare 内部请求无超时，须套时限沙盒）。"""
    import akshare as ak
    return ak.bond_cb_jsl(cookie=cookie) if cookie else ak.bond_cb_jsl()


def _call_jisilu_bounded(cookie: str | None, timeout: float = 45.0):
    """线程沙盒：限时调用集思录，超时抛 TimeoutError（daemon 线程弃置，不阻塞退出）。"""
    box: dict = {}
    t = threading.Thread(target=lambda: box.setdefault("raw", _call_jisilu(cookie)), daemon=True)
    t.start()
    t.join(timeout=timeout)
    if t.is_alive():
        raise TimeoutError("集思录请求 45s 未返回，弃置线程")
    return box.get("raw")


def fetch(cb_file: Path, stale_days: int = 7) -> dict:
    """拉取可转债双低数据并落盘；返回健康状态。"""
    status: dict = {"ok": True, "source": "akshare", "last_date": None, "last_success": None, "rows": 0, "stale": False, "warnings": []}
    try:
        cookie = os.environ.get("JSL_COOKIE", None)
        raw, last_err = None, None
        for attempt in range(3):  # 偶发抖动先自愈：重试 2 次 + 指数退避，仍失败才告警
            try:
                raw = _call_jisilu_bounded(cookie)
                break
            except Exception as e:
                last_err = e
                if attempt < 2:
                    log.warning("集思录第 %d 次失败(%s)，%ds 后重试", attempt + 1, e, 3 * (attempt + 1))
                    time.sleep(3 * (attempt + 1))
        if raw is None:
            raise last_err
        if raw.empty:
            raise RuntimeError("AkShare 返回空数据")

        raw = raw.rename(columns={c: _COL_MAP.get(c, c) for c in raw.columns})
        need = ["code", "name", "price", "premium_rt", "double_low"]
        missing = [c for c in need if c not in raw.columns]
        if missing:
            raise RuntimeError(f"缺少关键列: {missing}，akshare 上游可能改版")
        # @125 到期收益率（可选列）：集思录有则带上，供页面轮动排序器多维排序；缺失不 fatal
        if "ytm" in raw.columns:
            need.append("ytm")

        df = raw[need].copy()
        for c in ["price", "premium_rt", "double_low", "ytm"]:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce")
        # 双低缺失时按公式补算：双低 = 价格 + 溢价率 × 100
        df["double_low"] = df["double_low"].fillna(df["price"] + df["premium_rt"] * 100)
        df = df.dropna(subset=["price"]).reset_index(drop=True)
        df["fetch_date"] = pd.Timestamp.now().normalize()

        cb_file.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(cb_file, index=False)
        status["rows"] = len(df)
        status["last_date"] = pd.Timestamp.now().normalize()
        status["last_success"] = pd.Timestamp.now().strftime("%H:%M:%S")

        # 免 cookie 只能拿到约 30 行，不足以做全市场双低排序 → 明确告警
        if status["rows"] < 100:
            status["ok"] = False
            status["warnings"].append(
                f"仅获取 {status['rows']} 行（免 cookie 受限），不足以全市场双低排序。"
                "请在环境变量 JSL_COOKIE 中配置集思录 cookie 后重跑；"
                "本轮转债信号暂停输出，绝不硬算。"
            )
    except Exception as e:
        status["ok"] = False
        status["warnings"].append(f"可转债数据拉取失败: {e}")
        if cb_file.exists():
            status["warnings"].append("回退本地缓存，转债信号仅供参考")
            df = pd.read_parquet(cb_file)
            status["rows"] = len(df)
            status["last_date"] = df["fetch_date"].max() if "fetch_date" in df.columns else None
        else:
            status["warnings"].append("无本地缓存可用，本日无法出转债信号")

    if status["last_date"] is not None:
        age = (pd.Timestamp.now().normalize() - pd.Timestamp(status["last_date"])).days
        if age > stale_days:
            status["stale"] = True
            status["warnings"].append(f"数据停留于 {pd.Timestamp(status['last_date']).date()}，已 {age} 天未更新")
    return status
