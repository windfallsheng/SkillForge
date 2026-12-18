# -*- coding: utf-8 -*-
"""IP 归属地：ip2region 离线库（整库进内存，微秒级查询，不出网）

- 数据文件：data/ip2region.xdb（Apache-2.0，约 11MB），登录位置提示的城市级精度足够
- 查询器依赖：py-ip2region（官方 binding，requirements.txt 已声明）
- 数据缺失/查询失败一律返回 None——调用方优雅降级为只显示 IP，绝不因定位拖垮登录
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
XDB_PATH = ROOT / "data" / "ip2region.xdb"

_searcher = None
_searcher_failed = False


def _load() -> None:
    global _searcher, _searcher_failed
    if _searcher is not None or _searcher_failed:
        return
    if not XDB_PATH.exists():
        _searcher_failed = True  # 缺数据：记住失败，不再反复尝试
        return
    try:
        import ip2region.util as util
        from ip2region.searcher import Searcher

        header = util.load_header_from_file(str(XDB_PATH))
        version = util.version_from_header(header)
        content = util.load_content_from_file(str(XDB_PATH))
        _searcher = Searcher(version, None, None, content)
    except Exception:
        _searcher_failed = True


def ip_region(ip: str | None) -> str | None:
    """IP → 「省 市」短串（国外只到国家；内网/失败/缺库返回 None）。"""
    if not ip:
        return None
    _load()
    if _searcher is None:
        return None
    try:
        parts = _searcher.search(ip.strip()).split("|")
    except Exception:
        return None
    if len(parts) < 5:
        return None
    country, region, prov, city = parts[0], parts[1], parts[2], parts[3]

    def keep(s: str) -> str:
        return s if s and s != "0" and s != "内网IP" else ""

    prov, city = keep(prov), keep(city)
    if country and country not in ("0", "中国"):
        return country  # 国外只到国家
    if not prov and not city:
        return None  # 内网/保留段：不展示「内网IP」字样
    if prov and city and city.startswith(prov):
        return prov  # 直辖市：北京|北京市 → 北京
    if prov and city:
        return f"{prov} {city}"
    return prov or city or None
