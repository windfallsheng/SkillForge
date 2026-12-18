"""L2 数据层 · 多类型行情拉取（ETF / 指数 / 个股）。

主源 AkShare（东财接口，按类型分派），异常时 BaoStock 备源校验。
落盘 data/market/{symbol}.parquet，返回数据健康状态（最新日期 / 是否过期）。

类型分派：
- etf   → ak.fund_etf_hist_em（前复权）
- index → ak.index_zh_a_hist（指数无复权概念）
- stock → ak.stock_zh_a_hist（前复权）
"""

from __future__ import annotations

import datetime as dt
import logging
import threading
import time
from pathlib import Path

import pandas as pd

log = logging.getLogger("core.fetch_market")

# 强制 requests 超时：akshare 内部请求不带 timeout，数据源限流时 HTTP 会无限挂起；
# 统一注入连接 10s / 读 20s，让主源快速失败自动切 BaoStock 备源（并发提速的关键）。
import requests as _requests
if not getattr(_requests.sessions.Session.request, "_mentor_timeout_patched", False):
    _orig_request = _requests.sessions.Session.request

    def _patched_request(self, method, url, **kwargs):
        kwargs.setdefault("timeout", (10, 20))
        return _orig_request(self, method, url, **kwargs)

    _patched_request._mentor_timeout_patched = True  # type: ignore[attr-defined]
    _requests.sessions.Session.request = _patched_request

_VALID_TYPES = ("etf", "index", "stock")

_BS_LOCK = threading.Lock()  # BaoStock 全局 socket 会话，并发拉数时锁内串行

_COL_MAP = {
    "日期": "date", "时间": "date",
    "开盘": "open", "收盘": "close", "最高": "high", "最低": "low",
    "成交量": "volume", "成交额": "amount",
    "涨跌幅": "pct_change", "换手率": "turnover",
}


def _normalize(raw: pd.DataFrame) -> pd.DataFrame:
    """列名标准化为英文 + 日期解析 + 升序排列。兼容 akshare 中/英列名改版。"""
    if raw is None or raw.empty:
        raise RuntimeError("AkShare 返回空数据")
    df = raw.rename(columns={c: _COL_MAP.get(c, c) for c in raw.columns})
    df["date"] = pd.to_datetime(df["date"])
    keep = [c for c in ["date", "open", "close", "high", "low", "volume", "amount", "pct_change"] if c in df.columns]
    return df[keep].sort_values("date").reset_index(drop=True)


def fetch_from_akshare(symbol: str, mtype: str, days: int = 400) -> pd.DataFrame:
    """AkShare 主源：按类型分派东财接口。"""
    import akshare as ak

    if mtype not in _VALID_TYPES:
        raise ValueError(f"未知类型 {mtype}，支持 {_VALID_TYPES}")

    end = dt.date.today()
    start = end - dt.timedelta(days=days)
    s, e = start.strftime("%Y%m%d"), end.strftime("%Y%m%d")
    if mtype == "etf":
        raw = ak.fund_etf_hist_em(symbol=symbol, period="daily", start_date=s, end_date=e, adjust="qfq")
    elif mtype == "index":
        raw = ak.index_zh_a_hist(symbol=symbol, period="daily", start_date=s, end_date=e)
    else:
        raw = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=s, end_date=e, adjust="qfq")
    return _normalize(raw)


def fetch_from_akshare_retry(symbol: str, mtype: str, days: int = 400,
                             retries: int = 2, backoff: float = 1.0) -> pd.DataFrame:
    """主源重试：东财接口偶发抖动先自愈（指数退避 3s/6s），仍失败抛异常走备源。"""
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            return fetch_from_akshare(symbol, mtype, days)
        except Exception as e:
            last_err = e
            if attempt < retries:
                log.warning("[%s] AkShare 第 %d 次失败(%s)，%.0fs 后重试",
                            symbol, attempt + 1, e, backoff * (attempt + 1))
                time.sleep(backoff * (attempt + 1))
    raise last_err  # type: ignore[misc]


def _bs_code(symbol: str, mtype: str) -> str:
    """BaoStock 代码前缀：指数 000xxx→sh / 399xxx→sz；其余 5/6/9→sh，0/1/2/3→sz。"""
    if mtype == "index":
        return f"sh.{symbol}" if symbol.startswith("000") else f"sz.{symbol}"
    return f"sh.{symbol}" if symbol.startswith(("5", "6", "9")) else f"sz.{symbol}"


def fetch_from_baostock(symbol: str, mtype: str, days: int = 400) -> pd.DataFrame:
    """BaoStock 备源：前复权日线，个股/指数支持比 ETF 更全（全局 socket，_BS_LOCK 内串行）。"""
    import baostock as bs

    with _BS_LOCK:
        bs.login()
        try:
            code = _bs_code(symbol, mtype)
            end = dt.date.today().strftime("%Y-%m-%d")
            start = (dt.date.today() - dt.timedelta(days=days)).strftime("%Y-%m-%d")
            rs = bs.query_history_k_data_plus(
                code, "date,open,close,high,low,volume", start_date=start, end_date=end,
                frequency="d", adjustflag="2",
            )
            rows = []
            while rs.error_code == "0" and rs.next():
                rows.append(rs.get_row_data())
            if not rows:
                raise RuntimeError("BaoStock 返回空数据")
            df = pd.DataFrame(rows, columns=["date", "open", "close", "high", "low", "volume"])
            df["date"] = pd.to_datetime(df["date"])
            for c in ["open", "close", "high", "low", "volume"]:
                df[c] = pd.to_numeric(df[c], errors="coerce")
            return df.sort_values("date").reset_index(drop=True)
        finally:
            bs.logout()


def fetch(symbol: str, mtype: str, data_file: Path, stale_days: int = 4) -> dict:
    """拉取行情日线并落盘；返回健康状态。主源失败自动切备源，双源皆败退回本地缓存。"""
    status: dict = {"symbol": symbol, "type": mtype, "ok": True, "source": "akshare",
                    "last_date": None, "last_success": None, "stale": False, "warnings": []}
    try:
        df = fetch_from_akshare_retry(symbol, mtype)
        status["last_date"] = df["date"].max()
        status["last_success"] = dt.datetime.now().strftime("%H:%M:%S")
    except Exception as e:  # 主源失败 → 备源
        log.warning("[%s] AkShare 失败(%s)，尝试 BaoStock 备源", symbol, e)
        status["warnings"].append(f"AkShare 主源失败: {e}")
        try:
            df = fetch_from_baostock(symbol, mtype)
            status["source"] = "baostock"
            status["last_date"] = df["date"].max()
            status["last_success"] = dt.datetime.now().strftime("%H:%M:%S")
        except Exception as e2:
            status["ok"] = False
            status["warnings"].append(f"BaoStock 备源亦失败: {e2}")
            # 回退本地缓存
            if data_file.exists():
                df = pd.read_parquet(data_file)
                status["last_date"] = df["date"].max()
                status["warnings"].append("数据来自本地缓存，信号仅供参考")
            else:
                status["warnings"].append("无本地缓存可用，本日无法出该标的信号")
                return status

    if status["ok"]:
        data_file.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(data_file, index=False)

    # 健康检查：数据是否过期
    if status["last_date"] is not None:
        age = (pd.Timestamp.now().normalize() - status["last_date"]).days
        if age > stale_days:
            status["stale"] = True
            status["warnings"].append(f"数据停留于 {status['last_date'].date()}，已 {age} 天未更新")
    return status
