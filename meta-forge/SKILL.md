---
name: meta-forge
description: 锻造新技能的元技能（造 skill 的 skill）。按 SkillForge 工坊规范从需求出发生成完整技能包（薄入口 SKILL.md + 按阶段拆分的 resources/ + 用户配置 user-config.md），自动植入机制体系：CONFIG_VERSION 配置版本钥匙、user-config 配置抽离、reference 双轨（含 HTML 输出时）、页面族参考（含 HTML 输出时按页面族默认生成）、多文件隔离（页面有 localStorage 记忆时）、零侵权脱敏离线纪律（含 HTML 输出时）、产物升级回炉（含 HTML 输出时，工具型产物加全时机版本自检）、preserve 保护清单（含半定制资产时）、文档同步自检纪律、星港接入（页面打开类技能时：HTTP 服务类打开分支三步启动分流，file:// 产物类收尾轻提示）；技能入 SkillForge 仓库时同步登记 README 分类表、cli.js CATEGORIES 与 package.json files。当用户请求创建新技能、造一个 skill、做一个 XX 技能、把 XX 流程固化成技能，或询问 meta-forge 用法（怎么造技能/元锻炉怎么用）时使用。
allowed-tools: Bash, Read, Write
disable-model-invocation: false
---

# 元锻炉（meta-forge）

把一段重复劳作锻造为标准技能包：薄入口 SKILL.md + 按阶段拆分的 resources/ + 用户配置 user-config.md，植入工坊机制体系后交付——产出可直接安装、可安全升级、可跨宿主迁移的技能。

## 生成流程

0. **读用户配置**（DIR/REGISTER/CONFIG_VERSION）→ 先 Read 同目录 `user-config.md`
1. **需求澄清**（技能名、触发场景、产出形态、可配置项、是否含 HTML 输出、页面打开方式、是否入仓库）→ 读 `resources/forge-rules.md` 的「一、澄清清单」；含 HTML 输出时选页面族 → 读「六、页面设计系统」，页面效果按族默认生成
2. **结构生成**（薄入口 + resources 拆分 + 咨询应答接线）→ 读 `resources/forge-rules.md` 的「二、结构规范」
3. **机制植入**（CONFIG_VERSION 钥匙 / user-config 抽离 / reference 双轨 / 多文件隔离 / 零侵权脱敏离线 / 产物升级回炉 / preserve 保护清单 / 自检纪律 / 星港接入，缺一不可；含 HTML 输出加机制三、七、八，页面有 localStorage 记忆加机制六，含半定制资产加机制五，工具型产物加机制八「工具型产物版本自检」，页面打开类技能加机制九——HTTP 服务类打开分支三步启动分流、file:// 产物类收尾轻提示）→ 读 `resources/forge-rules.md` 的「三、机制体系」
4. **验证环**（静态门禁 grep 逐项 + 含 HTML 时 Playwright 运行时实测：零 JS 错误 / 键带路径 / 刷新恢复 / 多文件隔离 / 自愈实测 + 交付报告附验证证据，任一未过修复重跑禁止跳过）→ 读 `resources/forge-rules.md` 的「四、验证环」
5. **仓库登记**（技能入 SkillForge 仓库时：README 技能分类表/技能清单/目录结构 + cli.js CATEGORIES + package.json files 同步登记，登记后跑 `skill-forge ls` 与 `npm pack --dry-run` 验证）→ 读 `resources/forge-rules.md` 的「五、仓库登记」
6. **使用咨询**（用户只问「怎么造技能」等用法、未要求创建）→ 读 `resources/usage-guide.md`，将其内容原样输出（首行标题改为「元锻炉使用指南」），不创建任何文件

## ⚙️ 配置与自定义

**执行本 skill 前必须先 Read 同目录 `user-config.md`**：默认配置（DIR/REGISTER/CONFIG_VERSION）都在该文件中，以它为准。升级技能时 user-config.md 不会被覆盖，你的修改永久保留；官方更新配置时另存 `user-config.upstream.md` 对照文件，可按需手动合并新配置点。

## 配置版本机制（升级保护）

本 skill 当前配置版本为 `1`（对应 user-config.md 中的 `CONFIG_VERSION`）。执行时若发现 user-config.md 的 CONFIG_VERSION 与本节声明不一致，走以下闭环（不要默默改写）：

### 升级闭环（5 步）

1. **检测**：发现 CONFIG_VERSION 不一致，读取本地 user-config.md 与官方模板，列出差异清单
2. **列差异清单给用户确认**：按字段分类列出（✅新增 / 🗑️删除 / 📝形式变化 / ⚠️冲突项），用 AskUserQuestion 问「按此方案应用？」（全部应用 / 只应用部分 / 取消），**等用户确认后再动手**
3. **应用**：确认后先把本地旧 user-config.md 备份为 `user-config.bak-<时间戳>.md`，再按确认后的清单改写
4. **前后对比给用户看**：把「改前备份 vs 改后新文件」的 diff 展示给用户，标注 ✅保留 / 🔄更新 / ➕新增 / 🗑️删除
5. **清理备份**：用户确认 diff 无误后，问「旧配置备份 <路径> 可以删了吗？」——用户说删才删

升级本 skill 时，配置结构如有变化必须同步更新本节的当前版本号与迁移说明；禁止在未声明版本变更的情况下静默修改配置语义。

**无法迁移项处理**（值域失效 / 语义漂移 / 数据不兼容）：三情形——①旧值不在新值域（如旧模板/主题名已移除）②同名键含义变化（单位/枚举变更）③数据文件 schema 不兼容。三绝不：绝不静默（无法迁移项停下问，不猜值）、绝不丢失（旧值永远在 .bak-时间戳）、一次说清（升级报告三段式：⚠️ 版本与备份路径 → ✅ 已自动迁移清单 → 🟡 无法迁移项逐条附原因+影响+建议替代）；随后 AskUserQuestion 三选项（A 用建议值 / B 用户给新值 / C 保持旧配置——不更新 CONFIG_VERSION，每次执行再提醒）；报告必附回滚一句话；数据文件迁移前先复制 .bak-时间戳，能映射则映射、不能则写兼容层或留备份提示手动整理

## 文档同步自检纪律（维护者必读）

修改本 skill 任一文件（SKILL.md / user-config.md / resources/*）后，必须 grep 全文核对相关关键词在各文件间一致（如机制名/流程节点/字段名改名时新旧词全仓核对，旧词零残留才算完成）。修改 forge-rules.md 的机制规范必须同步检查本 SKILL.md 流程节点与 template/ 模板是否对齐，三者以 forge-rules.md 为规范真相源；改完后互相 grep 关键参数确认对齐。

## 规则速览

- 机制体系缺一不可：CONFIG_VERSION 钥匙（配置版本机制节 + user-config 配置块首行 CONFIG_VERSION: 1）、user-config 抽离（用户可改配置全部出站，SKILL.md 只引用不内嵌；含自定义模板等内容节的技能须点名用户内容节为升级保护区 + 迁移保全声明）、reference 双轨（含 HTML 输出的技能以产物模板为样式真相源：默认 `resources/reference.html`，历史别名须在 frontmatter 声明 `artifact-template`，未声明即按缺模板处理）、多文件隔离（页面有 localStorage 记忆时键带路径命名空间）、零侵权脱敏离线（品牌字体零出现、禁 CDN 离线可开、示例数据零真实身份）、产物升级回炉（HTML 带模板版本戳、业务/数据格式/页面改动均 bump、旧产物可交互回炉、生成时顺扫旧版主动提示、工具型产物全时机版本自检+场景分级提示、备份滚动上限——重复性 .bak 留档只留最近 3 份）、preserve 保护清单（半定制资产 .preserve 声明、CLI 升级永不覆盖、官方更新另存 .upstream 对照）、自检纪律（改一处 grep 全仓）、星港接入（页面打开类技能：HTTP 服务类打开分支三步启动分流——状态文件探测 → 已装起之 → 未装降级+轻提示，检测协议以 launchpad 为唯一真相源；file:// 产物类交付收尾轻提示一句，同一会话最多一次）
- 页面族参考（含 HTML 输出时必选页面族——报告卡片族/管理台族/长文排版族/海报族/数据看板族；族内视觉风格、布局骨架与交互组件默认生效，用户不必重新描述页面效果；用户点名「参考 XX 页面」时以该页面为真相源）
- 浏览器标签 favicon（含 HTML 输出技能标配）：head 内联 data:image/svg+xml 圆形图标零请求——页面有专属 logo 用 logo 简化版；报表族按周期选图案（日报太阳/周报日历/月报月牙/季报扇/年报年轮/会议纪要气泡）；其余无特别要求用公共默认「折角文档纸」图标（完整 data URI 与画法见 forge-rules.md「六、页面设计系统」第 6 条）
- 薄入口：SKILL.md 只留 frontmatter / 生成流程 / 配置节 / 机制节 / 规则速览；重内容按阶段拆 resources/，一文件一职责
- 新技能必须带 user-config.md（含 CONFIG_VERSION: 1）、resources/usage-guide.md（咨询应答原样输出源）与 resources/skillforge-guide.txt + skillforge-guide.html（SkillForge 使用指引双版，SKILL.md 末尾带整体咨询触发节）
- 完整规则（澄清清单 / 结构规范 / 机制体系 / 验证环 / 仓库登记）见 `resources/forge-rules.md`


---

## 🔍 SkillForge 使用指引（整体咨询时触发）

当用户询问 **SkillForge 本身**（不是单个技能用法）——「skillforge 怎么用 / 使用说明 / 使用指引 / 是什么」「技能怎么安装 / 怎么升级 / 装了哪些技能 / 技能清单」「skill-forge ls / init / update 等命令怎么用」「技能安装器 / 技能锻造坊」等（中英文、近似说法均可，关键词可自由扩展）：
1. Read 同目录 `resources/skillforge-guide.txt` 全文，按其内容整理回答（命令与参数以 txt 为准，勿自行编造）
2. 用系统命令打开同目录 `resources/skillforge-guide.html`（macOS `open`，Windows `start`），让用户在浏览器看排版版
3. 用户只问单个技能怎么用时（如「日报怎么用」）不触发本指引，走本技能的使用说明
