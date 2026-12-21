---
name: weekly-report
description: 生成工作周报（默认本周结论+本周任务进度/下周计划/风险阻塞点结构，中文顿号序号，1D=8H），适配各行业（内置六维画像词典：12 岗位×10 行业×6 职位×5 企业性质×3 公司规模×3 团队规模，可指定岗位/职位/行业/企业性质/公司规模/团队规模）。数据来源灵活：直接口述、给一段文字、发文件（Word/PDF/Excel/PPT 等）或图片，都能整理成周报。支持自定义模板（可永久或临时指定）、周结束日可配置（默认周五，可改周日等）。支持自然语言定位周（本周/上周/10月第2周/10月20号所在周等）与连续多周批量（上上周到上周/每周的周报/连续几周的周报等，按时间正序逐周各生成一份）。支持既有日报汇总模式（用户说「总结/汇总/回顾 XX 的日报」如「总结下上周的日报」「把上周每一天的日报汇总成周报」→ 扫描落盘目录读该周范围内已生成的日报 md，以日报内容为主要数据源汇总成周报，git 采集降级为补充）。当用户请求写周报、本周周报、上周周报、生成周报、总结上周的日报、汇总上周的日报、/weekly-report，或询问周报用法（周报怎么用/周报使用说明/周报有哪些使用方式）时使用。用户说「写总结/工作总结/写个汇报」等未言明周期的词时，先 AskUserQuestion 分流（日报/周报/月报/季报/年报）再执行，不擅自默认。
allowed-tools: Bash, Read, Write
disable-model-invocation: false
---

# 周报生成

多源数据生成四段式周报（本周结论三句 + 本周任务进度/下周计划/风险阻塞点 + 本周概览卡）——数据来源灵活：一段文字、文件里的描述、图片或口头补充皆可成稿；对话输出 md 正文 + 落盘 md/txt/html/content-png 并自动打开 html。

## 生成流程

0.5 **周期歧义分流**：用户说「写总结/工作总结/写个汇报/做一份总结」等未言明周期的词 → AskUserQuestion 五选一（日报/周报/月报/季报/年报）确认周期再继续，不擅自默认
0.6 **既有日报汇总分流**：用户说「总结/汇总/回顾 + 时间范围 + 的日报」（如「总结下上周的日报」「把上周每一天的日报汇总」「汇总成周报」）→ 走「既有日报汇总模式」：先扫描落盘目录（DIR 配置）下 `daily-report-YYYYMMDD.md` 文件，读目标周范围内（周一起点至 WEEK_END 结束日）的日报正文 → 作为主要数据源生成该周周报（git 采集降级为补充参考，仅当日报缺失时按常规流程收数据）；范围解析按 resources/date-parsing.md 的既有日报汇总行；找不到任何日报文件时告知用户「落盘目录中该周日报不存在」并退回常规周报流程（不编造日报内容）
0. **读用户配置**（DISK/FORMATS/DIR/OPEN_HTML/THEME/TEMPLATE/ROLE/POSITION/INDUSTRY/COMPANY_TYPE/COMPANY_SIZE/COMPANY_NAME/TEAM_SIZE/CONFIRM/CONFIG_VERSION/DATA_SOURCES）→ 先 Read 同目录 `user-config.md`，再按 TEMPLATE 值查模板文件并 Read（顺序：user-templates/{名}.md → templates/{名}.md → templates/default.md 兜底）；随后组装画像摘要（行业+岗位+职位+性质+公司规模+团队规模，如「金融科技行业国企大型公司研发岗工程师·小型团队」）注入生成上下文，第 4 步按画像取词
1. **解析周**（自然语言 → 目标周：周一起点、WEEK_END 结束日）→ 读 `resources/date-parsing.md`
2. **收集数据**（先跑 report-collector 采集器取数（未安装则按 data-collection.md 手工路径降级）+ 会话口述 / 文字 / 文件 / 图片，合并去重；同取上周数据供概览环比；生成前先回采集摘要反馈；首次使用引导（无任何数据时先说明三种取数方式再生成，见 data-collection.md 第 5 节）→ 读 `resources/data-collection.md`
3. **内容归类与润色**（聚合来源 / 补充任务 / 纯文字模式 / 写作风格）→ 读 `resources/content-rules.md`；输出结构按 TEMPLATE 指向的模板文件生成（见「⚙️ 配置与自定义模板」节）
4. **画像词条**（按六维画像取词：岗位+行业+职位+性质+公司规模+团队规模六表叠加）→ 读 `resources/industry-dictionary.md`
5. **落盘与截图**（md/txt/html/content-png + 自动打开 html）→ 读 `resources/disk-and-html.md`
5.5 **交付前自检**（落盘与截图前必做，硬门禁不可跳过）：weekly-report-YYYYMMDD~YYYYMMDD.html 文件写好后——
   - Bash 起 `python3 -m http.server 8945`（后台，端口占用换 8946/8947…）
   - Playwright headless 自检（缺则 `pip3 install --user playwright`；用系统 Chrome，channel="chrome" 无需下载浏览器）：goto 页面 → 挂 pageerror 监听（零容忍）→ 滚动到底部 → 断言头部标题卡与本周任务进度/下周计划/风险阻塞点三张分节卡存在（证明主体结构完整未被破坏）
   - 截全页 PNG Read 自查：头部标题卡与本周任务进度/下周计划/风险阻塞点三张分节卡齐全、文字无溢出截断、无豆腐块缺字
   - 任何报错或视觉问题：修 HTML → 重检；全绿才进第 6 步
6. **使用咨询**（用户只问「周报怎么用」等用法、未要求生成）→ 读 `resources/usage-guide.md`，将其内容原样输出（首行标题改为「周报生成器使用指南」），不收集数据、不生成报告、不落盘、不开浏览器

## ⚙️ 配置与自定义模板

**执行本 skill 前必须先 Read 同目录 `user-config.md`**：默认配置（DISK/FORMATS/DIR/OPEN_HTML/THEME/TEMPLATE/ROLE/POSITION/INDUSTRY/COMPANY_TYPE/COMPANY_SIZE/COMPANY_NAME/TEAM_SIZE/CONFIRM/CONFIG_VERSION/DATA_SOURCES）与自定义模板都在该文件中，以它为准。升级技能时 user-config.md 不会被覆盖，你的修改永久保留；官方更新配置时另存 `user-config.upstream.md` 对照文件，可按需手动合并新配置点。**模板机制（v5+）**：报告结构由模板文件决定——内置模板在 `templates/`（随升级更新，勿改），用户模板在 `user-templates/`（升级永不覆盖）。查模板顺序：user-templates/{名}.md → templates/{名}.md → templates/default.md 兜底（同名时用户模板优先，免配置覆盖）；TEMPLATE: {模板名} 定默认模板。口头「按 XX 模板来」当次生效；「把这段结构存成 XX 模板」写入 user-templates/XX.md（不改 TEMPLATE）；「以后都用这个模板」写入并把 TEMPLATE 改为对应名。模板文件写法与示例见 user-templates/README.md；resources/ 下的内置规则随升级覆盖，内置模板文件随升级更新。

- **THEME**：html 页面主题，tech 深蓝科技（默认）/ biz 浅色商务 / mono IDEA 黑亮 / light IDEA 白亮 / warm 温暖渐变；生成时写 `<html data-theme="THEME值">` 定默认，页面右下角换肤坞随点随换（localStorage 记忆（键按页内嵌唯一 ID 隔离、多份产物互不串台、改名/移动目录记忆不丢（生成时头部写 `<meta name="weekly-id" content="<UUID>">`，每次 crypto.randomUUID() 生成标准 UUID v4（8-4-4-4-12 十六进制，禁止手写变体、禁止沿用占位与旧值）；落盘写文件前顺扫落盘目录下本技能命名的 html，读各文件 id meta 查重，撞号重掷至不重复））、?shot 截图模式与打印隐藏）
- **DATA_SOURCES 意图路由**：用户说「把这些 git 地址 / 目录配置到这个 skill」「数据源加一下」「以后数据从 XX 仓库取」→ 默认指配置到 report-collector 技能的 `user-config.md` `DATA_SOURCES` 清单（数据源唯一真相源，五报通用）；本 skill 的 `DATA_SOURCES` 为单技能补充源（一般不填，只在单技能生成时追加采集）（不是 SKILL.md、不是 disk-and-html.md）；「git 地址」给的是 URL 或本地仓库路径、目录给的是本地路径都写进 DATA_SOURCES。用户话术只指向某个特定数据源（如「只算这个仓库」）→ 当次生效，不写配置。意图仍有歧义（如分不清「数据收集配置」与「落盘目录配置」）→ 一句话与用户确认后写入，不猜

## 配置版本机制（升级保护）

本 skill 当前配置版本为 `7`（对应 user-config.md 中的 `CONFIG_VERSION`）。执行时若发现 user-config.md 的 CONFIG_VERSION 与本节声明的当前版本不一致：

1. 先将旧 user-config.md 备份为 `user-config.bak-<时间戳>.md`（同目录，绝不删除旧值）
2. 按本节「配置升级规则」迁移字段：新增字段补默认值、改名字段按映射改写、删除字段的值保留在备份中并在对话提示用户手动确认
3. 更新 CONFIG_VERSION 为当前版本
4. 对话中明确告知用户「检测到配置版本从 X 升级到 Y，旧配置已备份至 <路径>」

升级本 skill 时，配置结构如有变化必须同步更新本节的当前版本号与迁移说明；禁止在未声明版本变更的情况下静默修改配置语义。

**模板保全（硬规则）**：迁移只动 yaml 块字段；「📝 用户模板」节与 user-templates/ 目录下的用户模板文件原样保留一字不碰——用户改的模板结构绝不因配置升级丢失。

**无法迁移项处理**（值域失效 / 语义漂移 / 数据不兼容）：三情形——①旧值不在新值域（如旧模板/主题名已移除）②同名键含义变化（单位/枚举变更）③数据文件 schema 不兼容。三绝不：绝不静默（无法迁移项停下问，不猜值）、绝不丢失（旧值永远在 .bak-时间戳）、一次说清（升级报告三段式：⚠️ 版本与备份路径 → ✅ 已自动迁移清单 → 🟡 无法迁移项逐条附原因+影响+建议替代）；随后 AskUserQuestion 三选项（A 用建议值 / B 用户给新值 / C 保持旧配置——不更新 CONFIG_VERSION，每次执行再提醒）；报告必附回滚一句话；数据文件迁移前先复制 .bak-时间戳，能映射则映射、不能则写兼容层或留备份提示手动整理

当前版本变更记录：v1→v2 新增 THEME 字段（默认 tech；发现旧配置时按迁移规则补默认值）。v2→v3 新增 DATA_SOURCES 数据源清单段（默认空清单 + git/file/remote 三类型示例注释；DIR_MAC/DIR_WIN 默认值通用化——已配置用户保留原值不受影响）。v3→v4 数据收集配置归位：DATA_SOURCES 清单结构与已填值不变，仅澄清唯一配置落点——数据源一律只写 user-config.md「默认配置」的 DATA_SOURCES（升级保护区，永不覆盖）；resources/data-collection.md 收敛为纯机制说明（随升级覆盖，不再内置清单示例）。迁移动作：备份 user-config.md → CONFIG_VERSION 更新为 4，DATA_SOURCES 原样保留；若此前误把数据源写在 data-collection.md（升级后已被新版覆盖），请手动搬回 user-config.md。v4→v5 模板文件化：新增 templates/（内置模板，随升级更新）+ user-templates/（用户模板，升级永不覆盖）双目录机制，TEMPLATE 字段从「default/custom 二选一」升级为「模板名」语义（查模板顺序 user-templates/{名}.md → templates/{名}.md → default 兜底）。迁移动作：备份 user-config.md → 旧「📝 自定义模板」节的内容若与官方默认示例不同（用户改过）→ 写入 user-templates/custom.md，TEMPLATE: custom 保留（自动命中该文件）；若内容仍是官方示例（用户未改）→ 删除该节，TEMPLATE: custom 改回 default → CONFIG_VERSION 更新为 5。user-templates/ 目录已列入 .preserve 保护清单（升级永不覆盖）。v5→v6 DIR 单字段化（跨系统写法统一）：DIR: auto + DIR_MAC/DIR_WIN 双字段合并为单字段 DIR——不再支持 auto，直接写 ~/xxx（macOS/Linux，$HOME 亦可）或 %USERPROFILE%\xxx（Windows，~ 亦可）或绝对路径，~ 展开由 AI 执行时按当前系统完成。迁移动作：备份 user-config.md → DIR_MAC 的值移入 DIR（用户未改过则为 ~/reports），删除 DIR_MAC/DIR_WIN → CONFIG_VERSION 更新为 6；其余字段不变。v6→v7 画像六维化：ROLE 定位为岗位（职业方向），新增 POSITION（职位/职级）、INDUSTRY（所在行业）、COMPANY_TYPE（企业性质）、COMPANY_SIZE（公司总体规模）、TEAM_SIZE（团队规模）五字段与 COMPANY_NAME（公司名称，可选署名）——六维各影响内容一侧（岗位=写什么、行业=怎么说、职位=什么高度、性质=什么腔调、公司规模=什么语境、团队规模=怎么协作），词典新增行业/职位/性质/公司规模/团队规模五张词条表叠加取词。迁移动作：备份 user-config.md → ROLE 原值「职业名（工作内容）」保留职业名部分、括号内工作内容删除 → 补 POSITION: 工程师、INDUSTRY: 互联网、COMPANY_TYPE: 民企、COMPANY_SIZE: 中型、TEAM_SIZE: 小型、COMPANY_NAME: ''（空）默认值 → CONFIG_VERSION 更新为 7；用户有明确画像（如金融行业/国企）时按用户口述填实际值。

## 文档同步自检纪律（维护者必读）

修改本 skill 任一文件（SKILL.md / user-config.md / resources/*）后，必须 grep 全文核对相关关键词在各文件间一致（如章节名/字段名/效果参数改名时新旧词全仓核对，旧词零残留才算完成）。修改 HTML 效果必须同步更新 `resources/reference.html` 与 `disk-and-html.md` 对应描述，三者以 reference.html 为真相源；改完后互相 grep 关键参数确认对齐。

## 产物升级（回炉）

生成 HTML 时头部写版本戳 `<meta name="sf-template" content="weekly-report@6">`（模板升级时递增 @N 并同步 reference.html 与本文档）。用户说「升级旧产物/回炉旧页面/旧周报换新样式」时：扫落盘目录下本技能命名的 html，读版本戳筛出旧版（无版本戳或缺少 `<meta name="weekly-id">` 稳定 ID 的产物视为 v0 最旧版，一并进清单） → 列清单（文件/旧版本/手改状态——旧 html 正文与同目录 md 正文对比，不一致视为可能手改过）→ AskUserQuestion 选全部或部分 → 逐份升级：浅升级（仅 CSS/JS 变化）对旧页替换 `<style>` 块与交互脚本、正文内容原样保留；深升级（DOM 结构变化）从同目录 md 底稿按当前 reference.html 重建，先备份旧版 `.bak-时间戳` → 报告三段式：✅ 已升级清单 / ⚠️ 手改保留说明 / 🟡 失败项原因。模板改动分级：业务改动（板块/段落/标题体系）、数据格式改动（字段/存储结构）、页面改动（样式/布局/交互）任一发生即模板升级，版本戳 +1 并同步 reference.html 与本文档；纯措辞润色不 bump。每次生成 HTML 时顺扫落盘目录读版本戳：发现旧版产物主动告知「技能模板已升级至 vN，检测到 X 份旧版周报（vN-1 或无版本戳的历史产物），说『把我旧周报都升级成新样式』即可一键升级」，不让用户背触发语；同时附 2-5 条本次模板升级的可感知变化（一句话一条，如新增主题/修复样式/交互优化/新增板块），让用户知道值不值得升级。

## 🔧 报修处理流程（用户报页面问题时）

用户说「这个页面效果不对 / 布局乱了 / 有 UI 问题 / 样式错了 / 交互坏了」（常附截图或指出具体现象）→ 按以下流程处理，不以「重新生成一份」敷衍：

1. **立标准**：先 Read 本 skill 目录 `resources/reference.html`——它就是设计标准答案（布局/配色/交互全在代码里）
2. **找问题**：Read 用户那份问题 html 文件，与 reference 逐处比对（结构顺序 / CSS 变量 / 关键类名 / 交互 JS），定位跑偏处；用户给了截图则按截图现象反查
3. **修复**：以 reference 为准修复那份 html（只修跑偏处，不动正确内容；reference 与 html 不一致时以 reference 为准）
4. **自证**：Chrome headless 访问修复后页面截全页 PNG，Read 自查修复点恢复标准效果；用户给了问题截图时尽量复现同视角截图做前后对比
5. **汇报**：一句话说清问题根因 + 修复了什么 + 附截图；若根因在 reference.html 自身（生成结果与 reference 一模一样但仍有问题），顺修 reference.html 对应处并在汇报中说明「参考模板已同步修正」，避免下一份重蹈覆辙

## 规则速览

- 任务进度 5-15 点、每点 30-60 字；序号用中文顿号（1、2、3）
- 本周结论三句先行（最重要的结果/值得处理的变化/下周优先的动作，与 TL;DR 呼应不重复）；四段兜底写「暂无」；计划点带进度百分比与预估用时+完成标准（口述有时必写）；风险阻塞点四环（问题+影响+建议+责任与时间，第四环口述有时必写）
- 用时单位 X.XD（天，1D=8H），估算值注明「约」；落盘子目录名 = 当周最后一天（WEEK_END）日期
- 数字凡有对比基准必带；业务结果指标优先于提交统计；流水无主语、结论判断归因处允许「我」；落笔前五问自检（结论/基准/闭环/可验证/归属）
- 如实边界：无对比基准只写事实，禁用「大幅/显著/极大/卓有成效」等形容词；首创类表述仅在事实确凿时用；数据量大不自动视为成果；自我拔高表述须核实事证；报喜也报忧，评价中肯不迎合
- 页面主题五选一（tech 深蓝科技默认 / biz 浅色商务 / mono IDEA 黑亮 / light IDEA 白亮 / warm 温暖渐变）：THEME 配置定默认，右下角换肤坞随点随换
- 模板机制：TEMPLATE 是模板名；查模板顺序 user-templates/{名}.md → templates/{名}.md → default 兜底；用户模板存 user-templates/（文件名即模板名，升级不覆盖）
- 完整规则（聚合来源 / 纯文字模式 / 写作风格约束 / 使用提示）见 `resources/content-rules.md`


---

## 🔍 SkillForge 使用指引（整体咨询时触发）

当用户询问 **SkillForge 本身**（不是单个技能用法）——「skillforge 怎么用 / 使用说明 / 使用指引 / 是什么」「技能怎么安装 / 怎么升级 / 装了哪些技能 / 技能清单」「skill-forge ls / init / update 等命令怎么用」「技能安装器 / 技能锻造坊」等（中英文、近似说法均可，关键词可自由扩展）：
1. Read 同目录 `resources/skillforge-guide.txt` 全文，按其内容整理回答（命令与参数以 txt 为准，勿自行编造）
2. 用系统命令打开同目录 `resources/skillforge-guide.html`（macOS `open`，Windows `start`），让用户在浏览器看排版版
3. 用户只问单个技能怎么用时（如「日报怎么用」）不触发本指引，走本技能的使用说明
