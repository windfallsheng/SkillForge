# memory-keeper v1 记忆规则细则

本文件是「条目格式」与「状态机 / 淘汰规则」的单一真相源。改格式或状态语义必须同步改 SKILL.md、scripts/mem.py 与本文件，grep 全文核对旧词零残留。

## 一、目录与文件

```
<DIR>/
├── MEMORY.md          # 所有记忆条目（唯一真相源，按节存放）
├── episodes.md        # 会话轨迹（每轮追加一条）
└── hot-changelog.md   # MEMORY.md 的 add/update/evict 变更记录
```

## 二、条目格式

MEMORY.md 按节组织，节标题 `## 标题`（默认三节：关键约束 / 偏好 / 事实，可自定义）。每节下每条一行：

```
- [status|p优先级|last-ref] 内容
```

| 字段 | 取值 | 说明 |
|:---|:---|:---|
| `status` | `active` / `archived` / `pending` / `superseded` | 状态机见下 |
| `p优先级` | `p1`–`p5`（`p5` 最高） | 淘汰排序第一键 |
| `last-ref` | `YYYY-MM-DD` | 最近引用日期，淘汰排序第二键 |
| `内容` | 一句话 | 记忆结论本身 |

示例：

```
## 关键约束
- [active|p5|2026-11-29] 遗忘只降级不删除

## 偏好
- [active|p4|2026-11-29] 用户偏好长期价值投资
```

## 三、状态机（四种 status）

```
pending ──确认──▶ active ──淘汰降级──▶ archived（保留，可唤醒回 active）
   │                 │
   │                 └──被新条目取代──▶ superseded（保留，不删）
   └──淘汰降级──▶ archived
```

- `active`：生效中，每次会话注入。
- `pending`：候选，未确认，不主动注入。
- `archived`：淘汰降级，不主动注入，原文保留。
- `superseded`：被更新的记忆取代（冲突不删旧，标此态并保留时间线）。

**硬规则**：任何「遗忘 / 淘汰 / 取代」都只改 `status`，**绝不删行、绝不删原文**。

## 四、读取尊重 status

`mem.py read` 默认只输出 `active` 条目；`--all` 才输出全部状态。pending / archived / superseded 不注入上下文。

## 五、priority 淘汰规则

`mem.py evict` 触发条件（任一）：active 条目数 > `max_active`（默认 40），或 MEMORY.md 文件大小 > `max_size_kb`（默认 50KB）。

淘汰动作：把 active 条目按 **(priority 升序, last-ref 升序)** 排序——即「最低优先级 + 最久未引用」排最前——从前往后降级为 `archived`，直到 active 数回到阈值内，并逐条写 hot-changelog.md。**只降级不删除。**

参数默认值以 `config.schema.json` 为准。

## 六、episode 与 changelog

- `episodes.md`：追加式，每轮一条 `- YYYY-MM-DD HH:MM 一句话`。
- `hot-changelog.md`：追加式，每条 `- <时间戳> [add|update|evict] 节名 | 条目行`，记录 MEMORY.md 的每次变更。

## 七、纯脚本零 LLM

`scripts/mem.py` 只做确定性文本操作（解析 / 渲染 / 追加），不调用任何 LLM。优先级、status、节名、内容均由调用方（技能 / 用户）以参数传入。
