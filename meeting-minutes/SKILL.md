---
name: meeting-minutes
description: 生成会议纪要（默认会议信息/会议结论/议题讨论/决议与行动项/下次会议五段结构，中文顿号序号），适配各行业各类型会议（内置 12 类会议类型词典：周例会/项目评审/复盘会/客户会议等）。行动项带负责人与截止时间，是汇报链的源头——日报/周报/月报/季报可直接引用会议行动项。数据来源灵活：直接口述、给一段文字、发文件（Word/PDF/Excel/PPT 等）或图片，都能整理成纪要；也可从会议录音/速记草稿整理。支持自定义模板（可永久或临时指定）。支持自然语言指定会议（今天的会/昨天的会/上周的周例会等）。当用户请求写会议纪要、会议记录、整理会议内容、记会议、做会议总结、/meeting-minutes，或询问会议纪要用法（会议纪要怎么用/会议纪要使用说明）时使用。
allowed-tools: Bash, Read, Write
disable-model-invocation: false
---

# 会议纪要生成

整理本次会话口述 + 提供的文字/文件/图片/录音材料，生成五段式会议纪要（会议信息/会议结论/议题讨论/决议与行动项/下次会议），对话输出 md 正文 + 落盘 md/txt/html/content-png 并自动打开 html。

## 生成流程

0. **读用户配置**（DISK/FORMATS/DIR/SERIES_GROUP/OPEN_HTML/TEMPLATE/ROLE/POSITION/INDUSTRY/COMPANY_TYPE/COMPANY_SIZE/COMPANY_NAME/TEAM_SIZE/CONFIRM、自定义模板）→ 先 Read 同目录 `user-config.md`；随后组装画像摘要（行业+岗位+职位+性质+规模）注入生成上下文，会议类型推断与术语按画像取词
1. **提取会议要素**（会议主题/日期/类型/地点/主持人/参会人）→ 读 `resources/content-rules.md` 的「会议要素提取」节
2. **收集会议内容**（会话口述 + 文字/文件/图片/录音材料，合并去重）→ 读 `resources/content-rules.md` 的「素材来源」节
3. **内容归类与润色**（五段式结构 / 行动项三要素 / 纯文字模式 / 输出格式 / 写作风格）→ 读 `resources/content-rules.md`
4. **会议类型词条**（话术含会议类型词时按词典取要素侧重与行动项模板）→ 读 `resources/meeting-type-dictionary.md`
5. **落盘与截图**（md/txt/html/content-png + 自动打开 html）→ 读 `resources/disk-and-html.md`
6. **使用咨询**（用户只问「会议纪要怎么用」等用法、未要求生成）→ 读 `resources/usage-guide.md`，将其内容原样输出（首行标题改为「会议纪要生成器使用指南」），不收集材料、不生成纪要、不落盘、不开浏览器

## ⚙️ 配置与自定义模板

**执行本 skill 前必须先 Read 同目录 `user-config.md`**：默认配置（DISK/FORMATS/DIR/SERIES_GROUP/OPEN_HTML/TEMPLATE/ROLE/POSITION/INDUSTRY/COMPANY_TYPE/TEAM_SIZE/CONFIRM）与自定义模板都在该文件中，以它为准。升级技能时 user-config.md 不会被覆盖，你的修改永久保留。**「📝 自定义模板」节是升级保护区**：改这里的内容升级永不覆盖；官方 default 内置模板有更新时另存 `user-config.upstream.md` 对照，不会动你的模板。resources/ 下的内置规则随升级覆盖，模板请只写在「📝 自定义模板」节。

## 配置版本机制（升级保护）

本 skill 当前配置版本为 `5`（对应 user-config.md 中的 `CONFIG_VERSION`）。执行时若发现 user-config.md 的 CONFIG_VERSION 与本节声明不一致：

1. 先将旧 user-config.md 备份为 `user-config.bak-<时间戳>.md`（同目录，绝不删除旧值）
2. 按本节「配置升级规则」迁移字段：新增字段补默认值、改名字段按映射改写、删除字段的值保留在备份中并在对话提示用户手动确认
3. 更新 CONFIG_VERSION 为当前版本
4. 对话中明确告知用户「检测到配置版本从 X 升级到 Y，旧配置已备份至 <路径>」

配置升级规则（v1→v2）：新增 `SERIES_GROUP: auto`（纪要系列分组，见 user-config.md 注释）；其余字段不变。

配置升级规则（v2→v3）：DATA_SOURCES 数据收集配置归位——清单结构与已填值不变，仅澄清唯一配置落点（数据源一律只写 user-config.md「默认配置」的 DATA_SOURCES，升级保护区永不覆盖；收集机制说明见 resources/content-rules.md「素材来源」节，随升级覆盖）；DATA_SOURCES 示例注释按实际支持类型（file）修正。迁移动作：备份 user-config.md → CONFIG_VERSION 更新为 3，DATA_SOURCES 原样保留；若此前误把数据源写在 resources 文档里（升级后已被新版覆盖），请手动搬回 user-config.md。

配置升级规则（v4→v5）：画像六维化——ROLE 定位为岗位（职业方向），新增 POSITION（职位/职级）、INDUSTRY（所在行业）、COMPANY_TYPE（企业性质）、COMPANY_SIZE（公司总体规模）、TEAM_SIZE（团队规模）五字段与 COMPANY_NAME（公司名称，可选署名）（会议类型推断/术语/行动项模板按六维画像叠加）；迁移动作：备份 user-config.md → ROLE 原值「职业名（工作内容）」保留职业名部分、括号内工作内容删除 → 补 POSITION: 工程师、INDUSTRY: 互联网、COMPANY_TYPE: 民企、COMPANY_SIZE: 中型、TEAM_SIZE: 小型、COMPANY_NAME: ''（空）默认值 → CONFIG_VERSION 更新为 5；用户有明确画像时按用户口述填实际值。

配置升级规则（v3→v4）：DIR 单字段化（跨系统写法统一）——DIR: auto + DIR_MAC/DIR_WIN 双字段合并为单字段 DIR：不再支持 auto，直接写 ~/xxx（macOS/Linux，$HOME 亦可）或 %USERPROFILE%\xxx（Windows，~ 亦可）或绝对路径，~ 展开由 AI 执行时按当前系统完成。迁移动作：备份 user-config.md → DIR_MAC 的值移入 DIR（用户未改过则为 ~/reports），删除 DIR_MAC/DIR_WIN → CONFIG_VERSION 更新为 4；其余字段不变。

**模板保全（硬规则）**：迁移只动 yaml 块字段，「📝 自定义模板」节原样保留一字不碰——用户改的模板结构绝不因配置升级丢失。

**无法迁移项处理**：值域失效（旧值不在新值域）/ 语义漂移（同名键含义变化）/ 数据不兼容，停下问、不猜值；旧值永远在 .bak-时间戳备份里，报告必附回滚一句话。

## 产物升级（回炉）

生成 HTML 时头部写版本戳 `<meta name="sf-template" content="meeting-minutes@5">`（模板升级时递增 @N 并同步 reference.html 与本文档）。用户说「升级旧产物/回炉旧页面/旧纪要换新样式」时：扫落盘目录下本技能命名的 html，读版本戳筛出旧版（无版本戳或缺少 `<meta name="minutes-id">` 稳定 ID 的产物视为 v0 最旧版，一并进清单） → 列清单（文件/旧版本/手改状态——旧 html 正文与同目录 md 正文对比，不一致视为可能手改过）→ AskUserQuestion 选全部或部分 → 逐份升级：浅升级（仅 CSS/JS 变化）对旧页替换 `<style>` 块与交互脚本、正文内容原样保留；深升级（DOM 结构变化）从同目录 md 底稿按当前 reference.html 重建，先备份旧版 `.bak-时间戳` → 报告三段式：✅ 已升级清单 / ⚠️ 手改保留说明 / 🟡 失败项原因。模板改动分级：业务改动（板块/段落/标题体系）、数据格式改动（字段/存储结构）、页面改动（样式/布局/交互）任一发生即模板升级，版本戳 +1 并同步 reference.html 与本文档；纯措辞润色不 bump。每次生成 HTML 时顺扫落盘目录读版本戳：发现旧版产物主动告知「技能模板已升级至 vN，检测到 X 份旧版纪要（vN-1 或无版本戳的历史产物），说『把我旧纪要都升级成新样式』即可一键升级」，不让用户背触发语；同时附 2-5 条本次模板升级的可感知变化（一句话一条，如新增主题/修复样式/交互优化/新增板块），让用户知道值不值得升级。

## 规则速览

- 五段式骨架行业无关：会议信息（主题/日期/地点/主持人/参会人）/ 会议结论（一句话 TL;DR + 核心决策 2-5 项）/ 议题讨论（议题名 + 结论 + 讨论要点）/ 决议与行动项（事项 + 负责人 + 截止时间，每项三要素齐全）/ 下次会议（主题/时间，没有则写「待定」）
- **行动项是汇报链源头**：每条行动项必须带负责人与截止时间；日报/周报/月报/季报生成时可直接引用本纪要的行动项作为任务来源
- 中文顿号序号（1、2、3）；段内无内容写「暂无」；去口语化，保留事实与数字
- **系列分组落盘**：SERIES_GROUP=auto 时从会议主题提取稳定系列名（去日期词/序号词，如「11月12日产品周例会」→「产品周例会」），落盘确认时报系列名给用户可改口；提取到 → `meetings/{系列名}/`（系列名目录名清洗：非法字符 / \ : * ? " < > | 替换为 -）；未提取到 → 回退月份平铺 `meetings/YYYY-MM/`。说「把我旧纪要按系列整理」→ 扫 meetings/ 下全部 meeting-minutes-* 文件，从文件名 slug 或 md 头部主题提取系列名建目录归置（md/txt/html/png 全套移动），报告三段式：✅ 已整理清单 / ⚠️ 无法归类留在原地的清单 / 🟡 失败项原因；整理前先列移动计划让用户确认，移动后不删空月份目录（留给用户自行处置）
- **THEME**：html 页面主题，tech 深蓝科技（默认）/ biz 浅色商务 / mono IDEA 黑亮 / light IDEA 白亮 / warm 温暖渐变；生成时写 `<html data-theme="THEME值">` 定默认，页面右下角换肤坞随点随换（localStorage 记忆（键按页内嵌唯一 ID 隔离、多份产物互不串台、改名/移动目录记忆不丢（生成时头部写 `<meta name="minutes-id" content="<UUID>">`，每次 crypto.randomUUID() 生成标准 UUID v4（8-4-4-4-12 十六进制，禁止手写变体、禁止沿用占位与旧值）；落盘写文件前顺扫落盘目录下本技能命名的 html，读各文件 id meta 查重，撞号重掷至不重复））、?shot 截图模式与打印隐藏）
- 会议类型按 `resources/meeting-type-dictionary.md` 词典取要素侧重与行动项模板（未提类型按六维画像推断，推断不出用通用模板）
- 完整规则（要素提取 / 素材来源 / 写作风格约束 / 使用提示）见 `resources/content-rules.md`


---

## 🔍 SkillForge 使用指引（整体咨询时触发）

当用户询问 **SkillForge 本身**（不是单个技能用法）——「skillforge 怎么用 / 使用说明 / 使用指引 / 是什么」「技能怎么安装 / 怎么升级 / 装了哪些技能 / 技能清单」「skill-forge ls / init / update 等命令怎么用」「技能安装器 / 技能锻造坊」等（中英文、近似说法均可，关键词可自由扩展）：
1. Read 同目录 `resources/skillforge-guide.txt` 全文，按其内容整理回答（命令与参数以 txt 为准，勿自行编造）
2. 用系统命令打开同目录 `resources/skillforge-guide.html`（macOS `open`，Windows `start`），让用户在浏览器看排版版
3. 用户只问单个技能怎么用时（如「日报怎么用」）不触发本指引，走本技能的使用说明
