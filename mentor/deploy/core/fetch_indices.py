# -*- coding: utf-8 -*-
"""L2 数据层 · 大盘指数行情（A股 / 港股 / 美股 / 贵金属）。

主源：新浪轻量行情 hq.sinajs.cn（GBK 文本，一次请求全量、避开东财 push2 限流）；
备源：BaoStock 日线（仅 A 股指数，拿近两日收盘自算涨跌）。
返回标准化列表，单指数失败不阻塞整链，问题进 warnings。
"""

from __future__ import annotations

import datetime as dt
import logging
import re
import threading

import pandas as pd

log = logging.getLogger("core.fetch_indices")

_HQ_URL = ("https://hq.sinajs.cn/list=s_sh000001,s_sz399001,s_sz399006,"
           "rt_hkHSI,rt_hkHSTECH,int_dji,int_nasdaq,int_sp500,"
           "hf_XAU,hf_XAG,hf_GC,hf_SI")
_HQ_HEADERS = {"Referer": "https://finance.sina.com.cn"}

# 目标指数清单：(新浪代码, 展示名, 市场)
_TARGETS = [
    ("s_sh000001", "上证指数", "A股"),
    ("s_sz399001", "深证成指", "A股"),
    ("s_sz399006", "创业板指", "A股"),
    ("rt_hkHSI", "恒生指数", "港股"),
    ("rt_hkHSTECH", "恒生科技", "港股"),
    ("int_dji", "道琼斯", "美股"),
    ("int_nasdaq", "纳斯达克", "美股"),
    ("int_sp500", "标普500", "美股"),
    ("hf_XAU", "伦敦金", "贵金属"),
    ("hf_XAG", "伦敦银", "贵金属"),
    ("hf_GC", "纽约金", "贵金属"),
    ("hf_SI", "纽约银", "贵金属"),
]


def _parse_line(line: str) -> tuple[str, dict] | None:
    """解析一行 hq_str_xxx="字段"; 返回 (代码, {price, pct_change})，解析失败返回 None。

    四种格式：
    - s_ A股指数：名称,最新价,涨跌额,涨跌幅,成交量,成交额
    - rt_hk 港股：代码,名称,今开,昨收,最高,最低,最新价,涨跌额,涨跌幅,...
    - int_ 美股：名称,最新价,涨跌额,涨跌幅
    - hf_ 外盘贵金属：最新价,买价,卖价,最高,最低,昨收,时间,...（涨跌幅由昨收自算）
    """
    m = re.search(r'hq_str_([A-Za-z0-9_]+)="(.*)";', line)
    if not m:
        return None
    code, body = m.group(1), m.group(2).strip()
    f = body.split(",")
    try:
        if code.startswith("int_"):
            if len(f) < 4 or not f[1]:
                return None
            return code, {"price": round(float(f[1]), 2), "pct_change": float(f[3])}
        if code.startswith("rt_hk"):
            if len(f) < 9 or not f[6]:
                return None
            return code, {"price": round(float(f[6]), 2), "pct_change": float(f[8])}
        if code.startswith("hf_"):  # 外盘贵金属：f[0]=最新价 f[5]=昨收
            if len(f) < 6 or not f[0]:
                return None
            prev = float(f[5])
            if prev <= 0:
                return None
            price = float(f[0])
            return code, {"price": round(price, 2),
                          "pct_change": round((price / prev - 1) * 100, 2)}
        if len(f) < 4 or not f[1]:  # s_ A股指数
            return None
        return code, {"price": round(float(f[1]), 2), "pct_change": float(f[3])}
    except (ValueError, IndexError):
        return None


def _baostock_fallback(targets: list[tuple[str, str, str]]) -> list[dict]:
    """备源：BaoStock 拉 A 股指数近 10 个交易日日线，末两日收盘自算涨跌。"""
    import baostock as bs

    out: list[dict] = []
    lg = bs.login()
    if lg.error_code != "0":
        raise RuntimeError(f"BaoStock 登录失败：{lg.error_msg}")
    try:
        end = dt.date.today()
        start = end - dt.timedelta(days=14)
        for code, name, market in targets:
            if not code.startswith("s_"):
                continue
            bs_code = code[2:4] + "." + code[4:]  # s_sh000001 → sh.000001
            rs = bs.query_history_k_data_plus(
                bs_code, "date,close", start_date=start.strftime("%Y-%m-%d"),
                end_date=end.strftime("%Y-%m-%d"), frequency="d", adjustflag="3")
            if rs.error_code != "0":
                log.warning("[%s] BaoStock 指数失败：%s", bs_code, rs.error_msg)
                continue
            rows = [r for r in rs.data if r[1]]
            if len(rows) < 2:
                continue
            close = float(rows[-1][1])
            prev = float(rows[-2][1])
            pct = round((close / prev - 1) * 100, 2) if prev else 0.0
            out.append({"code": code, "name": name, "market": market,
                        "price": round(close, 2), "pct_change": pct, "source": "baostock"})
    finally:
        bs.logout()
    return out


def fetch() -> tuple[list[dict], list[dict], list[str]]:
    """返回 (indices, valuations, warnings)。

    indices 每项：{code, name, market, price, pct_change, source}，按 _TARGETS 顺序。
    valuations（@125 起）：宽基指数 PE 历史分位估值带，拉取失败/超时为空列表，不阻塞行情。
    """
    import requests

    parsed: dict[str, dict] = {}
    warnings: list[str] = []
    try:
        r = requests.get(_HQ_URL, headers=_HQ_HEADERS, timeout=12)
        r.encoding = "gbk"
        for line in r.text.strip().splitlines():
            got = _parse_line(line)
            if got is not None:
                parsed[got[0]] = got[1]
    except Exception as e:
        warnings.append(f"新浪指数行情失败：{e}")

    missing = [t for t in _TARGETS if t[0] not in parsed]
    if missing:
        try:
            for item in _baostock_fallback(missing):
                parsed[item["code"]] = item
        except Exception as e:
            warnings.append(f"BaoStock 指数备源失败：{e}")

    indices: list[dict] = []
    for code, name, market in _TARGETS:
        got = parsed.get(code)
        if got:
            indices.append({"code": code, "name": name, "market": market,
                            "price": got["price"], "pct_change": got["pct_change"],
                            "source": got.get("source", "sina-hq")})
        else:
            warnings.append(f"指数 {name}（{code}）无数据")
    # @125 指数估值带：乐咕乐股宽基 PE 历史分位（线程沙盒限时，尽力而为）
    valuations, val_warns = _fetch_valuation_bounded()
    warnings.extend(val_warns)
    return indices, valuations, warnings


# @125 估值带目标：(乐咕乐股 symbol, 展示代码)——与 _TARGETS 解耦，宽基指数专用
_VALUATION_TARGETS = [
    ("沪深300", "000300"),
    ("中证500", "000905"),
    ("上证50", "000016"),
    ("创业板50", "399673"),
    ("中证1000", "000852"),
]


def _fetch_valuation() -> tuple[list[dict], list[str]]:
    """拉取宽基指数 PE 历史分位（乐咕乐股 stock_index_pe_lg，静态市盈率口径）。

    逐个指数拉取：失败只跳过该指数；全失败返回空列表。分位 = 当前 PE 在历史序列中的百分位（越低越便宜）。
    """
    out: list[dict] = []
    warns: list[str] = []
    try:
        import akshare as ak
    except Exception as e:
        return out, [f"指数估值源不可用（akshare 缺失）：{e}"]
    for name, code in _VALUATION_TARGETS:
        try:
            df = ak.stock_index_pe_lg(symbol=name)
            if df is None or df.empty or "静态市盈率" not in df.columns:
                warns.append(f"指数估值 {name} 返回空/缺列，跳过")
                continue
            s = pd.to_numeric(df["静态市盈率"], errors="coerce").dropna()
            if s.empty:
                warns.append(f"指数估值 {name} 无有效 PE，跳过")
                continue
            cur = float(s.iloc[-1])
            pct = float((s <= cur).sum() / len(s) * 100)
            dstr = None
            if "日期" in df.columns:
                dstr = str(df["日期"].iloc[-1])[:10]
            out.append({"name": name, "code": code, "pe": round(cur, 2),
                        "pe_pct": round(pct, 1), "date": dstr})
        except Exception as e:
            warns.append(f"指数估值 {name} 拉取失败：{str(e)[:120]}")
    return out, warns


def _fetch_valuation_bounded(timeout: float = 60.0) -> tuple[list[dict], list[str]]:
    """线程沙盒：限时拉估值（akshare 内部请求无超时，须套时限）；超时弃置线程并告警。"""
    box: dict = {}
    t = threading.Thread(target=lambda: box.setdefault("v", _fetch_valuation()), daemon=True)
    t.start()
    t.join(timeout=timeout)
    if t.is_alive():
        return [], [f"指数估值拉取超时（{timeout:.0f}s），本轮跳过估值带"]
    return box.get("v", ([], []))
