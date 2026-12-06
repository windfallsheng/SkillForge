---
name: memory-recap
description: 记忆回顾（memory-recap）会话交接技能：会话结束时把「主要思想 / 意图 / 重要提示词 / 下一步」提炼成一份极简交接快照 HANDOFF.md 落盘，下会话开头读它继续工作，并把可复用提示词分发到锦囊（prompt-pouch）、关键决策分发到决策日志（decision-log）。当用户说「交接 / 回顾 / 整理一下 / 接着上次的 / 上次做到哪了」或会话收尾 / 开始时使用。
allowed-tools: Read, Write, Bash, Grep, Glob
disable-model-invocation: false
---

# memory-recap（记忆回顾）

会话收尾 + 分发中枢：会话结束时把「思想 + 意图 + 提示词 + 下一步」提炼成交接快照落盘，下会话读它继续；同时把该沉淀的**分发**给兄弟 skill。设计文档见 [docs/designs/memory-recap.md](../docs/designs/memory-recap.md)。

## 核心原则（先记住这条）

**Compaction is not memory。** 上下文压缩是被动、有损的交接；记忆回顾是主动的、克制的「留一个下会话必读的锚点」。它不做记忆系统，只做交接快照。

## 设计边界（提取 ≠ 全量存）

- **只提取，不全量存**：图片 / 文件 / 代码 / 工具输出由宿主保存；本技能只存「提炼后的结论 + 指针」，需要细节回宿主工作区 / 历史找。
- **旁路轻量**：交接是「顺手记一笔」，不插入对话主线，不打断用户正常对话。
- **分发不复制**：关键决策「引用」decision-log、重要提示词「引用」prompt-pouch，不在 recap 里重复存全文。

## 数据架构（单一真相快照）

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

### slug 命名规则（归档文件名用）

中文主题 → 转拼音或英文，小写、词间短横线、去虚词（的/和/与/是），≤ 4 词；无法转译时用 `session-YYYYMMDD`。例：`产品介绍` → `product-intro`、`图文混排版式升级` → `image-text-layout`。

### 完整示例（HANDOFF.md 填好的样子）

```markdown
# 交接快照（2026-12-05）

## 这次在做什么
给 magic-deck 新增图文混排版式（profile/travel/gallery/feature）与图片占位类。

## 核心意图 / 目标
1. 把业内好的图文混排 UI 设计沉淀成可复用的版式模板。
2. 保持单文件离线交付、升级不覆盖用户模板。

## 关键决策
- 图片用纯 CSS 占位类 .ph-*，真实图换 <img>（已记入 decision-log：image-placeholder-css）。

## 重要提示词 / 约束
- 「图文混排要覆盖人物/风景/产品/抽象四类题材」（建议存入锦囊 prompt-pouch）。

## 下一步 / 待办
- [ ] 继续扩展分屏对比、全屏沉浸、金句引用等版式
- [ ] 图表补齐雷达图 / 桑基图 / 甘特图
```

## 工作流

### 写（会话收尾）
1. 用户说「交接 / 回顾 / 整理一下」或 SessionEnd 钩子触发。
2. 若存在旧 `HANDOFF.md`，先归档到 `history/YYYY-MM-DD-<slug>.md`（slug 见上「slug 命名规则」）。
3. 按五节结构提炼当前会话，写新 `HANDOFF.md`（`mkdir -p` 建目录，UTF-8 落盘；首次交接目录不存在会自动建，无需手动初始化）。
4. 判断分发：可复用提示词 → 建议进 prompt-pouch（锦囊）；关键决策 → 建议进 decision-log（决策日志）；用户未装锦囊 → 引导安装并说明用法。

### 读（会话开始）
1. 用户说「接着上次的 / 上次做到哪了」或 SessionStart 触发。
2. 读 `HANDOFF.md` 注入上下文继续工作；`history/` 默认不读。

### 兜底
会话开始若发现 `HANDOFF.md` 存在但用户没提「接着上次」，轻提示一句「上次有未交接的内容，说『接着上次的』继续」，不打断、不追问。

## 触发时机

| 时机 | 触发词 / 钩子 | 动作 |
|:---|:---|:---|
| 会话收尾 | 「交接 / 回顾 / 整理」/ SessionEnd | 写 HANDOFF.md + 分发 |
| 会话开始 | 「接着上次的」/ SessionStart | 读 HANDOFF.md |
| 兜底提示 | 发现 HANDOFF.md 存在 | 轻提示可继续 |

## 与兄弟 skill 联动

- **prompt-pouch（锦囊）**：发现「可复用提示词 / 约束」→ 建议存入锦囊；未装锦囊 → 引导安装并说明用法。
- **decision-log（决策日志）**：发现「关键决策」→ 建议记入 decision-log（四元组：结论 / 取舍 / 被否方案 / 适用与失效条件），recap 只留引用指针。

## ⚙️ 配置与自定义

执行前先 `Read` 同目录 `user-config.md`：`DIR`（落盘目录）以它为准。升级技能时 user-config.md 不会被覆盖，`DIR` 下的 HANDOFF.md 与 history/ 也**永不覆盖**。

## 规则速览

- **只做交接快照，不做记忆系统**：无 priority / status / episode / 淘汰。
- **五节缺一不可**：这次在做什么 / 核心意图 / 关键决策 / 重要提示词 / 下一步。
- **分发不复制**：决策引用 decision-log，提示词引用 prompt-pouch，recap 只存指针。
- **旧快照先归档再写新**：写新 HANDOFF.md 前，旧的先进 history/。
- **需要 LLM 提炼，但不写脚本**：由宿主 Agent 按本文件规则提炼落盘。
