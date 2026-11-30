#!/usr/bin/env python3
# 巩固：把高频（hits 达标）且足够老的 active 记忆沉淀到 cold/（只降级不删除）。
# 用法：python3 consolidate.py <DIR> [--min-hits 3] [--min-age-days 7]
import json
import shutil
import sys
import time
from pathlib import Path


def age_days(created):
    try:
        return (time.time() - time.mktime(time.strptime(created[:10], "%Y-%m-%d"))) / 86400
    except Exception:
        return 0


def main():
    args = sys.argv[1:]
    if not args:
        print("用法: consolidate.py <DIR> [--min-hits 3] [--min-age-days 7]")
        sys.exit(1)
    data_dir = Path(args[0]).expanduser()
    min_hits = 3
    min_age = 7
    if "--min-hits" in args:
        min_hits = int(args[args.index("--min-hits") + 1])
    if "--min-age-days" in args:
        min_age = int(args[args.index("--min-age-days") + 1])

    warm_dir = data_dir / "warm"
    cold_dir = data_dir / "cold"
    cold_dir.mkdir(parents=True, exist_ok=True)
    moved = 0
    for p in warm_dir.glob("*.json") if warm_dir.is_dir() else []:
        try:
            item = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if item.get("status") != "active":
            continue
        if (item.get("hits", 0) or 0) < min_hits or age_days(item.get("created", "")) < min_age:
            continue
        # 备份 + 沉淀到 cold（status → archived，保留 text 与索引）
        bak = p.with_name(p.name + ".bak-" + time.strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(p, bak)
        item["status"] = "archived"
        item["consolidated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        item["updated"] = item["consolidated_at"]
        dst = cold_dir / p.name
        dst.write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        p.unlink()
        moved += 1
        print(f"巩固 {item.get('id')} → cold/（hits={item.get('hits')}, 备份 {bak.name}）")
    if moved == 0:
        print("无满足条件的高频记忆（可调 --min-hits / --min-age-days）")


if __name__ == "__main__":
    main()
