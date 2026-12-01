# memory-recap（记忆回顾）· 设计文档

> 本文件是 `memory-recap` skill 的独立设计文档，记录它的定位、理念、架构与升级方案，供人阅读与维护。
> 实现入口见 `../memory-recap/SKILL.md`（本目录相对 SkillForge 根）。

## 1. 定位（一句话）

**会话收尾 + 分发中枢**：会话结束时，把「主要思想 / 意图 / 重要提示词 / 下一步」提炼成一份极简交接快照落盘；下个会话开头读它继续工作；同时把值得沉淀的内容**分发**给兄弟 skill（可复用提示词 → prompt-pouch，关键决策 → decision-log）。

## 2. 为什么不是「记忆系统」（从 memory-keeper 转向的决策）

前身 `memory-keeper` 想做一套「跨会话事实记忆系统」：status 四态（active/archived/pending/superseded）、priority 淘汰、episode 轨迹、hot-changelog、scope 隔离。方向被否，理由是**做一套记忆系统不划算**——那套复杂度是「记忆」，但用户真正需要的是「接得上话」。

对比结论：

| 维度 | memory-keeper（旧，已否） | memory-recap（新） |
|:---|:---|:---|
| 目标 | 长期事实记忆，可淘汰可检索 | 会话交接快照，下会话接得上 |
| 形态 | 多文件 + 脚本 + 状态机 | 单快照 HANDOFF.md + 历史归档 |
| 复杂度 | 脚本（mem.py）+ status + priority | 纯 Markdown，规则驱动，无脚本 |
| 提取 | 手工写，零 LLM | 宿主 Agent 提炼（必须 LLM） |
| 存储 | 主动长期保留 | 一次性快照，历史归档默认不读 |
| 联动 | 无 | 分发到 prompt-pouch / decision-log |

核心洞察：**Compaction is not memory**，但「记忆回顾」也不等于「记忆系统」。它只做一件小事——把当前会话的「思想 + 意图 + 提示词 + 下一步」留一个明确的、下会话必读的锚点。

## 3. 设计理念

1. **只提取，不全量存**：图片 / 文件 / 代码 / 工具输出由宿主保存；recap 只存「提炼后的结论 + 指针」，需要细节回宿主工作区找。
2. **旁路轻量**：交接是「顺手记一笔」，不插入对话主线，不打断用户正常对话。
3. **单一真相快照**：`HANDOFF.md` 永远是「当前交接快照」；历史进 `history/` 归档，默认不读、不维护。
4. **分发不复制**：关键决策「引用」decision-log、重要提示词「引用」prompt-pouch，不在 recap 里重复存内容——只存指针 + 建议动作。
5. **需要 LLM，但不自己写脚本**：「提取主要思想」必须靠 LLM，由宿主 Agent 执行；skill 只提供「提取规则 + 落盘格式」。

## 4. 数据架构

数据目录 `DIR`（见 user-config.md，默认 `~/.skill-forge/recap`）：

```
recap/
├── HANDOFF.md              # 当前交接快照（下会话必读）
└── history/                # 历史归档（默认不读）
    └── YYYY-MM-DD-<slug>.md  # 每次新交接前，旧 HANDOFF.md 先归档进来
```

### HANDOFF.md 五节（固定结构）

```markdown
# 交接快照（YYYY-MM-DD）

## 这次在做什么
一句话描述当前任务。

## 核心意图 / 目标
用户想达成的目标，1–3 条。

## 关键决策
引用 decision-log（只写「已记入 decision-log 的主题/slug」，不重复存结论）。

## 重要提示词 / 约束
引用 prompt-pouch（只写「建议存入锦囊的提示词/约束」，不重复存全文）。

## 下一步 / 待办
下一会话要做的事，勾选式列表。
```

## 5. 工作流

### 写（会话收尾）
1. 用户说「交接 / 回顾 / 整理一下」或 SessionEnd 钩子触发。
2. 若存在旧 `HANDOFF.md`，先归档到 `history/YYYY-MM-DD-<slug>.md`。
3. 按五节结构提炼当前会话，写新 `HANDOFF.md`。
4. 判断分发：可复用提示词 → 建议进 prompt-pouch（没装则引导安装）；关键决策 → 建议进 decision-log。

### 读（会话开始）
1. 用户说「接着上次的」或 SessionStart 触发。
2. 读 `HANDOFF.md`，注入上下文继续工作。

### 兜底
会话开始若发现 `HANDOFF.md` 存在但用户没提「接着上次」，轻提示一句「上次有未交接的内容，说『接着上次的』继续」。

## 6. 触发时机

| 时机 | 触发词 / 钩子 | 动作 |
|:---|:---|:---|
| 会话收尾 | 「交接 / 回顾 / 整理」/ SessionEnd | 写 HANDOFF.md + 分发 |
| 会话开始 | 「接着上次的」/ SessionStart | 读 HANDOFF.md |
| 兜底提示 | 发现 HANDOFF.md 存在 | 轻提示可继续 |

## 7. 与兄弟 skill 的联动

- **prompt-pouch（锦囊）**：recap 发现「可复用提示词 / 约束」→ 建议用户存入锦囊；用户未装锦囊 → 引导安装并说明用法。
- **decision-log（决策日志）**：recap 发现「关键决策」→ 建议记入 decision-log（四元组），recap 只留引用指针。
- 联动原则：**recap 分发、不复制**——内容进兄弟 skill 的真相源，recap 只存指针。

## 8. 升级保护

- 用户数据在 `~/.skill-forge/recap/`（`DIR`），skill 升级只更新 SKILL.md / resources / 本设计文档，**永不覆盖 DIR 下的 HANDOFF.md 与 history/**。
- user-config.md 不会被覆盖；官方配置更新另存 `user-config.upstream.md` 对照。

## 9. v1 边界与后续路线

**v1 不做**：HTML 只读视图、LLM 相关性检索、重构提案、冲突检测、跨会话记忆检索、priority/status 淘汰。

**后续可考虑**：交接快照的检索视图、多会话趋势聚合。
