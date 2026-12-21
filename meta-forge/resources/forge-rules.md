# 锻造规范（forge-rules）

造一个新技能要过的全部关口：澄清清单 → 结构规范 → 机制体系 → 验证环 → 仓库登记。本文档是 meta-forge 的规范真相源，SKILL.md 流程节点与 template/ 模板均与本文档对齐。

## 一、澄清清单（开造前必问）

以下问题未答清不动手：

1. **技能名**：英文短横线（如 daily-report），与目录名一致，2-4 个单词
2. **触发场景**：用户说什么话会触发？写进 description 的触发词；是否只在特定关键词出现时使用（如某内部平台专属技能）
3. **产出形态**：对话输出？落盘文件（哪些格式）？HTML？截图？浏览器打开？
4. **可配置项**：哪些行为用户会想改？→ 全部进 user-config.md
5. **是否含 HTML 输出**：是 → 必须建 reference 双轨机制（机制三）；模板路径默认 `resources/reference.html`，沿用历史别名（launch.html / cover-template.html / handoff-template.html）必须在 SKILL.md frontmatter 声明 `artifact-template: <路径>`——未声明的别名，体检与回炉均按缺模板处理；否 → 无此要求。**是 → 必做页面族选择**：按产出形态从「六、页面设计系统」选族，页面效果按族默认生成，用户不必重新描述页面效果
6. **页面是否有 localStorage 记忆**（含 HTML 时必问：主题/偏好/用户数据等）：是 → 机制六（多文件隔离）必植入
7. **产物类型**（含 HTML 时必问）：工具型——固定页面反复打开、数据累积（如提示词管理台），升级提示是体验关键；快照型/生成型——生成即归档（如日报/文章页），旧产物不再改。工具型 → 机制八「工具型产物版本自检」必植入
8. **归属**：入 SkillForge 仓库（需登记）还是独立技能（不登记）？
9. **页面打开方式**（含页面/HTML 产出的技能必问）：页面有「打开」场景吗？走本地 HTTP 服务（数据契约/写回，如提示词管理台）还是 file:// 直开（离线双击）？HTTP 服务类 → 机制九「星港接入」必植入（打开分支三步启动分流）；file:// 直开产物类 → 交付收尾附星港轻提示一句

## 二、结构规范（薄入口 + resources 拆分）

```
{skill-name}/
├── SKILL.md               # 薄入口：frontmatter + 生成流程 + 配置节 + 机制节 + 规则速览
├── user-config.md         # 用户可改配置（含 CONFIG_VERSION），升级永不覆盖
└── resources/             # 重内容按生成阶段拆分，一文件一职责
    ├── usage-guide.md     # 咨询应答原样输出源（必建）
    ├── skillforge-guide.txt   # SkillForge 使用指引 AI 朗读版（必建，从 meta-forge 复制）
    ├── skillforge-guide.html  # SkillForge 使用指引浏览器排版版（必建，从 meta-forge 复制）
    └── {阶段名}.md        # 每个生成阶段一份，独立可读、不互相引用
```

- **SKILL.md 只保留**：frontmatter（name/description/allowed-tools/disable-model-invocation）、生成流程总览（每步标注读哪个 resource；第 0 步固定为「读用户配置 → 先 Read user-config.md」，最后一步固定为「使用咨询 → 读 usage-guide.md 原样输出」）、配置节、配置版本机制节、文档同步自检纪律节、规则速览（3-5 条硬性规则）+ 末尾固定「SkillForge 使用指引（整体咨询时触发）」节
- **resources/ 一文件一职责**：按生成阶段拆分；每份独立可读，不互相引用；SKILL.md 流程节点标注 `读 resources/xxx.md`
- **咨询应答**：用户只问用法不要求生成时，读 resources/usage-guide.md 原样输出（首行标题按技能改为「XX使用指南」），不执行任何生成动作
- **SkillForge 指引内置（必建）**：每个锻造出的技能必须让用户能问 SkillForge 整体用法——①resources/ 必含 `skillforge-guide.txt`（AI 朗读版）与 `skillforge-guide.html`（浏览器排版版）两份，从 meta-forge 自身 resources/ 原样复制；②SKILL.md 末尾固定追加「SkillForge 使用指引（整体咨询时触发）」节：用户问「skillforge 怎么用 / 使用说明 / 技能怎么安装 / 怎么升级 / 装了哪些技能 / 技能清单 / skill-forge 命令怎么用」等（中英文近似均可，关键词可自由扩展）→ Read 同目录 `resources/skillforge-guide.txt` 全文整理回答（命令与参数以 txt 为准，勿自行编造）+ 用系统命令打开同目录 `resources/skillforge-guide.html`（macOS `open`，Windows `start`）；用户只问单个技能用法（如「日报怎么用」）不触发，走 usage-guide.md

## 三、机制体系（缺一不可）

### 机制一：CONFIG_VERSION 钥匙（配置版本机制）

- user-config.md 的 yaml 块含 `CONFIG_VERSION: N`（初始 1），注释写明用途
- SKILL.md 含「配置版本机制（升级保护）」节，声明当前版本 + 升级闭环（不要默默改写）
- 配置结构变化（增/删/改名键）时：CONFIG_VERSION 递增 1，SKILL.md 该节写明迁移规则
- 双层校验：CLI update 比对官方/本地版本做备份+询问；AI 每次执行时自检版本，不一致按升级闭环处理

**升级闭环（5 步，所有技能统一走这个流程）**：

1. **检测**：发现 CONFIG_VERSION 不一致（本地旧、官方新），读取本地 user-config.md 与官方模板，列出差异清单（新增/删除/修改/冲突四类）
2. **列差异清单给用户确认**：按字段分类列出（✅新增 / 🗑️删除 / 📝形式变化 / ⚠️冲突项），用 AskUserQuestion 问「按此方案应用？」（全部应用 / 只应用部分 / 取消），**等用户确认后再动手**
3. **应用**：确认后先把本地旧 user-config.md 备份为 `user-config.bak-<时间戳>.md`，再按确认后的清单改写；保留用户自定义字段（DIR/PORT/THEME 等），用官方值更新 CONFIG_VERSION
4. **前后对比给用户看**：改写完成后，把「改前备份 vs 改后新文件」的 diff 展示给用户（按字段分组，标注 ✅保留 / 🔄更新 / ➕新增 / 🗑️删除），让用户确认没问题
5. **清理备份**：用户确认 diff 无误后，问一句「旧配置备份 <路径> 可以删了吗？」——用户说删才删；用户没说就保留，不主动删

**配套规则**：
- 保护用户自定义字段（DIR/PORT/PAGES_DIR/SERVER_DIR/HTML_DIR/HOST/AUTO_OPEN/THEME/LOGO/LAUNCH 等），必须保留本地值
- CONFIG_VERSION 用官方值（版本钥匙，不能保留旧版）
- 不动「📝 自定义说明」节（用户手写的说明文字一律不碰）
- 不主动删字段（upstream 已删除的字段，先列给用户看，确认后再删）

- **无法迁移项处理**（值域失效 / 语义漂移 / 数据不兼容）：三绝不——绝不静默（无法迁移项停下问，不猜值）、绝不丢失（旧值永远在 .bak-时间戳）、一次说清（升级报告三段式：⚠️ 版本与备份路径 / ✅ 已自动迁移清单 / 🟡 无法迁移项逐条附原因+影响+建议替代）；随后 AskUserQuestion 三选项（A 用建议值 / B 用户给新值 / C 保持旧配置——不更新 CONFIG_VERSION，每次执行再提醒）；报告必附回滚一句话；数据文件迁移前先复制 .bak-时间戳，能映射则映射、不能则写兼容层或留备份提示手动整理
- 禁止在未声明版本变更的情况下静默修改配置语义

### 机制二：user-config 抽离（配置出站）

- 用户可能改的一切配置（目录/格式/开关/角色/模板）全部放进 user-config.md，SKILL.md 只在第 0 步引用，不内嵌配置值
- user-config.md 头部写「升级技能时本文件不会被覆盖」+ .upstream 对照说明
- CLI 层：user-config.md 常驻保护（升级永不覆盖）+ 官方新配置另存 .upstream 对照
- 用户内容节宣导（user-config.md 含自定义模板等非 yaml 内容节的技能）：SKILL.md 配置节显式点名用户内容节为升级保护区（「改这里升级永不覆盖；官方内置版更新另存 .upstream 对照」）；配置版本机制节含模板保全声明（「迁移只动 yaml 块字段、用户内容节原样保留一字不碰」）；resources/ 下内置规则随升级覆盖，用户内容一律只写 user-config.md
- **本地目录配置统一规范**（本地路径类配置，如 DIR/落盘根目录）：一律「单字段 + 跨系统注释」——只写一个字段（如 `DIR: ~/xxx`），注释一次说清：macOS/Linux 写 ~/xxx（$HOME 亦可），Windows 写 %USERPROFILE%\xxx（~ 亦可），绝对路径均可；并注明**谁负责展开 ~**：有脚本的注明「由 XX 脚本展开」（脚本内 os.path.expandvars + Path.home() 兜底），纯 AI 流程的注明「AI 执行时按当前系统展开 ~」。禁止 `DIR: auto + DIR_MAC/DIR_WIN` 双字段写法（配置面冗余、用户要记两行）。注意与 DATA_SOURCES 清单内 mac/win 双键区分：那是「同一数据源在两台机器各自路径」（每台机器各自取值），语义不同不在此规范内

### 机制三：reference 双轨（仅含 HTML 输出的技能）

- 模板判定按声明不按文件名：默认 `resources/reference.html`；沿用历史别名必须在 SKILL.md frontmatter 声明 `artifact-template: <路径>`，未声明即按缺模板处理（文件名自由、声明强制）
- resources/reference.html = 定稿样式真相源；SKILL.md 与样式文档的样式描述只是参数解释与禁止项
- 生成 HTML 必须先 Read reference.html 与样式文档两份，以 reference.html 为骨架模板逐处替换数据
- 修改 HTML 效果必须同步更新 reference.html + 样式文档描述，禁止只改一处；改完互相 grep 关键参数确认对齐
- 铁律写入样式文档首段：「Reference 铁律（最高优先）」
- 入场动画兜底：reference.html 含滚动入场动画（IntersectionObserver + JS 门控初始隐藏）时，脚本必须带 2s 兜底 setTimeout 强制全显（`.rv:not(.in)` 模式或等价代码）——IO 不触发的环境（headless 截图 / 打印预览 / PDF 导出 / 嵌入式 webview）卡片不得永久隐藏

### 机制四：文档同步自检纪律

- 修改技能任一文件（SKILL.md / user-config.md / resources/*）后，必须 grep 全文核对相关关键词在各文件间一致（章节名/字段名/效果参数改名时新旧词全仓核对，旧词零残留才算完成）
- 写入 SKILL.md「文档同步自检纪律（维护者必读）」节

### 机制五：.preserve 保护清单（条件植入）

- 技能含「用户可改的官方文件」（半定制资产：设计系统、模板底稿等，SKILL.md 会引导用户直接修改）时，在技能目录放 `.preserve` 清单（每行一个文件名，# 注释）
- CLI 升级时清单内文件永不覆盖；官方版内容有更新时另存 `.upstream` 对照，供手动合并
- 纯官方资源（resources/ 下 AI 只读不改的文件）不进清单；user-config.md 由 CLI 内置名单保护，无需声明
- **判定三问（任一为「是」才进清单）**：① SKILL.md 是否引导用户直接改这个文件（而不是改 user-config.md）？② 用户改过之后，官方升级是否必须保留用户版本？③ 它是否不是 `resources/` 下的纯官方只读资源？——只有 ①② 为是且 ③ 成立才进清单；拿不准时按「不进」处理，宁可少保护也不要制造空壳约定

### 机制六：多文件隔离（HTML 产出技能，页面有 localStorage 记忆时必植入）

背景坑：Chrome/Safari 下 file:// 与 localhost 共享同源存储，所有本地文件共用一块 localStorage 与 IndexedDB 命名空间——固定键名/固定库名会让用户多份产物互相串台（B 份凭空继承 A 份的分组/收藏，比主题串台严重得多）；路径命名空间可隔离，但文件改名/移动后键变、数据全丢。

- 偏好类（主题等轻量记忆）与用户数据类（收藏/分组/排序等业务数据）一律用「内嵌稳定 ID 命名空间」：每份 HTML 生成时头部内嵌全局唯一 ID（`<meta name="<前缀>-id" content="<UUID>">`，ID 必须用 `crypto.randomUUID()` 生成标准 UUID v4（8-4-4-4-12 十六进制），禁止手写变体、禁止沿用占位与旧值；落盘写文件前顺扫落盘目录下本技能命名的 html 读各 id meta 查重，撞号重掷至不重复），localStorage 键与 IndexedDB 数据库名均以该 ID 命名（键形如 `<前缀>:<ID>-<键名>`，库名形如 `<前缀>-db-<ID>`，键名禁止裸通用词 theme/settings/data/tab）
- 稳定 ID 与文件路径解耦：文件改名/移动目录 ID 不变 → 数据不丢；多份产物 ID 互异 → 永不串台；复制文件副本继承同 ID = 同一身份共享数据（语义如实写入 SKILL.md 与样式文档：要独立身份需重新生成新 ID，禁止复制文件冒充新产物）
- **绝对禁止「固定键最近快照兜底」双键模式**：固定键在 file:// 同源下全局共享，A 写快照 B 兜底读到 → 必然串台（真实教训：prompt-pouch 曾因此 B 份继承 A 份分组/收藏，报障后改内嵌 ID）
- 旧版数据迁移桥：新 ID 键读不到时一次性读旧版路径键（`旧前缀:路径-键`）迁入 ID 键；旧固定键/旧固定库数据归属不明，禁止迁入
- 命名空间变量声明位置 = 所有使用它的代码块的**公共作用域**：页面含多个独立 `<script>`/IIFE 时，每个作用域各自声明（IIFE 内的 var 是局部变量，IIFE 外够不到；引用不可见会 ReferenceError、被 catch 静默吞掉 → 机制静默失效）
- 页面执行层自愈：HTML 内嵌 JS 启动时校验 id meta——非法或缺失（占位残留 / 手写变体 / 误沿用旧值）时按路径键（`'sf-heal:' + location.pathname`）自愈为 crypto.randomUUID() 标准 v4 并回写 meta，console.warn 显性报警；路径键持久化保证同文件跨打开稳定复用（避免每次打开换新键丢记忆）；合法 UUID 原样放行（复制文件副本 = 同一身份共享数据，是特性）

### 机制七：零侵权、脱敏与离线纪律（HTML 产出技能必植入）

- 字体白名单：Roboto + Source Han Sans SC（商用免费）或系统字体栈；品牌字体（PingFang/YaHei/苹方/雅黑/apple-system 等）在 CSS 与 HTML 全文零出现
- 禁止 CDN 与外部网络引用（@import、外链 CSS/JS/图片/网络字体），页面必须离线双击可开；确需外部库（如 echarts）时声明唯一例外 + 加载失败降级提示（data-off 文字），其余零外部依赖
- 交付前跑字体扫描 grep 验证（品牌字体零残留才算通过）
- 示例数据脱敏：页面演示数据与技能文档示例零真实身份——项目名/人名/公司名/平台名/本机路径一律通用占位（示例项目、张工/李工、点评平台、~/reports 等），页脚署名统一 GENERATED BY AI TEAM，禁止真实团队名/项目名

### 机制八：产物升级与回炉（HTML 产出技能必植入）

- 产物版本戳：生成 HTML 时头部写 `<meta name="sf-template" content="<技能名>@N">`（N 为模板版本，初版 1）；模板升级时递增 N 并同步 reference.html 与 SKILL.md「产物升级（回炉）」节；检测双标记：版本戳 + 稳定 ID meta——无版本戳或缺少 `<前缀>-id` meta 的产物一律视为 v0 最旧版，必须进升级清单
- 数据真相源：md/txt 与 html 同落盘，md 全文为内容底稿，html 永远可从 md 重建
- 两级升级：浅升级（CSS/JS 变化、DOM 结构不变）→ 对旧页替换 <style> 块与交互脚本、正文原样保留；深升级（DOM 结构变化）→ 从同目录 md 底稿重生成，先备份旧版 .bak-时间戳（滚动上限：旧页 .bak 只留最近 3 份、超出删旧）
- 用户数据类细则（IndexedDB 数据按稳定 ID 命名空间存取的技能）：深升级重建必须沿用原页稳定 ID meta 值（换 ID = 数据失联，重建后原收藏/分组照旧读回）；<DATA_DIR> 数据文件一概不动
- 回炉交互：用户说「升级旧产物/回炉」→ 扫落盘目录读版本戳筛旧版（无版本戳或缺少稳定 ID meta 的产物视为 v0 最旧版，一并进清单） → 列清单（文件/旧版本/手改状态：旧 html 正文与 md 正文对比，不一致视为可能手改）→ AskUserQuestion 选全部或部分 → 逐份升级 → 报告三段式（✅ 已升级 / ⚠️ 手改保留 / 🟡 失败项原因）
- 版本递增判定：模板业务改动（板块/段落/标题体系）、数据格式改动（字段/存储结构）、页面改动（样式/布局/交互）任一发生即模板升级，版本戳 +1 并同步 reference.html 与 SKILL.md「产物升级（回炉）」节；纯措辞润色不 bump
- 主动提示（快照型/生成型产物——生成即归档，如日报/文章页）：每次生成 HTML 时顺扫落盘目录读版本戳；发现低于当前模板版本的旧产物，主动告知——标准文案：「📦 XX模板已升级至 vN，检测到 X 份旧版产物。想换新的话，复制下面这句话发给 AI 即可（正文保留、样式换新）：」，随后用代码块输出 `把我旧XX都升级成新样式`（XX=产物名）供一键复制，不让用户背触发语（默认升级落盘目录全部旧版产物；只想升某目录就说「把 <目录> 的旧XX升级成新样式」）
- 工具型产物版本自检（固定页面反复打开、数据累积的技能——如提示词管理台，澄清清单确认工具型时必植入）：每次调用本 skill（生成/初始化/维护/取用/打开）先静默自检——读目标页面版本戳与 reference.html 当前版比对（两行 meta、零网络、不碰数据），结果只影响「提示」不影响「执行」，版本旧也绝不拒绝或推迟本次任务。提示分场景：打开场景主动问（起服务前 AskUserQuestion：A 升级后打开（推荐）——走回炉流程、沿用原页稳定 ID meta 值、数据文件一概不动；B 直接打开旧版——本次会话不再询问；询问时附更新点清单：检索 CHANGELOG 相关条目 + 版本差区间归纳 2-5 条用户可感知变化，一句话一条）；维护/取用场景照常执行、收尾报告轻提示——标准文案：「📦 XX页面还是旧版（@N，当前 @M）。想换新的话，复制下面这句话发给 AI 即可（页面换新、数据不动）：」，随后用代码块输出 `升级XX页面`（XX=技能名）供一键复制（想升本地所有旧版就说「升级所有旧版XX页面」，只升某目录就说「升级 <目录> 的XX页面」），不弹问不打断；用户拒绝过升级则本次会话静默；触发语带「页面」二字区分升级对象（本地页面 vs 技能包），用户只说「升级XX」未指明对象 → 一句话确认后执行。打开场景 AskUserQuestion 问题文案末尾附一句：选「直接打开旧版」也没关系，之后想升级随时复制「升级XX页面」发给 AI 即可。SKILL.md 执行流程第 0 步后固定写「版本自检（静默前置，全时机）」步骤
- 备份滚动上限：一切重复性 .bak-时间戳 留档（AI 代笔写回前备份、回炉/报修旧页备份）按时间戳滚动只留最近 3 份、超出删旧；一次性结构迁移档不滚（迁移只发生一次，留档永久保留）；SKILL.md 对应节点写明滚动规则

### 机制九：星港接入（页面打开类技能必植入）

- 背景：星港（launchpad，SkillForge 技能）是本地服务统一入口——用户装一次、双击桌面图标即可一个入口开完全部技能页面，不依赖 AI。宿主 AI 在技能「打开页面」时须星港优先：本地有星港就用星港，没有才用自己的服务
- 打开分支三步启动分流（HTTP 服务类技能——页面经本地 HTTP 服务访问、含数据写回）：① 读 `~/forge-pages/.lp-running.json` → 存在且 `http://127.0.0.1:<port>/api/services` 返回 200 → 星港在运行，从返回 JSON 找目标技能 entry 直接 open；② 状态文件失效但已装星港（存在 launchpad/SKILL.md）→ `python3 launchpad.py --open` 起之再 open entry；③ 未装星港 → 降级路径自己起服务，收尾轻提示一次「说『装星港』即可统一入口」
- 检测协议唯一真相源：launchpad 技能 SKILL.md 与 resources/serve-spec.md（锻造时引用协议、不复制全文，协议升级以真相源为准）
- 轻提示（file:// 直开产物类技能——生成 HTML 即归档）：交付收尾报告附一句「装了星港以后双击桌面图标一个入口开完全部技能页面，说『装星港』即可」；轻提示纪律：同一会话内最多提示一次，用户说不用则静默
- 局域网共享例外：用户要手机访问（服务须绑 0.0.0.0）时跳过星港分流（星港委派子进程绑 127.0.0.1），走各自局域网模式

### 机制十：星港挂载配置（LAUNCH，新建技能必植入）

- 背景：星港启动时动态扫描所有已安装技能的 user-config.md，按 `LAUNCH` 字段决定挂载方式——不再硬编码
- user-config.md yaml 块必须带一个字段：

| 字段 | 取值 | 说明 |
|---|---|---|
| `LAUNCH` | `skill` | 技能型：本身是 UI 工具（如锦囊），挂到星港「技能区」 |
| `LAUNCH` | `artifact` | 产物型：生成 HTML 产物（如日报），挂到星港「产物架」 |
| `LAUNCH` | `none` | 不挂星港（只存数据/文档，无 UI） |

- 判定规则：
  - 技能本身是 UI 工具（打开后是管理台/仪表盘，如锦囊/船坞/谋定）→ `LAUNCH: skill`
  - 技能生成 HTML 产物（日报/周报/文章装裱/交接快照）→ `LAUNCH: artifact`
  - 技能只存数据/文档（spec-doc2spec/release-notes）→ `LAUNCH: none`
- 默认值：新建技能时默认 `LAUNCH: none`，AI 按技能类型改

## 四、验证环（交付前全过，偏差必被发现）

### A. 静态门禁（grep 自动核验，逐项过）

1. frontmatter：name 与目录名一致且非占位符 skill-name；description 含触发词
2. resource 引用可达：SKILL.md 每个 `读 resources/xxx.md` 的文件真实存在
3. 配置标准：user-config.md 含 CONFIG_VERSION: 1 + 头部「升级不会被覆盖」声明 + .upstream 对照说明；SKILL.md 无内嵌配置值
4. 机制节齐全：配置节 / 配置版本机制节 / 自检纪律节 / usage-guide 接线
5. 半定制资产已声明：含设计系统/模板底稿时 .preserve 清单存在且列全
6. 旧词零残留：全文 grep 无占位符、无废弃字段名
7. 多文件隔离（含 HTML 且页面有 localStorage 记忆的技能）：grep 所有 localStorage.setItem/getItem/removeItem 与 indexedDB.open——键名全部带命名空间拼接（内嵌 ID）、固定键/固定库零残留；HTML 头部含内嵌 ID meta 标签且 content 为合法 UUID v4（8-4-4-4-12 十六进制），占位 REF-* 残留视为失败
8. 字体零侵权（含 HTML 的技能）：grep 品牌字体（PingFang/YaHei/苹方/雅黑/apple-system 等）零出现
9. 语言一致：正文中文；技术术语保留原文
10. 示例数据脱敏：全文 grep 无真实项目名/人名/公司名/平台名/本机路径（/Users/具体用户名、~/SmartDeveloper 等）；页脚署名 GENERATED BY AI TEAM
11. 产物版本戳（含 HTML 的技能）：模板文件（`artifact-template` 声明路径，未声明取 resources/reference.html）头部含 `<meta name="sf-template" content="<前缀>@N">`（N≥1；前缀默认=技能名，历史别名须在 frontmatter 用 `artifact-stamp-prefix:` 登记）；SKILL.md 含「产物升级（回炉）」节且判定含无版本戳/无稳定 ID meta 视为 v0 最旧版
12. 版本递增与主动提示（含 HTML 的技能）：SKILL.md 回炉节含版本递增判定（业务/数据格式/页面改动均 bump）与主动提示语（顺扫旧产物 + 告知触发语）
13. 工具型产物版本自检（工具型技能）：SKILL.md 执行流程含「版本自检（静默前置，全时机）」步骤（静默比对版本戳、零网络不碰数据、结果只影响提示不影响执行）+ 场景分级提示（打开主动问/维护取用一句话/拒绝会话静默）
14. 星港挂载配置：user-config.md yaml 块含 `LAUNCH` 字段（skill/artifact/none）
15. 入场动画兜底（含 HTML 且含滚动入场动画的技能）：reference.html 含 2s 兜底强制全显代码（`.rv:not(.in)` 模式或等价），确保 headless 截图 / 打印预览内容全显
16. 执行层自愈块（含 HTML 且页面有 localStorage 记忆的技能）：HTML 内嵌 JS 含 id meta 校验——非法或缺失（占位残留 / 手写变体 / 误沿用旧值）时按路径键（`sf-heal:` + location.pathname）自愈为 crypto.randomUUID() 标准 v4 并回写 meta，console.warn 显性报警
17. 用户内容节宣导（user-config.md 含自定义模板等用户可改内容节的技能）：SKILL.md 配置节点名用户内容节为升级保护区 + 配置版本机制节含模板保全声明（迁移只动 yaml 块字段、用户内容节原样保留）
18. 备份滚动上限（含 AI 代笔/回炉备份的技能）：SKILL.md 写回备份节点与回炉节点含滚动上限声明（.bak-时间戳 留最近 3 份、超出删旧）
19. 星港接入（页面打开类技能）：HTTP 服务类技能 SKILL.md 打开分支含三步启动分流（状态文件探测 → 已装起之 → 未装降级+轻提示）；file:// 产物类技能交付报告节含统一轻提示语

### B. 运行时实测（含 HTML 的技能必做，Playwright headless channel="chrome"）

1. 页面加载零 JS 错误（pageerror 监听 + 控制台检查）
2. 关键交互实测：主题/状态切换 → localStorage 键带路径 → 刷新恢复
3. 多文件隔离实测：复制 HTML 到第二路径（用户数据类改成换 ID）→ 两份各自读写键互不干扰；用户数据类加测：同 ID 文件移动到新目录 → 数据保留
4. 截图验证：headless 全页截图内容完整（标题 / 关键卡片 / 区块可见），入场动画兜底后内容全显；截图空白即失败（真实教训：入场动画无兜底 → headless 截图空白）
5. 自愈实测（页面有 localStorage 记忆的技能）：把 id meta 改坏（占位值或删除）→ 重新打开页面 → meta 自愈为合法 v4 + console.warn 报警 + localStorage 记忆经路径键恢复（不丢）

### C. 验证证据（交付报告必附）

- 静态门禁逐项结果 + 运行时实测摘要（键名样例 / 刷新恢复结果 / 隔离结果）
- 任一未过：修复后重跑整个验证环，禁止跳过直接交付；验证发现的偏差必须回修机制与文档后重新验证

## 五、仓库登记（技能入 SkillForge 时）

1. README.md「技能分类」表：有对应分类则收录，无则新增分类行（分类只按「最终产出」归类，一个技能只归一类）
2. README.md「技能清单」表：新增一行（技能 / 分类 / 目录 / 一句话说明）
3. cli.js 的 CATEGORIES 数组：同步登记（name/en/skills），与 README 分类表一致
4. README「目录结构」图：按需补新技能目录
5. 登记后跑 `skill-forge ls` 验证技能出现在正确分类下
6. package.json 的 files 数组：补技能目录名——npm 包内容遗漏教训（1.0.5 曾漏 monthly-report/meeting-minutes/quarterly-report 三技能，装包却无技能）；登记后跑 `npm pack --dry-run` 验证新技能目录出现在包内容清单中


## 六、页面设计系统（页面族参考）

含 HTML 输出的新技能，页面效果默认按「页面族」生成：族内视觉风格、布局骨架、交互组件默认生效，用户不必每次重新描述页面效果。澄清清单第 5 项确认含 HTML 输出时必做页面族选择——按产出形态对号入座；拿不准时列 2-4 族候选（附一句话气质描述）用 AskUserQuestion 问用户，不替用户做有风格争议的决定。

### 页面族总览

| 页面族 | 代表技能（真相源） | 适用形态 | 核心特征 |
|:---|:---|:---|:---|
| 报告卡片族 | daily/weekly/monthly/quarterly/annual-report、meeting-minutes、team-report-collector（真相源 annual-report 的 reference.html） | 汇报类内容页（日报/周报/月报/季报/年报/会议纪要） | 四层科技氛围背景 + 内容卡片带细纹 + 右下角主题换肤坞 + 顶部大标题区（hero 式，非 sticky 管理栏） |
| 管理台族 | launchpad、prompt-pouch、prompt-coach、workdock（标题栏交互真相源 launchpad 的 launch.html；滚动隐藏+锚点导航完整范例 prompt-coach 的 reference.html） | 工具台/管理台/仪表盘（高频操作、需快速跳转） | sticky 标题栏 + 滚动隐藏/呼出 + 锚点导航 + 回顶按钮 + 主题换肤坞 + 页面与数据分离 |
| 长文排版族 | article-to-html | 文章/文档排版页 | 思源黑体+Roboto 双字体白名单锁死（零侵权纪律）+ 封面 hero + 章节 section 730px 统一宽 |
| 海报族 | one-pager | 一页纸海报/金句卡 | 一屏纵向排版 + 32 布局模板 + 25 配色 + ?shot PNG 截图 |
| 数据看板族 | mentor | 行情/监控/数据密集看板 | 多主题换肤坞 + 多区块锚点导航 + 表单写回 JSON + 响应式手机端 |

特殊产物（commit-heatmap 热力图、deck-stage/magic-deck 幻灯片、memory-recap 交接快照）不归族，按各自 reference.html 生成。

### 族内通用组件规格（跨族复用，生成时照搬）

**1. 标题栏滚动隐藏/呼出（管理台族标配；真相源 launchpad @92，prompt-coach @6 已实测）**

CSS：

```css
header{position:sticky;top:0;z-index:30;transition:transform .28s cubic-bezier(.4,0,.2,1)}
header.hd-hide{transform:translateY(-100%)}
@media (prefers-reduced-motion:reduce){header{transition:none}}
```

JS：

```js
(function(){
  var hd = document.querySelector('header');   /* 按页面实际标题栏选择器改（如 .top） */
  if (!hd) return;
  var lastY = 0, ticking = false;
  function update(){
    var y = window.scrollY || document.documentElement.scrollTop;
    if (y <= 16){ hd.classList.remove('hd-hide'); }                    /* 回顶强制显示 */
    else if (y > lastY + 6 && y > 80){ hd.classList.add('hd-hide'); }  /* 下滑滑出 */
    else if (y < lastY - 6){ hd.classList.remove('hd-hide'); }         /* 上滑呼出 */
    lastY = y; ticking = false;
  }
  window.addEventListener('scroll', function(){
    if (!ticking){ ticking = true; requestAnimationFrame(update); }
  }, { passive: true });
})();
```

行为规格：下滑连续超 6px 且页面已滚过 80px → 滑出；上滑（<lastY-6）→ 立即呼出；回顶（y≤16）→ 强制显示；rAF 节流 + passive 监听；reduced-motion 降级关闭过渡。

**2. 回顶按钮（管理台族标配）**：右下角悬浮圆钮；scrollY>600 显示；点击平滑滚回顶部。

**3. 主题换肤坞（报告卡片族/管理台族标配）**：右下角 4-5 个色点；点击切 html[data-theme]；localStorage 记忆（键带内嵌 ID 命名空间，机制六）；页面内置多套主题时坞点只放常用 4-5 个。

**4. 四层科技氛围背景（报告卡片族标配，管理台族可选）**：grid 网格 + stars 星点 + scanlines 扫描线 + beams 光带；固定定位铺满视口；正文容器 z-index 置上。

**5. 锚点导航（管理台族区块多时标配）**：标题栏 nav.anchors 区块快跳；scroll 监听高亮当前区块（.on）；跳转后区块顶部留出标题栏高度余量。

**6. 浏览器标签 favicon（全部含 HTML 技能标配）**：head 内 `<link rel="icon" href="data:image/svg+xml,%7BURL 编码 SVG%7D">` 内联零请求（SVG 里 `<`→`%3C`、`>`→`%3E`、`#`→`%23`、引号转单引号、压缩单行）。选择规则：

1. 页面有专属图形 logo（锦囊袋/教练哨/灯塔/火箭等）→ logo 简化版画在圆形背景内
2. 报表族（日报/周报/月报/季报/年报/会议纪要）→ 按周期选图案（下表）
3. 其余无特别要求 → 公共默认「折角文档纸」图标，data URI 直接复制

统一骨架（viewBox 0 0 48 48，中央图案在 48 坐标内绘制）：圆形深蓝渐变背景（#14305e→#0a1929 对角渐变）+ 青色描边圈（#38bdf8 宽 2.5）+ 2 个星点（金 #f7d9a0 左上 15,13 r1、青 #7dd3fc 右上 34,15.5 r0.8，低透明度）；中央图案用页面主题色系（tech 青 #0ea5e9/#38bdf8 + 金 #e8b04b/#f7d9a0 + 白 #eaf6ff）。

**公共默认图标（折角文档纸 + 三条文字线）**：

<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E %3Cdefs%3E %3ClinearGradient id='b' x1='0' y1='0' x2='1' y2='1'%3E %3Cstop offset='0' stop-color='%2314305e'/%3E%3Cstop offset='1' stop-color='%230a1929'/%3E %3C/linearGradient%3E %3C/defs%3E %3Ccircle cx='24' cy='24' r='21.5' fill='url(%23b)' stroke='%2338bdf8' stroke-width='2.5'/%3E %3Ccircle cx='15' cy='13' r='1' fill='%23f7d9a0' opacity='.75'/%3E %3Ccircle cx='34' cy='15.5' r='.8' fill='%237dd3fc' opacity='.55'/%3E %3Cg%3E %3Cpath d='M14.5 12 h14.5 l5 5 v19 h-19.5 z' fill='%23eaf6ff' stroke='%230ea5e9' stroke-width='1.3' stroke-linejoin='round'/%3E %3Cpath d='M29 12 v5 h5' fill='%23b8d4ef' stroke='%230ea5e9' stroke-width='1.3' stroke-linejoin='round'/%3E %3Cline x1='18' y1='22.5' x2='30' y2='22.5' stroke='%230ea5e9' stroke-width='1.6' stroke-linecap='round'/%3E %3Cline x1='18' y1='26.5' x2='30' y2='26.5' stroke='%2338bdf8' stroke-width='1.6' stroke-linecap='round' opacity='.8'/%3E %3Cline x1='18' y1='30.5' x2='25' y2='30.5' stroke='%2338bdf8' stroke-width='1.6' stroke-linecap='round' opacity='.55'/%3E %3C/g%3E %3C/svg%3E">

**报表族周期图案**（同骨架替换中央图案，data URI 供直接复制）：

| 周期 | 图案 | 画法要点 | data URI |
|:---|:---|:---|:---|
| 日报 | 金色太阳 | 径向渐变金盘 r8（#fdf3d3→#e8b04b）+ 8 根金光芒短线（外伸 4、45° 间隔） | <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E %3Cdefs%3E %3ClinearGradient id='b' x1='0' y1='0' x2='1' y2='1'%3E %3Cstop offset='0' stop-color='%2314305e'/%3E%3Cstop offset='1' stop-color='%230a1929'/%3E %3C/linearGradient%3E %3C/defs%3E %3Ccircle cx='24' cy='24' r='21.5' fill='url(%23b)' stroke='%2338bdf8' stroke-width='2.5'/%3E %3Ccircle cx='15' cy='13' r='1' fill='%23f7d9a0' opacity='.75'/%3E %3Ccircle cx='34' cy='15.5' r='.8' fill='%237dd3fc' opacity='.55'/%3E %3Cg%3E %3Cg stroke='%23f7d9a0' stroke-width='2.2' stroke-linecap='round'%3E %3Cline x1='24' y1='5.5' x2='24' y2='9.5'/%3E %3Cline x1='24' y1='38.5' x2='24' y2='42.5'/%3E %3Cline x1='5.5' y1='24' x2='9.5' y2='24'/%3E %3Cline x1='38.5' y1='24' x2='42.5' y2='24'/%3E %3Cline x1='10.9' y1='10.9' x2='13.7' y2='13.7'/%3E %3Cline x1='34.3' y1='34.3' x2='37.1' y2='37.1'/%3E %3Cline x1='37.1' y1='10.9' x2='34.3' y2='13.7'/%3E %3Cline x1='13.7' y1='34.3' x2='10.9' y2='37.1'/%3E %3C/g%3E %3Cdefs%3E %3CradialGradient id='sun' cx='42%25' cy='38%25' r='60%25'%3E %3Cstop offset='0' stop-color='%23fdf3d3'/%3E%3Cstop offset='1' stop-color='%23e8b04b'/%3E %3C/radialGradient%3E %3C/defs%3E %3Ccircle cx='24' cy='24' r='8' fill='url(%23sun)'/%3E %3C/g%3E %3C/svg%3E"> |
| 周报 | 日历页 | 白圆角矩形 19×24（#eaf6ff）+ 顶部青色头条（#0ea5e9）+ 2 金挂环 + 7 青日期点 + 1 金「今日」圈 | <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E %3Cdefs%3E %3ClinearGradient id='b' x1='0' y1='0' x2='1' y2='1'%3E %3Cstop offset='0' stop-color='%2314305e'/%3E%3Cstop offset='1' stop-color='%230a1929'/%3E %3C/linearGradient%3E %3C/defs%3E %3Ccircle cx='24' cy='24' r='21.5' fill='url(%23b)' stroke='%2338bdf8' stroke-width='2.5'/%3E %3Ccircle cx='15' cy='13' r='1' fill='%23f7d9a0' opacity='.75'/%3E %3Ccircle cx='34' cy='15.5' r='.8' fill='%237dd3fc' opacity='.55'/%3E %3Cg%3E %3Ccircle cx='18' cy='10.5' r='1.3' fill='none' stroke='%23f7d9a0' stroke-width='1.6'/%3E %3Ccircle cx='30' cy='10.5' r='1.3' fill='none' stroke='%23f7d9a0' stroke-width='1.6'/%3E %3Crect x='14.5' y='12' width='19' height='24' rx='2.5' fill='%23eaf6ff'/%3E %3Cpath d='M14.5 18.5 h19 v3 h-19 z' fill='%230ea5e9'/%3E %3Cg fill='%230ea5e9'%3E %3Ccircle cx='18' cy='25' r='1.15'/%3E%3Ccircle cx='22.4' cy='25' r='1.15'/%3E %3Ccircle cx='26.8' cy='25' r='1.15'/%3E%3Ccircle cx='31.2' cy='25' r='1.15'/%3E %3Ccircle cx='18' cy='29.4' r='1.15'/%3E%3Ccircle cx='22.4' cy='29.4' r='1.15'/%3E %3Ccircle cx='26.8' cy='29.4' r='1.15'/%3E%3Ccircle cx='31.2' cy='29.4' r='1.15'/%3E %3Ccircle cx='18' cy='33.8' r='1.15'/%3E%3Ccircle cx='22.4' cy='33.8' r='1.15'/%3E %3C/g%3E %3Ccircle cx='26.8' cy='33.8' r='1.7' fill='none' stroke='%23e8b04b' stroke-width='1.4'/%3E %3C/g%3E %3C/svg%3E"> |
| 月报 | 月牙 | 金圆 r9 用偏移圆 mask 相减成月牙 + 青星点 | <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E %3Cdefs%3E %3ClinearGradient id='b' x1='0' y1='0' x2='1' y2='1'%3E %3Cstop offset='0' stop-color='%2314305e'/%3E%3Cstop offset='1' stop-color='%230a1929'/%3E %3C/linearGradient%3E %3C/defs%3E %3Ccircle cx='24' cy='24' r='21.5' fill='url(%23b)' stroke='%2338bdf8' stroke-width='2.5'/%3E %3Ccircle cx='15' cy='13' r='1' fill='%23f7d9a0' opacity='.75'/%3E %3Ccircle cx='34' cy='15.5' r='.8' fill='%237dd3fc' opacity='.55'/%3E %3Cg%3E %3Cdefs%3E%3Cmask id='m'%3E%3Ccircle cx='26' cy='23' r='9' fill='%23fff'/%3E%3Ccircle cx='30.5' cy='19.5' r='7.5' fill='%23000'/%3E%3C/mask%3E%3C/defs%3E %3Ccircle cx='26' cy='23' r='9' fill='%23f7d9a0' mask='url(%23m)'/%3E %3Ccircle cx='19.5' cy='36' r='1.1' fill='%237dd3fc' opacity='.7'/%3E %3C/g%3E %3C/svg%3E"> |
| 季报 | 四分之一扇 | 12→3 点钟 90° 青色扇（r10.5）+ 描边 + 中心金点 | <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E %3Cdefs%3E %3ClinearGradient id='b' x1='0' y1='0' x2='1' y2='1'%3E %3Cstop offset='0' stop-color='%2314305e'/%3E%3Cstop offset='1' stop-color='%230a1929'/%3E %3C/linearGradient%3E %3C/defs%3E %3Ccircle cx='24' cy='24' r='21.5' fill='url(%23b)' stroke='%2338bdf8' stroke-width='2.5'/%3E %3Ccircle cx='15' cy='13' r='1' fill='%23f7d9a0' opacity='.75'/%3E %3Ccircle cx='34' cy='15.5' r='.8' fill='%237dd3fc' opacity='.55'/%3E %3Cg%3E %3Cpath d='M24 24 L24 13.5 A10.5 10.5 0 0 1 34.5 24 Z' fill='%230ea5e9'/%3E %3Cpath d='M24 24 L24 13.5 A10.5 10.5 0 0 1 34.5 24 Z' fill='none' stroke='%237dd3fc' stroke-width='1.2'/%3E %3Ccircle cx='24' cy='24' r='2.2' fill='%23f7d9a0'/%3E %3C/g%3E %3C/svg%3E"> |
| 年报 | 年轮 | 3 圈同心圆：金 r9.5 + 青 r6.2 + 金实心髓 r2.6 | <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E %3Cdefs%3E %3ClinearGradient id='b' x1='0' y1='0' x2='1' y2='1'%3E %3Cstop offset='0' stop-color='%2314305e'/%3E%3Cstop offset='1' stop-color='%230a1929'/%3E %3C/linearGradient%3E %3C/defs%3E %3Ccircle cx='24' cy='24' r='21.5' fill='url(%23b)' stroke='%2338bdf8' stroke-width='2.5'/%3E %3Ccircle cx='15' cy='13' r='1' fill='%23f7d9a0' opacity='.75'/%3E %3Ccircle cx='34' cy='15.5' r='.8' fill='%237dd3fc' opacity='.55'/%3E %3Cg%3E %3Ccircle cx='24' cy='24' r='9.5' fill='none' stroke='%23f7d9a0' stroke-width='2'/%3E %3Ccircle cx='24' cy='24' r='6.2' fill='none' stroke='%2338bdf8' stroke-width='2'/%3E %3Ccircle cx='24' cy='24' r='2.6' fill='%23f7d9a0'/%3E %3C/g%3E %3C/svg%3E"> |
| 会议纪要 | 对话气泡 | 白圆角气泡 + 左下尾巴 + 3 青点（会话省略号） | <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E %3Cdefs%3E %3ClinearGradient id='b' x1='0' y1='0' x2='1' y2='1'%3E %3Cstop offset='0' stop-color='%2314305e'/%3E%3Cstop offset='1' stop-color='%230a1929'/%3E %3C/linearGradient%3E %3C/defs%3E %3Ccircle cx='24' cy='24' r='21.5' fill='url(%23b)' stroke='%2338bdf8' stroke-width='2.5'/%3E %3Ccircle cx='15' cy='13' r='1' fill='%23f7d9a0' opacity='.75'/%3E %3Ccircle cx='34' cy='15.5' r='.8' fill='%237dd3fc' opacity='.55'/%3E %3Cg%3E %3Cpath d='M12 19.5 h17 a3 3 0 0 1 3 3 v6 a3 3 0 0 1 -3 3 h-6 l-5 4.5 v-4.5 h-6 a3 3 0 0 1 -3 -3 v-6 a3 3 0 0 1 3 -3 z' fill='%23eaf6ff'/%3E %3Ccircle cx='17' cy='25.5' r='1.2' fill='%230ea5e9'/%3E%3Ccircle cx='23' cy='25.5' r='1.2' fill='%230ea5e9'/%3E%3Ccircle cx='29' cy='25.5' r='1.2' fill='%230ea5e9'/%3E %3C/g%3E %3C/svg%3E"> |

### 生成纪律

- 选定页面族后：先 Read 该族真相源 reference.html + 对应技能 SKILL.md 与样式文档，以真相源为骨架逐处替换数据（机制三流程不变）
- 族内交互组件照搬规格代码、选择器按页面实际结构改；改完 Playwright 实测交互（验证环 B 不变）
- 用户点名「参考 XX 页面」时直接以该页面为真相源，不受族默认约束
- 页面族与 LAUNCH 字段联动：报告卡片族/长文排版族/海报族 → `LAUNCH: artifact`；管理台族/数据看板族 → `LAUNCH: skill`
