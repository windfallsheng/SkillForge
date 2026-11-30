#!/usr/bin/env python3
# 遗忘降级：只降级 status、绝不删文件（「遗忘只降级不删除」硬规则的可执行落点）。
# 用法：python3 forget.py <DIR> <id> [--status archived|deprecated] [--reason 原因]
import json
import shutil
import sys
import time
from pathlib import Path


def find(data_dir, mem_id):
    for sub in ("warm", "cold"):
        d = data_dir / sub
        if not d.is_dir():
            continue
        for p in d.glob("*.json"):
            try:
                item = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            if item.get("id") == mem_id:
                return p, item
    return None, None


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        print("用法: forget.py <DIR> <id> [--status archived|deprecated] [--reason 原因]")
        sys.exit(1)
    data_dir = Path(args[0]).expanduser()
    mem_id = args[1]
    status = "archived"
    reason = ""
    if "--status" in args:
        status = args[args.index("--status") + 1]
    if "--reason" in args:
        reason = args[args.index("--reason") + 1]
    if status not in ("archived", "deprecated"):
        print("status 只能是 archived 或 deprecated"); sys.exit(1)

    p, item = find(data_dir, mem_id)
    if p is None:
        print(f"未找到记忆 {mem_id}")
        sys.exit(1)

    # 写前备份（滚动：同名 .bak-* 只留最近 3 份）
    bak = p.with_name(p.name + ".bak-" + time.strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(p, bak)
    baks = sorted(p.parent.glob(p.name + ".bak-*"), key=lambda x: x.stat().st_mtime)
    for old in baks[:-3]:
        old.unlink(missing_ok=True)

    item["status"] = status
    item["updated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if reason:
        item["forget_reason"] = reason
    p.write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已降级 {mem_id} → {status}（原始内容保留，备份 {bak.name}）")


if __name__ == "__main__":
    main()
