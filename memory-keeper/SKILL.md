---
name: memory-keeper
description: 记忆保管（memory-keeper）Markdown 记忆技能：把用户的关键约束、偏好、决策与事实沉淀到本地 MEMORY.md（纯脚本、零 LLM 依赖），按 status 注入、priority 淘汰、遗忘只降级不删除。当用户说「记住 / 别忘了 / 我的偏好 / 查一下之前记的 / 打开记忆 / 看记忆」或询问记忆保管用法时使用。
allowed-tools: Read, Write, Bash, Grep, Glob
disable-model-invocation: false
---

# memory-keeper（记忆保管）· v1 Markdown 版

本地记忆技能：把「这条该不该长期记住」从被动摘要（compaction）里拆出来，做成可写入、可读取、可淘汰的独立维护动作。**v1 纯 Markdown + 纯脚本，零 LLM 依赖。**

## 核心原则（先记住这条）

**Compaction is not memory。** 上下文压缩是被动、有损的工作交接；记忆管理是主动的写入、读取、淘汰。本技能只做后者——跨会话关键事实沉淀到本地文件，不与宿主压缩打架。

## 设计边界（记忆 ≠ 原始副本）

- **只提取，不全量存**：图片 / 文件 / 代码 / 工具输出等原始内容由宿主保存；本技能只存「提炼后的结论」+「轻量轨迹（episode）」+「指针」，需要细节时回宿主工作区 / 历史找。
- **旁路轻量**：记忆维护是「顺手记一笔」，不插入对话主线——被动触发（用户说「记住」才 write）、克制注入（只注入 active，且有淘汰阈值兜底），不打断用户正常对话。

## 三个文件（v1 单一真相源）

数据目录 `DIR`（见 user-config.md，默认 `~/.skill-forge/memory`）下三个 Markdown 文件：

| 文件 | 用途 | 写入方式 |
|:---|:---|:---|
| `MEMORY.md` | 所有记忆条目的唯一真相源，按节（## 关键约束 / ## 偏好 / ## 事实…）存放 | `mem.py write` / `evict` |
| `episodes.md` | 每轮追加一条会话轨迹（日期 + 时间 + 一句话） | `mem.py episode` |
| `hot-changelog.md` | MEMORY.md 的 add / update / evict 变更记录（带时间戳） | 脚本自动追加 |

## 条目格式

MEMORY.md 中每条记忆一行，格式固定：

```
- [status|p优先级|last-ref] 内容
```

- `status` ∈ `active` / `archived` / `pending` / `superseded`
- `p优先级`：`p1`–`p5`，`p5` 最高
- `last-ref`：最近引用日期，形如 `2026-11-29`
- 完整细则见 `resources/memory-rules.md`

## 读取尊重 status（关键）

**只注入 `active` 条目**；`pending` / `archived` / `superseded` 不主动注入：

- `active`：生效中，每次会话注入。
- `pending`：候选，未确认，不注入。
- `archived`：淘汰降级，不注入，保留原文。
- `superseded`：被新条目取代（不删），不注入。

**硬规则**：遗忘 / 淘汰 / 取代只改 `status` 降级，**绝不删除原文**。

## 工作流（每轮）

1. **读 + 刷引用时间**：`python3 scripts/mem.py read --touch --dir <DIR>`，拿到 active 条目注入上下文，并把它们的 `last-ref` 刷成今天。
2. **追加 episode**：`python3 scripts/mem.py episode --dir <DIR> --text "一句话"`。
3. **写入记忆**（用户说「记住 XX」）：`python3 scripts/mem.py write --dir <DIR> --section 偏好 --text "…" [--priority 5] [--status active]`。
4. **淘汰**（超阈值时）：`python3 scripts/mem.py evict --dir <DIR>`，把低 priority + 最老 last-ref 的 active 降级为 archived，并写 changelog。

## ⚙️ 配置与自定义

执行前先 `Read` 同目录 `user-config.md`：`DIR`（落盘目录）、`PORT`（查看器端口）以它为准。升级技能时 user-config.md 不会被覆盖。当前 `CONFIG_VERSION` 见该文件。

## v2 路线图（本次不做）

LLM 相关性检索、重构提案、冲突检测、HTML 只读视图。旧 JSON 版素材（viewer / retrieve / consolidate / forget / serve）保留待 v2 复用。

## 规则速览

- **只注入 active**：pending / archived / superseded 一律不主动注入。
- **遗忘只降级不删除**：淘汰只改 status，绝不删原文。
- **纯脚本零 LLM**：脚本只做确定性文本操作。
- **每轮两件事**：`read --touch` + `episode` 追加。
- 字段 / 状态值改动须 grep 全仓核对旧词零残留（旧版状态词已统一为 `superseded`）。
