#!/usr/bin/env python3
# 检索：关键词/tag 匹配 + 评分（importance × 时间衰减 × 访问加成）。
# 用法：python3 retrieve.py <DIR> <query> [--limit N] [--refresh]
#   --refresh：命中即刷新 hits / last_hit（「检索即复习」，借 memagent-local）
import json
import math
import sys
import time
from pathlib import Path


def now_ts():
    return time.time()


def score(item, query):
    q = query.lower()
    hay = (item.get("text", "") + " " + " ".join(item.get("tags", []))).lower()
    if not any(tok in hay for tok in q.split()):
        return None
    imp = (item.get("importance", 3) or 3) / 5.0
    created = item.get("created", "") or ""
    try:
        age_days = (now_ts() - time.mktime(time.strptime(created[:10], "%Y-%m-%d"))) / 86400
    except Exception:
        age_days = 0
    decay = math.exp(-0.01 * max(age_days, 0))
    access = 1 + (item.get("hits", 0) or 0) * 0.15
    return imp * decay * access


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        print("用法: retrieve.py <DIR> <query> [--limit N] [--refresh]")
        sys.exit(1)
    data_dir = Path(args[0]).expanduser()
    query = args[1]
    limit = 10
    refresh = "--refresh" in args
    if "--limit" in args:
        limit = int(args[args.index("--limit") + 1])

    results = []
    for sub in ("warm", "cold"):
        d = data_dir / sub
        if not d.is_dir():
            continue
        for p in d.glob("*.json"):
            try:
                item = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            s = score(item, query)
            if s is not None:
                results.append((s, sub, p, item))

    results.sort(key=lambda x: -x[0])
    top = results[:limit]
    if not top:
        print("无匹配记忆")
        return
    for s, sub, p, item in top:
        print(f"[{s:.2f}] ({sub}/{p.name}) {item.get('source')}/{item.get('status')} ★{item.get('importance')} {item.get('text', '')}")
        if refresh:
            item["hits"] = (item.get("hits", 0) or 0) + 1
            item["last_hit"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            p.write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
