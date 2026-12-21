---
name: memory-recap
description: 记忆回顾（memory-recap）会话交接技能：会话结束时把「一句话现状 / 思路转变 / 关键事件 / 产物指针 / 下一步」提炼成一份极简记忆回顾 HANDOFF.md（附 HANDOFF.html 观感版）落盘，下会话开头读它继续工作，并把可复用提示词分发到锦囊（prompt-pouch）、关键决策分发到决策日志（decision-log）。当用户说「记忆回顾：交接 / 接着上次的 / 加进快照 / 记住偏好」等带「记忆回顾」前缀的话术时使用。
artifact-template: resources/handoff-template.html
allowed-tools: Read, Write, Bash, Grep, Glob
disable-model-invocation: false
---

# memory-recap（记忆回顾）

会话收尾 + 分发中枢：把「现状 + 思路转变 + 关键事件 + 产物指针 + 下一步」提炼成一份快照落盘，下会话读它继续；把该沉淀的分发给兄弟 skill。

## 核心原则

**Compaction is not memory**——上下文压缩是被动、有损的交接；记忆回顾是主动、克制的「留一个下会话必读的锚点」。它不做记忆系统，只做记忆回顾。

**旁路轻量**：交接是「顺手记一笔」，不插入对话主线，不打断用户正常对话。

**分发不复制**：决策「引用」decision-log，提示词「引用」prompt-pouch，recap 只存指针。

## 设计边界（快照提取，提示词综合）

- **只提取，不全量存**：图片 / 文件 / 代码 / 工具输出由宿主保存；本技能只存「提炼后的结论 + 指针」。
- **两种动词，别混用**：HANDOFF 快照做「提取」（克制、只留锚点）；提示词提炼做「综合」（同一意图下多条发言必须归并重写成一条成品）——规则见 `resources/prompt-distill.md`。

## ❌ 明确不存什么

| 不存 | 存哪 |
|:---|:---|
| 代码 diff 全文 | git log / 宿主代码仓库 |
| 工具输出（curl / API / 命令行日志） | 宿主日志 |
| 客套话、「好的」「收到」 | — |
| 重复的尝试过程 | 只存最终结果 |
| 中间版本的代码 | 只存最终状态 → git log |
| 已过期的失败方案细节 | 只留一句教训 → decision-log |

**只存：做了什么事 + 结果 + 坑 + 下一步。**

## 资源索引（按阶段读，别一次全读）

| 阶段 | 读哪份 | 说明 |
|:---|:---|:---|
| 写快照 | `resources/handoff-schema.md` | frontmatter / 3 层结构 / 提炼约束 / 防漏防错 / 待办 / slug 命名 |
| 不确定结构长什么样 | `resources/handoff-sample.md` | 填好的样例快照，结构与 `recap-version` 迁移以它为准 |
| 判断触发、读快照、多份选择、扩展组合 | `resources/switching.md` | 全部话术与判定细则 |
| 分发提示词 / 决策 / 偏好 | `resources/distribution.md` | preferences.md 写入与跨技能联动 |
| 整理成提示词 | `resources/prompt-distill.md` | 归并 → 重写 → 自检（一条意图一条成品） |
| 只问用法 | `resources/usage-guide.md` | 原样输出，不建文件、不扫目录 |

## 写（会话收尾，三段式：预览 → 确认 → 落盘）

1. **触发**：用户说「记忆回顾：交接」「记忆回顾：总结」。
2. **提炼初稿 + 提 slug 与名字**：按 `resources/handoff-schema.md` 提炼（第 1 层受 `LAYER1_MAX`、每桶受 `BUCKET_MAX`；`REDACT: true` 时先脱敏），**先不落盘**：
   - **命名**：HTML 标题（H1）用 AI 提炼出的主题名（如「配置版本统一」）；用户给了名字就用用户的；都没有才用「记忆回顾」
   - **slug 是任务主键**：同一任务续做必须复用已有 slug 并 `vN+1`，**禁止新开 slug**；只有确实是新任务才新建
   - **多任务拆分**：一次会话若做了互不相干的几件事，先问用户「拆成 N 份快照，还是一份合并？」——确认后分别落盘（各用各的 slug），不擅自拆也不擅自合
   - **必写三处**：第 1 层「现在能否继续 / 继续需要你」两行、待办三态（`[ ]` / `[-]` / `[x]`）、末尾「本次忽略 N 条」清单
3. **用户确认**（`CONFIRM: false` 时跳过）：「OK / 落盘」→ 进入第 4 步；「改一下：xxx」→ 改后重给；「slug 用 xxx」→ 按指定 slug。
4. **落盘**：查 `DIR/<project>/` 下该 slug 已有最大 `vN`（有则 N+1）→ 建 `<project>/<slug>-v<N>/` → 写 `HANDOFF.md`（frontmatter 见 schema）→ `GEN_HTML: true` 时复制 `resources/handoff-template.html` 填充后写 `HANDOFF.html`，**必须把模板里的 `<meta name="recap-id">` 替换为新生成的 UUID v4**（`crypto.randomUUID()`），并写 `<meta name="md-hash" content="<sha256(HANDOFF.md) 前 12 位>">` → `INDEX: true` 时按 `resources/switching.md` 的索引规则更新 `DIR/INDEX.md`。旧平铺目录 `<slug>-<date>-vN/` 只读兼容，新写不再用。

   **project 派生（写死，不靠猜）**：`git rev-parse --show-toplevel` 的目录名 → 无 git 时取工作目录最后一段 → 转小写、非字母数字压成 `-`、去首尾 `-`（`SkillForge` → `skillforge`）→ 仍为空用 `workspace`。同一 workspace 一经确定就固定，不重算。

   **目录自包含**：本次所有文件都放进这个版本目录（截图 → `assets/`、导出 → `data/`），**不跨目录引用**（不写 `../`、不依赖绝对路径）；不同次产物之间没有关联，整个目录可独立移动或归档。
5. **判断分发**：按 `AUTO_DISTRIBUTE`（ask 询问 / never 只存指针 / always 直接写入）与 `resources/distribution.md` 执行。

## 读（会话开始）

用户说「记忆回顾：接着上次的」→ `INDEX: true` 且 `DIR/INDEX.md` 存在时，先读索引按项目 / 主题定位，再进对应目录读第 1 层；否则列 `DIR/` 下快照目录：只有 1 份直接读，≥2 份先列清单让用户选（规则见 `resources/switching.md`）。读过后把 frontmatter 的 `unread` 改成 `false`。过期判断按 `EXPIRE_DAYS`。

**过期自检**（读完第 1 层后必做）：拿「接下来做什么」逐条对照 `git log` 与产物文件 mtime，若某项看起来已完成，提示一句「其中 N 项看起来已完成（附证据），是否勾掉？」——只提示、不擅自改文件。

**无 git 时降级**：工作目录不是 git 仓库（或 git 不可用）→ 只比对产物文件 mtime；连 mtime 也取不到（文件不在本机、路径已失效）→ 明说「这一项无法判断，请你确认」，**不猜、不擅自勾选**。

**md↔html 一致性**：打开观感版或回炉前，把 `HANDOFF.html` 的 `<meta name="md-hash">` 与当前 `HANDOFF.md` 的 sha256 前 12 位比对；不一致（或缺该 meta，视为 v0）→ 提示「HTML 与 MD 不同步，建议按当前 MD 重新生成 HTML」，不静默打开旧页。

**兜底**：会话开始若 `DIR/` 下有 `unread: true` 的快照而用户没提，轻提示一句「有未交接的快照，说『记忆回顾：接着上次的』继续」，不打断、不追问。

## 手动编辑（随时可改）

用户说「加一条到快照：xxx」「把第 2 层删掉」「改一下一句话」→ 直接改对应目录的 HANDOFF.md，再同步 HANDOFF.html 并重算 `<meta name="md-hash">`。

## 触发规则（三要素同时满足才触发）

1. **位置**：消息**以**「记忆回顾：」开头（前 4 个字必须是它）
2. **动作**：冒号后是白名单动词——`交接/落盘/总结/交班`、`接着上次的/上次聊到哪了/恢复上下文/读快照`、`把这个加进快照/记一条/这条别存`、`记住这个偏好`、`看下快照/打开观感版/列所有快照/回炉旧快照`、`怎么用`
3. **指令性**：是在让 AI 做事，不是在讨论这个技能

**不触发**（即使含「记忆回顾」）：讨论技能本身、引号/代码块内引用、纯提问、不带前缀的「总结/整理/回顾」、以及「收集/汇总产物」（归 report-collector）。

**歧义**：前缀对但动词不在白名单 → 只问一句「写快照还是读上次的？」，不猜不执行。

**时机**：写——仅显式下令或会话真正收尾；读——仅会话前 2 轮或显式「接着上次的」，同一快照只读一次；追加——必须显式说「加进快照」。**任何情况下不自动创建、不自动扫目录、不主动罗列快照**（`unread` 轻提示仅一次）。

完整话术表与判定细则见 `resources/switching.md`。

## ⚙️ 配置与自定义

执行前先 `Read` 同目录 `user-config.md`，四组配置都以它为准：

- **落盘**：`DIR`（快照根目录）、`INDEX`（是否维护索引）
- **产出规格**：`LAYER1_MAX`（第 1 层字数）、`BUCKET_MAX`（每桶条数）、`GEN_HTML`（是否出观感版）
- **生命周期**：`EXPIRE_DAYS`（有效期，过期进 `DIR/history/`）、`KEEP_VERSIONS`（同主题保留版本数，0 = 全留）
- **交互与隐私**：`CONFIRM`（落盘前确认）、`AUTO_DISTRIBUTE`（分发策略）、`REDACT`（写入前脱敏）

升级技能时 user-config.md 不会被覆盖，`DIR` 下的 HANDOFF.md / HANDOFF.html / INDEX.md 也**永不覆盖、永不迁移**。

## 🔧 配置版本机制（升级保护）

`user-config.md` 头部有 `CONFIG_VERSION` 字段，声明配置结构版本。本 skill 当前配置版本为 `3`。每次执行前先读 user-config.md：

1. 若 CONFIG_VERSION 缺失或小于当前配置版本：先将旧 `user-config.md` 备份为 `user-config.bak-<时间戳>.md`
2. 按迁移说明处理字段差异（新增补默认值 / 改名按映射 / 删除的值留在备份并告知用户）；`DIR` 下的快照数据文件永不迁移、永不覆盖
3. 更新 `CONFIG_VERSION` 为当前配置版本
4. 一句话告知用户「配置已从 vX 升到 vY，旧配置备份在 <路径>」

**v2 → v3 迁移**：只新增字段、无改名无删除——`INDEX`（默认 true）、`LAYER1_MAX`（300）、`BUCKET_MAX`（8）、`GEN_HTML`（true）、`EXPIRE_DAYS`（7）、`KEEP_VERSIONS`（0）、`CONFIRM`（true）、`AUTO_DISTRIBUTE`（ask）、`REDACT`（true）。用户已有 `DIR` / `LAUNCH` 原值保留；旧版硬编码的 300 字 / 8 条 / 7 天 / 三段式确认，对应就是这些默认值，行为不变。

配置结构如有变化必须同步更新本节版本号与迁移说明；禁止未声明版本变更就静默改变配置语义。

## 📦 产物升级（回炉）

生成 HTML 时头部写版本戳 `<meta name="sf-template" content="memory-recap@3">`（模板升级时递增 @N 并同步 handoff-template.html 与本文档），另写稳定 ID meta `<meta name="recap-id" content="<UUID v4>">`（每份快照唯一，按 `crypto.randomUUID()` 生成，与多文件隔离一致）——检测双标记：版本戳 + 稳定 ID meta，无版本戳或缺 `recap-id` 的产物视为 v0 最旧版。

**回炉交互**：用户说「升级旧快照 / 回炉」→ 扫落盘目录读版本戳筛旧版 → 列清单（文件 / 旧版本 / 手改状态）→ AskUserQuestion 选全部或部分 → 浅升级替换 `<style>` 与交互脚本、正文原样保留；深升级按当前模板重建，先备份 `.bak-时间戳`，**重建必须沿用原页 `recap-id` 值**（换 ID = 主题与存卡状态失联），并按当前 HANDOFF.md 重算 `md-hash`→ 报告三段式（✅ 已升级 / ⚠️ 手改保留 / 🟡 失败项原因）。版本记录：`memory-recap@3`——分组下拉（.prompt-item select ×3）原生 select 包壳自定义（含「➕ 新分组」选项，新分组确认后按钮文本自动同步、选中闪光反馈）+ 删除确认（delRow）原生 confirm 替换为自定义确认弹框——快照页弹框与下拉不再被遮挡。

**浅 / 深升级的边界**：只有样式与脚本变化才用浅升级；模板新增或删除了 DOM 结构（如 `@1 → @2` 新增筛选栏）**必须深升级**，否则旧页只换了样式、功能缺失。

**怎么判（可操作，不靠感觉）**：拿旧页与新模板逐层比 DOM 骨架——① 顶层 layer（筛选栏 / 正文容器等）的**数量与顺序**；② 每个 layer 下的 **section 数量**。两者完全一致 → 浅升级；任一不同（多一层、少一层、顺序变了、某层 section 数变了）→ 必须深升级。

**版本递增判定**：板块 / 段落 / 标题体系、frontmatter 字段、样式布局交互任一变化即 bump；纯措辞润色不 bump。备份滚动只留最近 3 份。

## 规则速览

- **只做记忆回顾，不做记忆系统**：无 priority / status / episode / 淘汰。
- **3 层渐进披露**：第 1 层 ≤300 字必读，第 2/3 层按需下钻（结构见 `resources/handoff-schema.md`）。
- **第 1 层先答两问**：「现在能否继续」「继续需要你提供什么」——读的人第一需求是这两句。
- **slug 是任务主键**：同一任务续做 `vN+1`，禁止新开 slug；一次会话多件事先问用户拆还是合。
- **待办三态**：`[ ]` 未做 / `[-]` 进行中 / `[x]` 已完成；读取时做一次过期自检。
- **筛选可审计**：末尾记「本次忽略 N 条（低信息量 / 重复 / 客套）」，可展开。
- **思路转变硬要求**：用户中途改过主意必须记录「原 → 转」。
- **不存清单**：代码 diff / 工具输出 / 客套话 / 重复尝试，一律不进 HANDOFF.md。
- **分发不复制**：决策引用 decision-log，提示词问用户后存锦囊，recap 只存指针。
- **提示词一条意图一条成品**：零散发言必须归并重写（见 `resources/prompt-distill.md`），禁止逐句摘录。
- **保真优先**：每张卡必须回指用户原话锚点（Q 编号），任务型卡片不得升格为原则；给用户看卡片前先出「原话 → 卡片」对比表。
- **MD + HTML 双产物**：MD 给 AI 读写，HTML 给用户看和改。
- **需要 LLM 提炼，但不写脚本**：由宿主 Agent 按本文件与 resources 规则提炼落盘。

## 使用指南（咨询应答）

用户只问本技能怎么用（「记忆回顾怎么用 / 怎么交接 / 怎么接着上次的」）→ 读 `resources/usage-guide.md`，将其内容原样输出（首行标题「记忆回顾使用指南」），不创建任何文件、不扫目录、不写快照。
