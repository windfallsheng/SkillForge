#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""memory-keeper v1 纯脚本记忆工具（零 LLM 依赖）。

子命令：
  init     初始化数据目录（MEMORY.md + episodes.md + hot-changelog.md）
  read     读取 MEMORY.md（默认只读 active；--all 全部；--touch 刷新 last-ref）
  write    写入/更新一条条目（同文去重 → 刷新 last-ref）
  evict    priority 淘汰：低优先级 + 最老 last-ref 的 active 降级为 archived
  episode  追加一条 episode 到 episodes.md

条目格式：`- [status|p优先级|last-ref] 内容`
  status   ∈ active / archived / pending / superseded
  p优先级   p1–p5（p5 最高）
  last-ref  YYYY-MM-DD
"""
import argparse
import datetime
import os
import re
import sys

ENTRY_RE = re.compile(r'^-\s+\[(\w+)\|p([1-5])\|(\d{4}-\d{2}-\d{2})\]\s+(.*)$')
SECTION_RE = re.compile(r'^##\s+(.+)$')
VALID_STATUS = {'active', 'archived', 'pending', 'superseded'}

DEFAULT_DIR = '~/.skill-forge/memory'
DEFAULT_MAX_ACTIVE = 40
DEFAULT_MAX_SIZE_KB = 50


def today():
    return datetime.date.today().isoformat()


def now():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M')


class Entry:
    def __init__(self, status, priority, last_ref, text):
        self.status = status
        self.priority = priority  # int 1..5
        self.last_ref = last_ref
        self.text = text

    def line(self):
        return f"- [{self.status}|p{self.priority}|{self.last_ref}] {self.text}"


def parse_file(path):
    """解析 MEMORY.md → (preamble, sections)。

    preamble: 首个 `## ` 之前的原始行（标题/说明/空行）。
    sections: 有序 {节名: [('entry', Entry) | ('raw', str)]}，保留条目顺序。
    """
    if not os.path.exists(path):
        return [], {}
    with open(path, 'r', encoding='utf-8') as f:
        lines = f.read().splitlines()

    preamble = []
    sections = {}
    cur = None
    for ln in lines:
        m = SECTION_RE.match(ln)
        if m:
            cur = m.group(1).strip()
            sections[cur] = []
            continue
        if cur is None:
            preamble.append(ln)
            continue
        if ln.strip() == '':
            continue  # 节内空行不保留，由 render 统一管理
        em = ENTRY_RE.match(ln)
        if em:
            status, prio, last_ref, text = em.group(1), int(em.group(2)), em.group(3), em.group(4)
            sections[cur].append(('entry', Entry(status, prio, last_ref, text)))
        else:
            sections[cur].append(('raw', ln))
    return preamble, sections


def render(preamble, sections):
    out = list(preamble)
    for title, items in sections.items():
        if out and out[-1] != '':
            out.append('')  # 节前空行
        out.append(f"## {title}")
        for kind, val in items:
            if kind == 'entry':
                out.append(val.line())
            else:
                out.append(val)
    while out and out[-1] == '':
        out.pop()
    return "\n".join(out) + "\n"


def write_file(path, text):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def get_dir(args_dir):
    return os.path.expanduser(args_dir) if args_dir else os.path.expanduser(DEFAULT_DIR)


def changelog_path(d):
    return os.path.join(d, 'hot-changelog.md')


def append_changelog(d, op, section, entry):
    path = changelog_path(d)
    line = f"- {now()} [{op}] {section} | {entry.line()}"
    with open(path, 'a', encoding='utf-8') as f:
        f.write(line + "\n")


def all_entries(sections):
    for title, items in sections.items():
        for kind, val in items:
            if kind == 'entry':
                yield title, val


def cmd_init(d):
    os.makedirs(d, exist_ok=True)
    mem = os.path.join(d, 'MEMORY.md')
    if not os.path.exists(mem):
        skeleton = (
            "# MEMORY.md — memory-keeper v1 单一真相源\n"
            "\n"
            "> 条目格式：`- [status|p优先级|last-ref] 内容`；status ∈ active/archived/pending/superseded；p5 最高；last-ref = 最近引用日期（YYYY-MM-DD）。\n"
            "\n"
            "## 关键约束\n"
            "\n"
            "## 偏好\n"
            "\n"
            "## 事实\n"
        )
        write_file(mem, skeleton)
    ep = os.path.join(d, 'episodes.md')
    if not os.path.exists(ep):
        write_file(ep, "# Episodes — memory-keeper 会话轨迹\n")
    cl = changelog_path(d)
    if not os.path.exists(cl):
        write_file(cl, "# hot-changelog — MEMORY.md 变更记录\n")
    print(f"已初始化数据目录：{d}")


def cmd_read(d, show_all, touch):
    mem = os.path.join(d, 'MEMORY.md')
    if not os.path.exists(mem):
        print(f"（数据目录未初始化：{d}，请先 `mem.py init`）", file=sys.stderr)
        return
    preamble, sections = parse_file(mem)
    changed = []
    for title, items in sections.items():
        shown = False
        for kind, val in items:
            if kind != 'entry':
                continue
            if show_all or val.status == 'active':
                if not shown:
                    print(f"## {title}")
                    shown = True
                if show_all:
                    print(f"- [{val.status}|p{val.priority}|{val.last_ref}] {val.text}")
                else:
                    print(f"- {val.text}")
                if touch and val.status == 'active':
                    val.last_ref = today()
                    changed.append((title, val))
    if touch and changed:
        write_file(mem, render(preamble, sections))
        for title, val in changed:
            append_changelog(d, 'update', title, val)
        print(f"\n（已刷新 {len(changed)} 条 active 的 last-ref）", file=sys.stderr)


def cmd_write(d, section, text, status, priority):
    mem = os.path.join(d, 'MEMORY.md')
    if not os.path.exists(mem):
        cmd_init(d)
    preamble, sections = parse_file(mem)
    if section not in sections:
        sections[section] = []
    items = sections[section]
    # 同文去重：text 完全一致视为同一条，只刷新 last-ref（并可选改 status/priority）
    for kind, val in items:
        if kind == 'entry' and val.text == text:
            val.last_ref = today()
            if status is not None:
                val.status = status
            if priority is not None:
                val.priority = priority
            write_file(mem, render(preamble, sections))
            append_changelog(d, 'update', section, val)
            print(f"已更新：{val.line()}")
            return
    e = Entry(status if status is not None else 'active',
              priority if priority is not None else 3,
              today(), text)
    items.append(('entry', e))
    write_file(mem, render(preamble, sections))
    append_changelog(d, 'add', section, e)
    print(f"已写入：{e.line()}")


def cmd_evict(d, max_active, max_size_kb):
    mem = os.path.join(d, 'MEMORY.md')
    if not os.path.exists(mem):
        print(f"（数据目录未初始化：{d}）", file=sys.stderr)
        return
    preamble, sections = parse_file(mem)
    actives = [(t, v) for t, v in all_entries(sections) if v.status == 'active']
    size_kb = os.path.getsize(mem) / 1024
    if len(actives) <= max_active and size_kb <= max_size_kb:
        print(f"无需淘汰：active {len(actives)} 条 / 文件 {size_kb:.1f} KB")
        return
    # 排序：低 priority 优先，其次最老 last-ref 优先
    actives.sort(key=lambda tv: (tv[1].priority, tv[1].last_ref))
    excess = len(actives) - max_active
    n = max(1, excess)
    n = min(n, len(actives))
    downgraded = actives[:n]
    for _, val in downgraded:
        val.status = 'archived'
    write_file(mem, render(preamble, sections))
    for title, val in downgraded:
        append_changelog(d, 'evict', title, val)
        print(f"已降级：## {title} → {val.line()}")
    print(f"共降级 {n} 条 active → archived")


def cmd_episode(d, text):
    ep = os.path.join(d, 'episodes.md')
    if not os.path.exists(ep):
        write_file(ep, "# Episodes — memory-keeper 会话轨迹\n")
    line = f"- {now()} {text}"
    with open(ep, 'a', encoding='utf-8') as f:
        f.write(line + "\n")
    print(f"已追加 episode：{line}")


def main():
    p = argparse.ArgumentParser(description='memory-keeper v1 纯脚本记忆工具')
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument('--dir', default=None, help=f'数据目录（默认 {DEFAULT_DIR}）')
    sub = p.add_subparsers(dest='cmd', required=True)

    sub.add_parser('init', parents=[common], help='初始化数据目录')

    r = sub.add_parser('read', parents=[common], help='读取 MEMORY.md')
    r.add_argument('--all', action='store_true', help='显示全部状态（含 archived/pending/superseded）')
    r.add_argument('--touch', action='store_true', help='刷新 active 条目 last-ref 为今天')

    w = sub.add_parser('write', parents=[common], help='写入/更新一条条目')
    w.add_argument('--section', required=True, help='节名（如 偏好）')
    w.add_argument('--text', required=True, help='条目内容')
    w.add_argument('--status', choices=sorted(VALID_STATUS), default=None, help='状态（默认 active）')
    w.add_argument('--priority', type=int, choices=[1, 2, 3, 4, 5], default=None, help='优先级 p1–p5（默认 3）')

    e = sub.add_parser('evict', parents=[common], help='priority 淘汰')
    e.add_argument('--max-active', type=int, default=DEFAULT_MAX_ACTIVE, help=f'active 上限（默认 {DEFAULT_MAX_ACTIVE}）')
    e.add_argument('--max-size-kb', type=int, default=DEFAULT_MAX_SIZE_KB, help=f'文件大小上限 KB（默认 {DEFAULT_MAX_SIZE_KB}）')

    ep = sub.add_parser('episode', parents=[common], help='追加 episode')
    ep.add_argument('--text', required=True, help='一句话轨迹')

    args = p.parse_args()
    d = get_dir(args.dir)

    if args.cmd == 'init':
        cmd_init(d)
    elif args.cmd == 'read':
        cmd_read(d, args.all, args.touch)
    elif args.cmd == 'write':
        cmd_write(d, args.section, args.text, args.status, args.priority)
    elif args.cmd == 'evict':
        cmd_evict(d, args.max_active, args.max_size_kb)
    elif args.cmd == 'episode':
        cmd_episode(d, args.text)


if __name__ == '__main__':
    main()
