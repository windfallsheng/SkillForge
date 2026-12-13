# CHANGELOG

[English](CHANGELOG.en.md)

SkillForge（技能锻造坊）npm 包 `skill-forge-hub`（命令名 `skill-forge`）版本变更记录。

## 1.3.61（2026-12-13）

**船坞内容标题栏 + 数据菜单（导出 / 导入 / 备份恢复）；CLI 安装参数修复**

- **内容标题栏**：右侧主区新增标题栏——模块名 + 工作台名 + 「＋ 新建 / ▦ 市场 / ◐ 主题 / ▤ 布局 / ◫ 数据」五个按钮；手机端收成 app bar（汉堡 + 标题 + 图标按钮），导航与页面操作分层
- **数据菜单（新增）**：导出当前工作台（`/export?workbench=<key>`）、导出全部数据（`/export-all`）、导入 zip（`/import?conflict=replace|new`，导入前自动整台备份）、备份与恢复（新增 `GET /backups` 列表 + `POST /restore` 单文件回滚，恢复前再备份当前版本）
- **移动端**：抽屉由 78vw/260px 收窄到 64vw/216px，菜单项紧凑行式（约 36px）、右上角「✕」关闭、锁背景滚动、底部安全区适配
- **空态兜底**：模块 404 / 返回空白、工作台无模块、`file://` 直接打开或配置读取失败，均显示可操作提示（隐藏错误 iframe，不再白屏或露出 JSON）
- **CLI**：`skill-forge install <技能名>` 位置参数生效（此前被忽略）；`--skills` 含不存在技能时明确提示跳过；升级不再把未改动的 `user-config.md` 误报为「保留本地修改」
- **文档**：`docs/articles/` 新增 6 篇技能独立文章 + 总览（含截图，配图不进 npm 包）

## 1.3.60（2026-12-13）

**船坞多轮实测：版面 / 主题 / 移动端 / 数据隔离**

- **容错**：registry 某条缺 `url`（AI 手改出错）此前会让 `switchTo()` 抛错、整块壳白屏；现在渲染时跳过无效条目、切到该模块时提示「缺 url」，其余模块照常可用（已注入坏条目实测：无报错、待办正常加载）
- **Esc 关闭**：主题面板与移动端侧栏抽屉支持 Esc 关闭（此前只能点遮罩或再点按钮）
- **文档纠偏**：SKILL.md 把「⚙️ 设置下拉」改回真实 UI——顶栏是「🎨 主题」（19 套 + 自定义主题）与「▤ 布局」两个按钮，另有「＋ 新建」「🛍 市场」；主题面板点遮罩或 Esc 关闭
- **数据契约加警示**：`data-contract.md` 明确「字段写错不报错、只会显示为空」（如待办用 `done` 而非 `state`、习惯用 `name` 而非 `text`），手写数据前必须对照表格
- 实测结论：台间数据隔离（3 台互不串）、主题深浅切换（深色专注正文对比 16:1、次要文字 7.5:1）、布局切换（顶栏⇄侧栏不重叠、无横向滚动）、待办/习惯/便签读写与刷新持久化、坏 registry 降级——均通过

## 1.3.59（2026-12-13）

**船坞：一轮问题清零（迁移链、模块版本、防护、数据层、回归）**

- **迁移链补全**：`export-all` 在导出时从技能包嵌入 `scripts/serve.py`，`<DIR>` 内不存第二份——解压即跑，且升级不会出现两份服务代码漂移；文档同步说明
- **壳与模块版本统一**：12 个模块页全部加 `sf-template` 戳，统一 `dock@7`；版本自检与回炉规则扩展到模块（深升级时整包覆盖 `modules/`）
- **防护上限**：导入包 200MB / 5000 条目 / 解压后 1024MB 上限（环境变量可调），超限先 drain 再回 413；PUT 单文件 5MB 上限 + 顶层必须是对象/数组（历史数据不受影响）
- **实例级备份归位**：`dock.json` / `registry.json` / `custom-themes.json` 的写前备份从 `backup/` 根移到 `backup/_instance/`，与单台的 `backup/<key>/` 不再混放
- **导出改流式**：三个导出端点从内存 `BytesIO` 改为临时文件 + 分块写出，大数据量不再翻倍占内存
- **数据层收敛**：新增 `assets/store.js`（`SFStore.get/put`），10 个模块的 10 处读、9 处写统一走它；新模块禁止再手写 fetch+PUT 样板
- **文档纠偏**：SKILL.md 设置下拉不再声称含「备份管理/导出导入」，与「页面暂无入口」一致
- **回归脚本**：新增 `scripts/test_serve.py`（标准库 unittest，14 条），改服务一条命令自查；本轮 14/14 通过，另用浏览器实测待办、便签两个模块的读→写→刷新持久化

## 1.3.58（2026-12-13）

**复检修复：船坞 PUT 可用编码 `..` 写出 `data/`**

- 现象：`PUT /data/%2e%2e/data2.json` 会先通过「以 `data/` 开头 + `.json` 结尾」的前缀判断，`resolve()` 后落到 `ROOT/data2.json` 并以 200 写入——虽未越出 ROOT（越出仍被 403 拦住），但违反「只写 `data/*.json`」的契约
- 修复：解析前先拦 `..` 路径段（`403 越界路径`）；实测编码穿越 403、正常写入 200、`data/` 外无写入
- 本轮全量复检（星港 + 船坞）40+ 断言全部通过，无其它回归

## 1.3.57（2026-12-13）

**推荐卡片按技能区分图标**

- 此前所有推荐卡统一显示 🌟，看不出技能差异：`/api/recommended` 新增 `icon` 字段，取与技能台一致的 emoji（🎬 魔法幻灯、📝 会议纪要、🧭 谋定、⚓ 船坞、🖋 文章装裱、📌 决策日志…），缺省回退 🌟
- 页面 `@137`：卡片左侧与详情弹框标题都使用该图标；浏览器实测 12 张卡片图标互不相同，弹框标题图标与卡片一致

## 1.3.56（2026-12-13）

**推荐卡片「📋 复制」改为悬停显现**

- 每张推荐卡片都有复制按钮，常显会让命令行区域显得拥挤：改为默认透明且不可点击，鼠标移入卡片（或键盘聚焦）时才浮现；触屏设备（`hover: none`）仍常显，保证手机上可用
- 页面 `@136`；浏览器实测：不悬停时按钮不可见、命令行文字正常；悬停后出现；点击复制成功且不弹详情

## 1.3.55（2026-12-13）

**修复：推荐卡片「点开详情 / 一键复制命令」失效**

- 根因：截图恢复显示后，图片（`.rec-shot`）占据卡片顶部并带 `stopPropagation`，点图片只放大预览、不弹详情 → 看起来「点了没反应」；一键复制此前只存在于详情弹框里，卡片上根本没有
- 修复（页面 `@135`）：点图片改为打开详情弹框（放大预览保留在弹框内）；卡片命令行右侧新增「📋 复制」按钮，一键复制且不弹框；`Esc` 关闭通用弹框（此前只支持点遮罩）
- 复制实现加固：局域网 http 下 `navigator.clipboard` 不可用时回退 `execCommand`；用 `dataset` 记住原始文案，连续点击不会把「✅ 已复制」当成待恢复文本
- 浏览器实测：点卡片→详情弹框（含技能名/截图/命令/复制按钮）✓；弹框内复制→「✅ 已复制」✓；卡片按钮直接复制且 2 秒后恢复 ✓；Esc 关闭 ✓

## 1.3.54（2026-12-13）

**修复：推荐安装区的技能截图全部空白**

- 根因两处：① 截图路由只找 `<SKILL_DIR>/docs/images`，而 `docs/images` 在**技能包根**（`SKILL_DIR` 的上一级），路径少一层 → 本地跑也 404；② npm 打包从 1.3.46 起排除了 `docs/images`，安装形态下根本没有图片文件
- 路由改为逐级候选：部署目录 `docs/images` → `SKILL_DIR.parent/docs/images`（标准布局）→ `SKILL_DIR/docs/images`（旧布局）→ `local.json` 记录的 `skill_dir`；并补文件名合法性校验（拒绝含 `/` 与 `..`）
- `package.json` 重新收录 `docs/images`（19 张，5.3MB；包体 10.0MB → 15.1MB）——截图是推荐区的产品能力，不能为瘦包牺牲
- 实测：`magic-deck / daily-report / workdock / mentor` 截图均 200，`/screenshot/nope.png` 404，穿越路径 400/404

## 1.3.53（2026-12-13）

**星港：一轮全量回归 + 文档对齐**

- 修正：未知的 `/api/*` GET 请求原先会落到静态挂载解析，误报「该技能未安装」，现明确返回「未知接口或不支持该请求方法」（400/404 语义分开）
- 文档补齐 6 个未记录的端点：`/api/backup-all`、`/api/delegate-log/<key>`（页面在用，标注为兼容入口）、`/api/card-browsers`、`/api/recommended`、`/api/recent-del`、`/screenshot/<file>`
- 使用指南纠偏：配置自动备份「留最近 3 份」→ **10 份**（与代码 `BK_KEEP=10` 对齐）；新增「双击只开一个窗口」与「启动失败怎么看日志」两条排障说明
- 回归覆盖：基础/静态、写入守卫、卡片与目录 API、备份恢复与换收藏架、委派启停/日志/端口顺延、鉴权四通道、单实例保护，共 40+ 断言全通过；页面侧（渲染/搜索过滤/主题切换/收藏架）浏览器实测通过

## 1.3.52（2026-12-13）

**星港：委派声明化、单实例保护、失败可追溯**

- **委派改为声明式**：技能根目录放 `service.json`（`{key,name,script,port,entry,desc,icon}`），星港扫 `DEPLOY_DIR.parent/*/service.json` 自动接入；校验 key / 端口 / 脚本真实存在，非法声明静默跳过；`service.json` 覆盖内置列表，没写的技能行为不变。接入新委派技能不再需要改星港源码。已为 `workdock`、`mentor` 补上声明
- **单实例保护**：启动时探测运行中实例，`pages_dir` 与 `DEPLOY_DIR` 都相同 → 打印已有地址并退出 0（带 `--open` 时顺便打开）；需要多开加 `--force` 或 `LP_ALLOW_MULTI=1`。仅共享收藏架、技能目录不同时只提示一行、照常并存（保留「多份技能包副本」用法）
- **失败可追溯**：失败原因持久化到 `.lp-failed.json`，星港重启后 `/api/services` 仍带 `failed_at` / `last_error`，不再退化成「未启动」；再次启动成功或手动停止时自动清除
- 新增 `GET /api/logs?key=<key>&tail=<N>`：直接读该委派服务日志尾部（默认 40 行、上限 200）并返回最近 5 份归档名，排障不必再翻目录
- 状态文件条目新增 `deploy_dir` 字段（旧条目回退 `skill_dir`），供单实例判定与归属识别

## 1.3.51（2026-12-13）

**船坞：服务端安全收口 + 静态服务补缓存；子目录模式定为「每目录一实例」**

- 新增写入守卫：`PUT` / `POST` 必须 `Content-Type: application/json`，`Host` / `Origin` 主机名须为回环或本机局域网 IP，阻断跨站表单盲打与 DNS rebinding；`/import` 豁免 Content-Type（`curl --data-binary` 默认是 urlencoded，不豁免会直接废掉导入）
- 写文件全部原子化（临时文件 + `os.replace`）：PUT 写回、单台/整包导入、`dock.json` 索引更新、自定义主题合并——`dock.json` 写坏等于所有工作台索引丢失
- 令牌 cookie 改为解析后全等比较（原先是子串匹配，`dock_auth=abc` 会命中 `abcd`）
- 静态文件白名单：`backup/`、`scripts/`、隐藏文件、`*.bak-*` 一律 404（此前局域网无令牌时备份里的历史数据可被直接下载）
- 静态资源补弱 `ETag` + `Last-Modified` + `304`，并支持 `HEAD`；切模块不再每次全量重传
- 三种部署模式落定：聚合=1 实例多台；**子目录 / 独立=每个工作台目录一个实例、各拷一份壳**（壳不是数据，多份不影响 `<key>` 单元），初始化流程与规则速览同步
- 文档纠偏：「备份管理 UI（必装）」降级为「由助手或 curl 执行，页面暂无入口」（壳页面实际没有该 UI）；配置版本记录只留 `CONFIG_VERSION`，`dock@6` 的 Logo 改动移入新增的「页面模板版本记录」

## 1.3.50（2026-12-13）

**星港：修复「无浏览器」分支的虚假成功**

- `_open_url` 之前忽略 `webbrowser.open()` 的返回值——系统没有任何可用浏览器时它静默返回 `False` 而不抛异常，于是接口仍报 `ok:true`（用户点了没反应，且旧的 Playwright 兜底永远走不到）。现改为按其返回值判定成功
- 页面 `openUrl` 按剪贴板真实结果给文案：写入成功才说「链接已复制」，被拒或无 API 时说「请手动复制链接」并直接展示链接（不再承诺一个没发生的复制）
- 页面戳 `@133 → @134`

## 1.3.49（2026-12-13）

**船坞：数据按「工作台单元」处理，与部署模式解耦**

- 明确最小数据单元：一台 = `data/workbenches/<key>.json`（元信息）+ `data/workbenches/<key>/`（业务数据）。备份、导出、导入一律以 `<key>` 为颗粒度，聚合 / 子目录 / 独立三种模式行为一致，多个目录并存不串数据
- 写前备份改为按台分目录：`backup/<key>/<文件名>.<毫秒时间戳>`，每台每文件滚动留 3 份（原来所有台混在 `backup/`、秒级时间戳同秒互相覆盖、且永不清理）
- 新增单台导出：`GET /export?workbench=<key>` → 包内是该台 meta + 数据目录 + 该台用到的自定义主题（`_theme.json`）；不带参数仍导出整个 `data/`（整实例还原）
- 导入支持单台包：同 key 已存在时返回 **409**（零写入），必须显式 `?conflict=replace`（覆盖前把整台挪进 `backup/<key>/preimport.*`，滚动 3 份）或 `?conflict=new`（重掷 UUID 另存新台）
- 导入只更新 `dock.json` 里该 key 一行，绝不改 `active_workbench`；按需并入缺失的自定义主题（已存在则跳过）；返回 `missing` 列出目标实例未安装的模块
- 整包（zip 内含 `data/`）导入逻辑原样保留，作为兼容分支
- 文档同步：SKILL.md 三种模式重定义为「实例边界」并新增「数据单元与模式无关」硬规则；data-flow.md 增加「数据单元」一节

## 1.3.48（2026-12-13）

**星港：砍掉内置内核兜底 + 端口冲突自动重试**

- 移除「打开 URL」的第三层兜底（Playwright Chromium 懒装）：系统探测表与默认浏览器都失败时，不再后台 `pip install playwright` 并下载数百 MB 内核，改为接口返回 `{ok:false, url}`、页面把链接**复制到剪贴板**并提示粘贴到任意浏览器——正常路径零变化，去掉一个隐含网络请求与一套安装状态机（`pending` 字段随之废弃，页面 @132→@133）
- 委派启动探测到端口冲突（日志含 `Address already in use` / `Errno 48/98`）时自动换下一个端口重试，最多 3 次；仍失败才附日志尾部报错——不再把「探测与 bind 之间被抢占」的竞态报成「缺依赖」
- 启动失败时若子进程未就绪但仍在运行，主动 terminate，避免留下占端口的孤儿进程
- serve-spec 同步更新上述两处契约

## 1.3.47（2026-12-13）

**星港（launchpad）安全与性能改造 + 打包修复**

- 新增写入守卫：`POST` / `PUT` 必须 `Content-Type: application/json`，且 `Host` / `Origin` 的主机名须为本机回环或本机局域网 IP——阻断跨站表单盲打与 DNS rebinding（此前默认无令牌时任意网页可调 `/api/shutdown`、`/api/dirs`）
- 令牌校验改为解析 cookie 后全等比较，修掉 `dock_auth=abc` 命中 `dock_auth=abcd` 的子串误判
- 静态资源补 `ETag` / `Last-Modified` 与 `304`，不再每次全量重传
- `_scan_html` / 产物扫描加 2 秒缓存：页面加载几十个资源不再逐个重扫目录
- 配置读改写加 `CONFIG_LOCK`，`_save_local` 改原子写（临时文件 + `os.replace`），连点改名/排序不再互相覆盖
- 委派探活（watchdog）改为锁外探测，不再阻塞启停请求
- 委派日志启动前轮转（保留最近 5 份），启动失败时把日志尾部附进错误文案，区分「端口冲突」与「缺依赖」
- `/api/services` 新增 `server_version` 与 `page_stamp`，排障可确认服务端与页面版本
- **打包修复**：`files` 里 launchpad 由整目录白名单改为显式子目录 + `!launchpad/scripts/__pycache__`——此前 `launchpad.local.json`（含本机绝对路径）与 `backup/` 会被打进 npm 包，别人安装后卡片预置成不存在的目录
- 自检新增打包守卫：`files` 用整目录白名单且目录内存在运行态文件（`*.local.json` / `backup/` / `logs/` / `__pycache__` / `*.upstream.md` 等）即报错；据此清理 `article-to-html/user-config.upstream.md` 残留并纳入 `.gitignore`
- SKILL.md 瘦身：logo 动效与太空港氛围层的迭代史迁至 `resources/page-history.md`，入口只留功能约束

## 1.3.46（2026-12-13）

**记忆回顾补硬规则 + CLI 维护能力**

- project 派生规则写死（不再靠 AI 猜）：git 根目录名优先 → 无 git 取工作目录末段 → 转小写 kebab、空则 `workspace`；同一 workspace 一经确定固定不变（`handoff-schema.md` + `SKILL.md`）
- 无 git 时过期自检降级：只比产物文件 mtime；连 mtime 也取不到就明说「这项无法判断，请你确认」，不猜、不擅自勾选
- HANDOFF.html 新增 `<meta name="md-hash">`（HANDOFF.md 的 sha256 前 12 位）：打开观感版或回炉前先比对，失配提示按当前 MD 重新生成，不静默打开旧页
- 回炉浅/深升级给出可操作判据：逐层比 DOM 骨架（顶层 layer 的数量与顺序、每层 section 数），任一不同必须深升级；缺 `md-hash` 的旧页按手工编辑对待
- INDEX 新增格式自检表：表头 4 列、行内列数、版本数与目录 `vN` 一致、最近快照两段式、`（archived）` 标记、项目分节与 `DIR/` 一一对应；不合规按目录扫描重建
- 分发失败不再静默：锦囊 / 决策日志未安装 → 只留指针 + 安装命令；写入失败 → 报原因原文并退化为指针；已存在 → 标记跳过；收尾固定三行报告
- 自检新增 user-config 值域校验：`LAYER1_MAX` / `BUCKET_MAX` 正整数、`EXPIRE_DAYS` / `KEEP_VERSIONS` 非负整数、`GEN_HTML` / `REDACT` / `INDEX` 布尔、`AUTO_DISTRIBUTE ∈ ask/never/always`、`CONFIRM` 兼容布尔与 never/text/always 两种语义
- CLI 新增 `skill-forge sync-guide`：把唯一源 `resources/skillforge-guide.txt`（有 html 版一并）分发到全部技能的 `resources/`，幂等只写差异；`--check` 只报告不一致并退出码 1
- 安装清单头部写 `# version:`；升级后 `user-config.bak-*` 滚动只留最近 3 份；官方 CONFIG_VERSION 低于本地时提示一句并保留本地配置，不降级不覆盖
- npm 包排除 `docs/images`（约 5MB），只带 `docs/*.md` 与 articles / designs / mentor-intro / prompt-pouch-intro 目录，装包体积 14.8MB → 10.0MB

## 1.3.45（2026-12-13）

**memory-recap 目录模型修正 + 触发收紧**

- 修目录硬矛盾：「跨天 → 版本号重置」与「同一任务 vN+1」冲突。改为 `DIR/<project>/<slug>-vN/`，**日期只进 frontmatter 与 INDEX、不进目录名**，vN 跨天累计
- 新增 project 层：不同项目的同名 slug 不再互相累加版本；旧平铺 `<slug>-<date>-vN/` 只读兼容、不迁移
- 触发收紧为三要素（消息以「记忆回顾：」开头 + 冒号后是白名单动词 + 是指令），补负向清单（讨论技能本身 / 引用 / 纯提问 / 无前缀 / 收集产物）与歧义「只问一句」
- 时机约束：写只在显式下令或真正收尾；读只在会话前 2 轮或显式「接着上次的」，同一快照只读一次；任何情况下不自动扫目录、不主动罗列快照
- `usage-guide.md` 新增「指令卡」：可复制话术 + 不会触发的说法 + 触发口径
- HANDOFF.html 筛选栏补空态与计数：无命中模块显示「无匹配条目」、空分组自动隐藏、计数显示「匹配 N 条」；浏览器实测通过（模块 / 类型 / 关键词三级过滤、清空恢复、零 JS 错误）
- 目录自包含约束：一次生成的产物全部落在该版本目录（截图 `assets/`、导出 `data/`），禁止跨目录引用；不同版本之间无关联，整目录可独立移动或归档（HTML 零外链）
- 自检新增「SKILL.md 声明版本戳 = 模板实际版本戳」校验；据此修 magic-deck 声明 `@15 → @16`，deck-stage 补产物回炉规则（`@1`）
- HANDOFF.html 编辑按钮去掉重复的 SVG 笔图标（保留「✏️ 编辑」），与工具栏其他按钮风格一致
- 提示词提取升级为 quote-first：先抽原话锚点（Q1、Q2…）再归并 + 三类卡片（任务 / 规矩 / 形态，任务型禁止升格为原则）+ 保真三原则 + 必附「原话 → 卡片」对比表，修掉此前把用户任务抽象成工程原则的过度归并

## 1.3.44（2026-12-13）

**memory-recap 从「会话日志」改为「任务检查点」**

- slug 升为任务主键：同一任务续做复用 slug 并 `vN+1`，禁止新开；索引按 slug 聚合，版本数累加
- 一次会话多任务：先问用户「拆成 N 份还是一份」，确认后再分别落盘
- 第 1 层新增「现在能否继续」「继续需要你提供什么」两行；H1 命名规则明确（AI 提炼 / 用户指定 / 默认「记忆回顾」）
- 待办三态 `[ ]` / `[-]` / `[x]`，读取时对照 git log 与 mtime 做过期自检（只提示不擅自改）
- 快照末尾新增「本次忽略 N 条」（低信息量 / 重复 / 客套），让写入筛选可审计
- HANDOFF.html 模板 `@1 → @2`：新增吸顶筛选栏（模块 + 类型 + 关键词 + 计数）、忽略清单折叠区、进行中待办样式；`recap-id` 改为占位 + 按路径自愈

## 1.3.43（2026-12-13）

**memory-recap 配置化（CONFIG_VERSION 3）+ 索引与样例**

- user-config 从 1 个字段扩到 11 个：`INDEX` / `LAYER1_MAX` / `BUCKET_MAX` / `GEN_HTML` / `EXPIRE_DAYS` / `KEEP_VERSIONS` / `CONFIRM` / `AUTO_DISTRIBUTE` / `REDACT`，v2 → v3 只新增字段、默认值等于旧硬编码行为
- 新增 `DIR/INDEX.md` 索引（按项目 → 主题 → 时间线，落盘后增量更新；目录是真相源、索引只是视图）
- 新增 `resources/handoff-sample.md`：填好的样例快照，结构以它为准
- 新增分发策略与防重（同标题 / 同结论跳过）、与宿主 memory 的边界说明
- `recap-version` 低版本读取规则写进 schema（备份 → 补结构 → 正文与 `recap-id` 不动）

## 1.3.42（2026-12-13）

**memory-recap 拆分 + CHANGELOG 回填**

- memory-recap：SKILL.md 445 → 115 行，按阶段拆出 `resources/handoff-schema.md`（快照结构 / 3 层 / 提炼约束）、`switching.md`（触发 / 读取 / 多份选择 / 扩展模式）、`distribution.md`（偏好与跨技能联动）
- 消掉两处内部矛盾：`history/` 归档规则统一（此前一处说没有归档、一处说归档到 history/）；提示词规范只留 `prompt-distill.md` 一处，原「润色四要素」并入
- `recap-id` 由固定值 `handoff` 改为每份快照唯一 UUID v4，符合「多文件隔离」机制
- 维护者内容「升级 skill-forge-hub」移出技能本体
- 回填 1.3.32–1.3.40 缺失的 CHANGELOG 条目

## 1.3.41（2026-12-13）

**配置版本统一 + 模板契约 + 仓库自检 CI**

- fix：`parseUserConfigYaml` 只认 `---` 包围块，而全仓配置实际是三反引号 yaml 代码块或裸 KEY 行——导致「配置差异清单 + AI 合并提示词」从未触发；现三档兼容并忽略行尾注释
- fix：升级合并策略由「12 键白名单保护」改为「除 CONFIG_VERSION 外默认保留本地值」——未登记键不再被建议改成官方默认值
- 配置版本声明统一为「当前配置版本为 `N`」，launchpad / memory-recap 补齐配置版本机制节，template 声明与配置对齐为 2
- 产物模板契约：模板按 frontmatter `artifact-template` 声明判定（未声明回退 `resources/reference.html`），历史别名须声明；deck-stage 补 `sf-template`，workdock 登记版本戳前缀 `dock`
- `.preserve` 增加判定三问；skill-doctor 新增「半定制资产声明」检查（正向 + 反向）
- 新增 `scripts/check-skills.js` 与 GitHub Actions：断言 frontmatter/必备文件/配置版本一致/模板契约/指引副本身份/行数预算
- memory-recap：新增 `resources/prompt-distill.md`（提示词归并 → 重写 → 自检），补齐 `resources/usage-guide.md`，SKILL.md 531 → 445 行
- 同步 report-collector 的旧版使用指引副本；清理根目录 4 个遗留备份目录

## 1.3.40（2026-12-13）

**workdock 布局优化**

- 改为左侧菜单布局，logo 加圆角框，night 主题使用亮蓝 accent

## 1.3.39（2026-12-13）

**meta-forge 同步升级闭环**

- 机制体系与配置升级闭环同步到 forge-rules 与 SKILL.md 流程节点

## 1.3.38（2026-12-13）

**配置升级闭环**

- 升级流程固定为「检测 → 确认 → 应用 → 对比 → 清理」五步，写进 meta-forge 与各技能配置节

## 1.3.37（2026-12-13）

**「交接快照」→「记忆回顾」统一措辞**

- 技能命名与全仓文档统一，旧称保留为兼容触发词

## 1.3.36（2026-12-13）

**润色 merge-prompt 合并规则**

- 合并提示词规则表述收敛：官方版本字段、新增、删除、冲突项的处置各自明确

## 1.3.35（2026-12-13）

**merge-prompt 保护用户自定义字段**

- 引入自定义字段白名单（1.3.41 起改为「除 CONFIG_VERSION 外默认全保护」）

## 1.3.34（2026-12-13）

**修 upgradeSkill 两个 bug**

- 升级流程（备份 / 复制 / 清理）两处缺陷修复

## 1.3.33（2026-12-13）

**workdock logo 升级为灯塔归航**

- Logo 动画改为 JS 驱动，替换静态 SVG

## 1.3.32（2026-12-12）

**workdock 模板版本号 bump**

- 模板版本同步 Logo 升级（该版本无独立功能提交）

## 1.3.31（2026-12-13）

**配置升级智能 diff + AI 合并提示词**

- `skill-forge update` 检测到 user-config.md 有本地修改时，自动对比 local vs upstream 的 yaml 字段差异
- 控制台输出差异清单（+ 新增 / ~ 修改 / - 删除），让用户明确知道哪些字段变了
- 生成 `user-config.merge-prompt.md` 文件（AI 合并提示词），用户复制给 AI 帮合并配置
- 不做自动合并（怕出错），但明确告知差异点 + 提供 AI 提示词

## 1.3.30（2026-12-13）

**fix update 多目录支持**

- `resolveTarget` 支持逗号分隔多目录（用户输 `1,3` 时同时升级 trae-cn 和 qoder-cn）
- 之前 `parseInt("1,3")` 只取第一个数字，qoder-cn 被静默丢弃
- 确认提示按目录分组显示

## 1.3.29（2026-12-13）

**星港产物架动态扫描 + 推荐市场 + 引导页补全**

- **星港产物架动态扫描**：`LAUNCH: artifact` 字段自动挂卡片，不再硬编码
- **推荐市场**：12 个未安装 skill 带截图 + 玻璃拟态弹框 + 复制安装命令
- **25 个 skill 全有 LAUNCH 字段**（skill/artifact/none）
- **去掉 OUTPUT_TYPE**：只留 LAUNCH，语义更简洁
- **引导页补全**：install 别名 + 批量安装 + 星港发射台介绍
- **memory-recap 补回炉机制**：版本戳 + 主动提示 + 备份滚动上限

## 1.3.26（2026-12-12）

**memory-recap 技能完整重设计（3 层渐进披露 + MD/HTML 双产物）+ 星港发射台启动自检 + 14 目录适配**

- **memory-recap 技能完整重设计**：
  - 3 层渐进披露结构：第 1 层极简摘要（≤300 字）/ 第 2 层事件桶（按项目分节，每桶 ≤8 条）/ 第 3 层产物指针（只存路径）
  - frontmatter 元数据：recap-version/created/updated/unread/project/workspace/**expires（7 天有效期，超期自动归档）**
  - **触发词体系收紧**：必须带前缀「记忆回顾：」（如「记忆回顾：交接」「记忆回顾：接着上次的」），避免和「总结日报」「整理代码」混淆
  - **三段式写流程**：AI 先出初稿（不落盘）→ 用户确认 → 才写 HANDOFF.md，防止 AI 直接写文件
  - **同一天同项目合并**：不新建文件，追加到现有快照，不覆盖
  - **偏好自动提取**：AI 初稿自动识别「偏好类发言」（如「不要用拼音」）→ 问用户是否写进 preferences.md
  - **提炼约束**：6 条原则（事件粒度最小化/不存过程存结果/关键决策必须存/坑必须存/偏好单独存/琐碎改动合并）+ 6 条自检清单
  - **提示词润色规范**：AI 必须去上下文、补场景、标注分组后再存锦囊，不直接存用户原话
  - **重点内容防漏**：AI 初稿给每条决策标「⚡ 关键」+ 用户确认 + 新会话读快照时复述重点
- **HANDOFF.html 模板**：
  - 五套主题（暖棕金/深蓝科技/IDEA 黑亮/IDEA 白亮/薄荷绿）+ 跟随系统暗色模式
  - 玻璃拟态卡片（半透明 + backdrop-filter 模糊）
  - 右上角统一工具栏（复制 + 编辑）
  - 只读/编辑模式切换（默认只读防误触）
  - 所有列表项直接可编辑 + 悬停显示「➕ 上 / ➕ 下 / 🗑」操作按钮
  - 提示词卡片：分组下拉（含「➕ 新分组...」自定义分组）+ 润色版示例 + 自定义弹框（玻璃拟态风格）
- **星港发射台（launchpad）启动自检**：
  - 启动前校验 SERVER_DIR 存在且有 launchpad.py，缺代码/缺页面 → 弹框提示 + 退出，不起 404 服务
  - SKILL.md 流程收紧：AI 不再瞎猜目录，必须 AskUserQuestion 三选一
- **14 个 AI 工具目录适配**（cli.js + launchpad.py 对齐）：trae-cn/qoder-cn/trae/marscode/workbuddy/codebuddy/claude/cursor/windsurf/codex/gemini/cline/continue/amazonq
- **安装器首次弹框引导**：install.command / install.bat 首次安装自动弹框 3 步（服务目录/收藏架/页面文件），macOS 用 osascript、Windows 用 PowerShell Read-Host
- **升级命令规范**：推荐 `npm install -g skill-forge-hub@latest`（不再用 `npm update -g`，跨大版本不升）

## 1.3.25（2026-12-12）

**14 个 AI 工具目录适配 + 星港启动修复**

- cli.js KNOWN_SKILL_DIRS 扩到 14 个目录（中国 6 个 + 外国 8 个）
- launchpad.py 修复：Content-Length 硬编码 16 / 多实例检测 grep 失效 / PORT/HOST 被忽略 / Python 3.8+ 兼容
- 锦囊 doRestore 漏传 dir → 改 writeDataFile
- 月度报告文件名 2026-11 / 周报自检加 ~YYYYMMDD / 季报跨季度目录规则

## 1.3.23（2026-12-11）

**锦囊保存链补全（@65→@67）+ 星港发射台大图弹层轨迹独立重设计（@123→@132）**

- 锦囊（prompt-pouch）保存链补全（@67）：写盘成功三处补 idbSet（保存/恢复/导入后同步 IDB 缓存）；boot 回退链 mirror 优先于 lastData——file:// 场景显示最新镜像而非旧 IDB 缓存（此前写盘只 syncMirror 不 idbSet、读链 lastData 优先，页面保存后刷新回退旧数据）；四处副本（SkillForge 模板/用户技能目录/星港部署页/数据备份）统一修复
- 星港（launchpad）大图弹层轨迹独立重设计（@123→@132）：删 @130 相位同步——克隆树从 0% 自播，大图小图动效各播各的；坐台归中 x=0（飞船居中不偏左）；绕飞环沿用页面版形状、x 按 0.25 收窄但明显超出弹层圆角框（右伸 82/上伸 -31/下探 +33/左伸 -18 用户，全程视口内不飞出窗口）；8 个 lp- 位移动画废弃 @121 的 ×7.11 放大值、回页面版原值（SVG 内 CSS px=用户单位，弹层仅显示放大、内部位移不放大）
- 星港大图星线稀释：9 条只留 3 条错峰（同屏最多 1 条划过），其余隐藏；修复 animation 简写 !important 把 animation-delay 锁 0s 的陷阱（delay 显式补 !important），根治 9 条星线同相位齐发；smoke-2/太空星 delay 同根因一并修复
- 模板同步：锦囊 SKILL.md / designs 文档版本戳 @67；星港页面部署 ~/starport @132；两技能 Playwright 实测通过（锦囊 HTTP 保存刷新 + file:// 回退断言 ALL OK；发射台解耦/居中/超框/窗口内/零报错全绿）


## 1.3.22（2026-12-11）

**汇报七技能画像六维化（岗位×职位×行业×企业性质×公司规模×团队规模 + 公司名）+ 季报半年模式 + 升级提示词体系标准化**

- 汇报七技能画像六维化：daily/weekly/monthly/quarterly/annual-report（CONFIG_VERSION 6→7）、meeting-minutes（4→5）、team-report-collector（1→2）画像从单一 ROLE 升级为六维——ROLE 岗位（写什么）+ POSITION 职位（什么高度）+ INDUSTRY 行业（怎么说）+ COMPANY_TYPE 企业性质（什么腔调）+ COMPANY_SIZE 公司总体规模（什么语境）+ TEAM_SIZE 团队规模（怎么协作），另加 COMPANY_NAME 公司名称（可选署名）。公司规模与团队规模双层区分：公司规模=组织语境（一人多岗扁平决策→跨部门制度流程）、团队规模=管理动作（亲自带→分工跟踪→制度管）
- 画像效果提升双保险：第 0 步组装画像摘要注入生成上下文（输入侧）+ 第 4 步画像词条六表叠加取词（输出侧）；词典新增行业（10 行业×4 变量）/职位（6 职级）/企业性质（5 类）/公司规模（3 档）/团队规模（3 档）五张词条表，冲突时岗位指标为主、行业口径修饰；字段生效链「临时声明 > user-config 六字段 > 词典表 > 现场兜底」
- 口头改画像触发词：「我是 XX 经理 / 我在 XX 行业 / 我们是国企 / 我们公司 XX 人 / 我们公司叫 XX」永久更新对应字段（迁移前旧配置自动备份）
- quarterly-report 新增半年模式：「上半年总结/H1 总结/半年总结」→ Q1+Q2 聚合口径（2026-H1），日期解析与触发词同步
- meeting-minutes 会议类型推断升级六维画像；team-report-collector 补公司规模/公司名字段（收集台标题支持「{COMPANY_NAME}{TEAM}日报收集台」）
- 文档同步：README / SKILLS_CATALOG（中英）/ docs（architecture、designs×7、宣传文章）画像描述更新六维；usage-guide「内置 12 行业词条」更正为「内置 12 岗位词条」（列表实为岗位）
- 升级提示词体系标准化（多技能）：快照型产物回炉提示统一标准文案 + 代码块可复制触发语（「把我旧XX都升级成新样式」，默认全目录、可指定目录）；工具型产物版本自检收尾轻提示统一「升级XX页面 / 升级所有旧版XX页面 / 升级 <目录> 的XX页面」——article-to-html、mentor、workdock、prompt-pouch 同步；meta-forge 规范固化两类文案模板；one-pager 使用指南新增「提示词速查（复制即用）」
- 锦囊（prompt-pouch）logo 动效与放大预览（@43→@65）：点击 logo 弹层放大预览（页面中心 lightbox，ESC/✕/点背景关闭）；动效随机化（大摆幅度与周期随机、地影水平补偿）；词卡吸入从方块外飞入全程可见；节奏重排——平常直立左右钟摆、吸入/放出时转体 120° 朝向提示词区、词卡近小远大渐变（最远 scale 2.2）、远卡放大（可见 1.28→2.05）
- 星港（launchpad）火箭绕飞与弹层轨迹（@105→@123）：火箭冲出框顶沿标题外围绕飞一圈全程可见（顺时针 + 波浪幅度加大 + 慢降落架）；弹层小图标同款横向 8 字轨迹（左大右小）

## 1.3.21（2026-12-09）

**锦囊词条吸入动画重设计（带子加长 + 拉直冲入→飞行微弯→拉直消失 + 文字沿带印刻）+ 吸入位置对准袋口收口；锦囊时间占位与手动排序修复；星港产物卡时间占位与 ESC 关闭弹框修复；技能模板回写同步**

- 锦囊（prompt-pouch）词条吸入动画重设计（@44）：彩带向尾部延长（a 20→26 / b 34→44 / c 44→54px，头部锚点不动）+ 吸入起点拉远——动画从「出现即弯曲飘入」改为「被吸力拉直冲入 → 飞行中段小幅弯曲（约为原幅度 1/3：a 拱 4px / b 波幅 6 / c 波幅 7）→ 吸入袋口时拉直缩入消失」，六组 morph keyframes 同步改「直 → 微弯 → 直」；文字沿带印刻（textPath 绑定彩带路径）随弯曲同步变化位置与角度（真实播放采样证实完全跟随）
- 锦囊（prompt-pouch）词条吸入位置对准袋口收口（@44）：词条出现与消失位置校准到袋口收口水平居中、收口略靠下约 6.5px（正版偏差 0.15-0.22px、alt 版 0.23-0.28px）
- 锦囊（prompt-pouch）时间缺失不展示占位（@44）：卡片时间与详情时间线在无创建时间时不显示占位行（与星港对齐）
- 锦囊（prompt-pouch）手动排序 ▲▼ 相邻卡移动修复（@44）：moveItem 原先切手动排序会把 visiblePrompts 切成 manual 顺序、idx 错位导致相邻卡移动被误判跨组而失败——改为先按当前视图顺序取相邻目标卡、再切手动
- 星港（launchpad）产物卡时间缺失不显示「🕒 —」+ ESC 关闭弹框修复（@104→@105）：产物卡右侧添加时间无记录不展示；全局 keydown 补齐全部弹框的 ESC 关闭
- 模板同步：锦囊 reference 回写最新（含全部改进，pouch-id 恢复占位符 REF-POUCH-0000）；星港技能包模板回写部署页（避免升级回炉/新装拿到旧版丢改进），两技能冒烟验证通过

## 1.3.20（2026-12-09）

**锦囊 logo 袋形对齐用户原型福袋 + 方胜纹；星港「即开机」文案全仓改「启动服务」；magic-deck 版式/图表/动画/领域四向扩充**

- 锦囊（prompt-pouch）logo 袋形对齐用户原型（@40→@43）：@41 竖向束口袋与用户给的福袋原型不符——@42 改圆墩福袋形（短颈收口 → 肩部圆鼓 → 腹部饱满 → 底部圆弧收）+ 袋口伸出两张提示词卷轴（深棕轴身 + 金黄捆扎线、略向外倾，静态实体；纸条飞入动画从卷轴身后钻入袋口自然「入囊」）+ 束结系带改左右下垂绳 + 末端金珠（原上竖绳头移除）+ 底部流苏穗移除（原型底部直接圆弧收）+ 袋面菱花绣纹升级「方胜纹」（双菱形相叠 + 中心珠 + 四角珠，中国传统吉祥织锦纹样，寓意同心吉祥）；@42 圆墩形仍与原型不符（用户「怎么椭圆开肚子呢，口上是两上角吗」）——@43 袋口改两上角（左右两个上翘尖角 y8.6 + 中间扎口凹口 y12.7，C 曲线凹口中留扎口平台）+ 袋身改上窄下宽布袋形（肩部外扩、腹侧微鼓近直线、底部圆弧收，不再椭圆）+ 方胜纹上移贴合新腹中心 + 褶皱/束结/束带/地影随新轮廓微调；钟摆/地影补偿/纸条吸入/袋口张合/星点/星光动画机制零改动；版本戳 @40→@43
- 星港（launchpad）「即开机」易误解为开机箱，全仓文案统一改「启动服务」（launch.html 副标语/banner、SKILL.md、usage-guide.md、README、SKILLS_CATALOG、CHANGELOG、install.command/install.bat、user-config.md、designs/launchpad.md）；版本戳 @99→@100
- 星港（launchpad）布局微调（@100→@102）：技能台网格固定 3 列（原 auto-fill 宽屏落 4 列太挤，1100px 以下落 2 列、640px 以下单列）；收藏架文件行「预览/打开」改 hover 抽屉——默认隐藏不占常驻空间，hover 行时从右侧滑出覆盖在文件名文字之上（渐变尾色遮罩透字，focus-within 保持可见，触屏无 hover 常显）；就绪技能卡补「👁 预览」内嵌弹框入口、path 移至左侧单行截断、「预览/打开」组与文件行同款 hover 右侧滑出；标题行按钮组居右修复（act/fold 双 auto margin 平分剩余空间导致按钮组悬中间，fold 紧跟 act 时不再抢 auto）
- 星港（launchpad）页面组块 4 列改 3 列 + 技能卡按钮缩小（@103）：弹框/收藏架/自定义目录的页面组块网格从 auto-fill minmax(250px)（宽屏落 4 列太挤）改固定 3 列 + gap 8→11px（用户「一排3个」，1100px 以下落 2 列、640px 以下单列），产物卡内预览空间小保持单列不随全局；技能卡「打开 ↗」按钮缩小（padding 8×18→4×12、字号 13→12px、去常驻投影，与「预览」mini 按钮等高 25px 视觉协调），全局 .btn.primary（顶栏/委派卡/弹框保存）不动
- 星港（launchpad）预览弹框加宽加大（@104）：内嵌预览弹框 1000px×84vh → 1400px×92vh（用户「预览弹框宽一些、整体大一些」，窄屏自动收窄 97vw）；需覆盖通用 .modal-panel 的 max-width:94vw / max-height:86vh 限制，否则 width/height 被截回旧尺寸
- magic-deck 四向扩充（@12→@14）：图表动画五式→九式（新增 radar 雷达描画 / funnel 漏斗展开 / gantt 甘特生长 / heatmap 热力点亮）；元素入场十二式→十六式（新增 draw 线条描画 / path-slide 路径滑动 / flip-num 翻牌 / chars 逐字）、强调八式→十式（新增 tilt 3D 悬浮 / marquee 跑马灯）；版式扩至六十一套（新增 swot SWOT 矩阵 / roadmap 路线图 / pricing 定价对比 / org-chart 组织架构 / iceberg 冰山模型 / cycle 循环流程 / comparison 对比对照 / agenda 议程安排八套商务版式，deck-spec 补记 mesh/grain/cyberpunk/neumorphism/brutalism/y2k/memphis 七套氛围模板）；领域成套模板二十二套→二十五套（新增 parent-meeting 家长会 / retrospective 项目复盘 / book-share 读书分享，充分复用雷达图与新版式）；文字色跟随主题修复（radial/staircase/checkerboard/masonry 节点标题继承浏览器默认黑，深色主题下黑字叠深底不可读——body 补 color:var(--text) + 四版式节点标题显式设色）
- magic-deck 热点标注修复与动效增强（@15）：hs-card 悬浮卡定位修复（--hx/--hy 变量只沿祖先继承，卡片读不到兄弟圆点的行内变量 → left/top 失效落容器左上角顶到标题；改为圆点与卡片成对写相同行内变量）+ 脉冲圆点动效增强（双层涟漪错峰 1.2s/1.8s + hover 放大光晕）+ 悬浮卡从圆点上方弹入（scale 回弹 cubic-bezier(.34,1.56,.64,1) + 下指小箭头，视频级丝滑）；deck-spec 同步成对写法说明
- magic-deck 三模板入场动画（@15→@16）：radial/travel/profile 模板自带入场动画（类名规则触发、不走 data-anim，翻到页自动播放）——radial 虚线环描画展开后 46s 慢速旋转流动 + 中心圆盘弹性弹出 + 六节点按 --ni 序错峰弹入 + 节点 hover 边框高亮/序号放大；travel 满版图淡入 + 山层自下升起 + 太阳光晕呼吸 + 标题/副标/说明逐行上浮；profile 左图自左滑入 + 头像头身呼吸浮动 + 右列文案逐行上浮 + 标签 pop 弹入；动画选择器挂 `.slide[data-template=...]`（属性在 slide 自身，写后代选择器永不匹配）+ `.slide.active` 门控翻到页才播、翻离自动重播；`deck[data-anim="off"]` 总开关同步停用三模板动画、prefers-reduced-motion 静止态降级；keyframes 全程保留 translate(-50%,-50%) 定位避免与居中 transform 冲突；deck-spec 同步三模板动画说明
- magic-deck 设计借鉴指南（生成时按主题借业内优秀方案）：新增 resources/design-borrowing.md——内容叙事框架六式（金字塔/SCQA/STAR/黄金圈/英雄之旅/时间线，各带适用场景与落地方式）+ 业内优秀 PPT 风格库八套（麦肯锡咨询/苹果发布会/华为科技发布会/TED 演讲/学术答辩/投资 BP/政务党建/杂志画册，每套含内容·版面·配色·动画四维借鉴要点 + 模板/主题/转场/入场落地组合）+ 版面与 UI 领域借鉴八项（瑞士网格/Dieter Rams 十原则/苹果 HIG 动效原则/Material 层级/Tufte 数据墨水比/IBCS 图表规范/Bento 模块化/玻璃拟态）+ 交互与动画节奏六条（节奏总表/层级错落/翻页语言/强调克制/舞台感/无障碍）+ 主题→方案决策表十一行（主题词命中即套组合，含页数结构）+ 借鉴纪律（借鉴≠照搬/克制优先/一次一风格/拿不准就问）；SKILL.md 生成流程第 1 步挂载（content-guide 选骨架 → design-borrowing 锁风格）
- deck-stage 新增设计借鉴指南（.pptx 语境）：resources/design-borrowing.md 与 magic-deck 版同源思路但落地目标不同——静态可编辑 pptx 无动画，借鉴重心转结构叙事/信息设计/版面节奏/封面气质/演讲话术；八风格库落地为 theme+节色+页型+封面+话术五维组合；Tufte/IBCS 落到原生图表纪律（chart 去网格留基线/pie ≤5 类/同指标同节色）；动效借鉴转译为版面节奏（字号三级对比/留白即节奏/节色叙事递进/页数节奏）；演讲话术按 TED 结构（开场钩子 15 秒/数据解读三句式/过渡句/号召收尾）；新增纪律：封面截图 data-theme 必须与 data.json theme 一致、静态可编辑优先（原生形状能表达不截图）；SKILL.md 生成流程第 2 步挂载 + 规则速览补设计借鉴条

## 1.3.19（2026-12-08）

**本地目录配置跨系统写法统一：DIR 单字段化（九技能）**

- 配置语义变更：落盘根目录类配置从「DIR: auto + DIR_MAC/DIR_WIN 双字段」统一为「单字段 DIR + 跨系统注释」（macOS/Linux 写 ~/xxx（$HOME 亦可）、Windows 写 %USERPROFILE%\xxx（~ 亦可）、绝对路径均可；~ 由 AI 执行时按当前系统展开）。涉及九技能：article-to-html（CONFIG_VERSION 2→3）、prompt-pouch（4→5）、daily/weekly/annual/monthly/quarterly-report（5→6）、meeting-minutes（3→4）、deck-stage（2→3）——各 SKILL.md 版本机制节已附迁移规则（备份 → DIR_MAC 值移入 DIR → 删双字段 → 版本号 +1），用户侧下次执行时按规则自动迁移并告知
- meta-forge 锻造规范固化：forge-rules.md 机制二新增「本地目录配置统一规范」——新技能本地路径配置一律「单字段 + 跨系统注释」并注明谁负责展开 ~（脚本展开注明脚本名，纯 AI 流程注明 AI 展开）；禁止 auto + 双字段写法；与 DATA_SOURCES 清单内 mac/win 双键（同一数据源在两台机器的各自路径，语义不同）区分
- docs/designs/article-to-html.md 配置描述同步至 CONFIG_VERSION=3

## 1.3.18（2026-12-07）

**新技能 launchpad 星港发射台 + memory-recap 记忆回顾；船坞 workdock 工作台化升级；magic-deck 氛围模板与版式扩展**

- 新技能 launchpad（星港）：零依赖本地服务统一入口——dashboard 一页开完全部技能页面（锦囊直挂 / 船坞·谋定一键委派拉起 / 产物目录自动收录），收藏架 ~/forge-pages 丢任意 HTML 即开，自定义目录，双击桌面启动器即启动服务不依赖 AI，PUT 写回自动备份，DOCK_TOKEN 鉴权
- 新技能 memory-recap（记忆回顾）：会话收尾/开头把「主要思想 / 意图 / 重要提示词 / 下一步」提炼成交接快照 HANDOFF.md 落盘，可复用提示词分发到锦囊、关键决策分发到决策日志
- 船坞（workdock）工作台化升级：引导创建多个互不干扰的本地工作台（职业模板预选、主题/布局可选），模块市场装卸标签页，数据按工作台隔离（UUID 主键），写前自动备份 + 数据包/整目录导出导入 + 局域网共享（DOCK_TOKEN 鉴权）
- magic-deck 氛围模板与版式扩展：氛围模板 neon/aurora/paper/mesh/grain/cyberpunk/neumorphism/brutalism/y2k/memphis，演示氛围 parallax 视差/magnetic 磁吸/particles 粒子，标题文字动画 typewriter/whiteout/svg-stroke，版式扩展 split/immersive/quote/chapter/asym/dashboard，图文混排 profile/travel/gallery/feature，卡片翻转 + 图片溢出示例页
- docs/designs/ 24 份技能设计文档：每个技能的定位、设计理念、架构、工作流、关键文件与真相源、升级保护与后续路线
- 其余：.decisions/ 仓库决策日志；各技能 SKILL.md 与 resources 例行同步（mentor/meta-forge/prompt-pouch/one-pager/article-to-html/五报表技能等）

## 1.3.17（2026-11-17）

**谋定（mentor）补版本历史 + 页面补录与今日升级（@4 → @18）**

- 技能内新增 CHANGELOG.md：@1→@18 逐条版本历史（此前仓库 CHANGELOG 只记到 @3），SKILL.md 版本递增纪律补「升级同步记 CHANGELOG」一条，杜绝再滞后
- 页面补录 @4→@9：三处硬伤修复（quotes 涨跌%死列 / 涨跌色对齐 A 股习惯 / 默认主题对调）、hero 品牌升级（青铜天盘 logo + slogan，两版统一）、弹框遮罩层级 + 头部 sticky、网格阶梯卡片化（去 ECharts 依赖）、工具栏图标 + 文字标签、大盘行情区块（A股/港股/美股 8 指数三组，美股反色）
- 页面补录 @10→@13：刷新按钮异步轮询态（并发 409 提示）、回测按钮 + 后台回测接口（跑完自动开报告，修复 popup 拦截与按钮复用）、SVG 价格阶梯图 + 持仓市值占比堆叠条、弹框底部操作区一致化
- 页面补录 @14→@17：手机端 375px 适配（五类溢出清零、dvh 视口、chip 省略号）、卡片标题统计徽章（6 卡）、表格隔行斑马纹（含部署版 /admin 三表）、贵金属行情区块（伦敦金银/纽约金银，涨绿跌红仅参考）+ 华安黄金ETF 进网格池
- 今日两处升级（@18）：①头部「方案」pill 改下拉——pill 内嵌原生 select（appearance:none + SVG 箭头，移动端走原生滚轮），与弹框方案匣同源（data/presets.json），change 即切换（applyPreset 抽取复用：PUT config.json → active 更新 → PUT presets.json → toast，失败回滚同步下拉）；②回测报告新窗口 tab——点击时预开空白 tab 写「回测进行中」等待页（异步回调 window.open 易被弹窗拦截），完成后指向报告，弹窗被拦兜底退回当前页跳转，主页面不再被带走

## 1.3.16（2026-11-17）

**新技能 report-collector 通用数据采集器：五报表技能统一数据源**

- 新技能 report-collector（数据整备）：零依赖 Python 采集脚本，git（提交聚合 + 增删行数 + 日/周/月分布 + tag/merge 里程碑，内置生成物剔除表防 graph.json 噪音）/ file（文件与目录要点提取）/ remote（网络源拉取，失败静默跳过）三通道 → 标准 JSON 契约（schema_version 1）+ report-state.json 增量缓存 + 采集摘要反馈；全通道失败自动退回口述模式
- 五报表技能接入：日报/周报/月报/季报/年报的 SKILL.md 第 2 步与 DATA_SOURCES 意图路由改为「先跑 report-collector 取数（未安装则按 data-collection.md 手工路径降级）」，DATA_SOURCES 唯一真相源收敛到 report-collector 的 user-config.md（五报通用），各报自己的 DATA_SOURCES 为单技能补充源；五份 data-collection.md 重写为「运行通用采集器（首选）→ 手工收集（fallback）→ 会话口述 → 合并去重」四节，含各周期窗口参数与环比/同比另跑说明

- 四报表技能（周报/月报/季报/年报）echarts 本地化：skill 自带 assets/echarts.min.js（5.5.0）随产物一并落盘、页面改相对路径引用（内网离线可用），本地缺失自动回退 CDN 5.5.0（双保险）；reference.html 版本戳 +1（weekly@5/monthly@5/quarterly@5/annual@6）、SKILL.md 与 disk-and-html.md 同步（落盘清单补拷库步骤）；data-off 降级文案统一「图表组件未加载，图表不显示」
- 谋定方案匣内置四套预置策略：default（兜底）+ 新手稳健/均衡成长/进取积极（分阶段/分行情完整参数快照，普通投资者按阶段与行情一键切换；capital 占位与 targets 空池的切换提醒写入契约与指南）；SKILL.md 版本自检表述改动态（修复 @1/@2 漂移）+ 任务①/方案匣/规则速览同步，新增「补预置方案」入口（同名跳过、保留用户方案）；usage-guide 增「四套预置方案怎么选」选型表；reference.html 兜底内嵌同款四套种子（presets.json 缺失/损坏时方案匣仍显示四套预置方案）+ 版本戳 @3
- 五报表技能首次使用引导：SKILL.md 第 2 步加「首次使用引导」动作、五份 data-collection.md 追加第 5 节——无任何数据（数据源空 + 无口述）时先向用户说清三种取数方式（口述 / 贴文字文件图片 / 配置 git 数据源自动聚合）再生成，有 git 数据无口述时轻提示可补充业务结果；有数据时直接生成不打扰

- report-collector 装机引导：五报 data-collection.md 降级行补「采集器未安装时成稿末尾轻提示用户装 report-collector」、五份 usage-guide 新增「自动取数（可选增强：装 report-collector）」节（三步：装数据采集器 → 数据源加一下 → 自动聚合；不装自动退回纯口述）
## 1.3.14（2026-11-13）

**自定义模板升级保护宣导 + 备份滚动上限：改模板不丢、留档不堆**

- 六报表技能（日报/周报/月报/季报/年报/会议纪要）SKILL.md 点名「📝 自定义模板」节为升级保护区：改这里的内容升级永不覆盖，官方内置模板更新另存 user-config.upstream.md 对照；配置版本机制节新增模板保全声明（迁移只动 yaml 块字段、用户内容节原样保留）；usage-guide 同步修正模板节位置表述并补升级保护说明
- prompt-pouch 备份滚动上限：AI 代笔写回前备份、报修覆盖前备份、回炉升级前备份统一改为滚动只留最近 3 份、超出删旧——密集操作不再堆积 .bak 文件（页面自身 backup/ 双档机制不变）
- meta-forge 同步：机制二新增「用户内容节宣导」+ 静态门禁第 16 条；机制八新增「备份滚动上限」通用纪律 + 门禁第 17 条；template 回炉节模板同步
- docs 同步：architecture 双版机制表、usage-examples 双版回炉流程补滚动上限说明

## 1.3.13（2026-11-13）

**one-pager 模板坞收窄适配 + 点选不收起 + × 关闭（@15）；锦囊与元锻炉新增版本自检机制**

- one-pager 模板坞：宽度从 720px 收紧到 480px（内容适配不再占屏八成）；点选模板不再自动收起（用户连点对比不同模板效果），改由面板右上角 × 圆钮关闭、把手可重开；版本戳 one-pager@14 → @15
- prompt-pouch 版本自检全时机：每次调用（生成/初始化/维护/取用/打开）先静默比对页面版本戳与模板当前版（两行 meta、零网络、不碰数据），结果只影响提示不影响执行；提示分场景——打开时主动询问升级（附更新点清单，回炉升级沿用原页 pouch-id、prompts.json 数据不动）、维护/取用收尾一句话轻提示、拒绝后本次会话静默
- meta-forge 机制八新增「工具型产物版本自检」：澄清清单新增产物类型一问（工具型/快照型分流），锻造工具型技能（固定页面反复打开、数据累积）自动植入全时机版本自检 + 场景分级提示；验证环静态门禁新增对应检查项，template 回炉节模板同步工具型分支

## 1.3.12（2026-11-13）

**one-pager 特许模板「氛围响应」：六款风格固有色随主题明暗冷暖适配（@14）**

- 问题修复：acid / glitch / vaporwave / 水墨 / 宫廷 / 青绿山水六款特许模板此前硬编码风格本体色，切换主题时只有页面壳（换肤坞 / 容器）在变、海报主体纹丝不动——用户反馈「主题切换只是浏览器的壳在变化」
- 氛围响应方案：特许本色一律改为 CSS color-mix() 与主题变量按比例混合——背景色混 var(--bg) 22%、强调装饰色混 var(--accent) 20%、墨字混 var(--text) 20%、灰字混 var(--muted) 25%，本色主导（气质不丢）又随主题明暗冷暖微调（切换有感），零映射表天然覆盖全部 25 主题
- 渐变兼容：34 个交互换肤 HTML 的瞬态过渡列表统一加 background 属性——纯色背景（宣纸底 / 山峦等）切主题平滑渐变，渐变背景按浏览器标准离散切换；既有 color / border / 阴影渐变不受影响
- 版本戳 one-pager@13 → @14

## 1.3.11（2026-11-13）

**换肤渐变全覆盖：22 份安装引导页补齐过渡，12 模板缓动升级 Material 标准曲线**

- 盘点补漏：skillforge-guide.html 安装引导页（仓库根 + 21 个 skill resources 下同源副本）此前点色瞬切，本轮全部补齐瞬态 .theming 渐变机制，与 12 个产物模板同款效果
- 缓动升级：过渡曲线由默认 ease 换为 Material Design 标准缓动 cubic-bezier(.4,0,.2,1)——快启柔收，切换观感更利落专业；时长 0.45s 不变
- 12 模板版本戳再 +1：日报/周报/月报/季报 @3→4、年报/会议纪要 @4→5、锦囊 @16→17、一页纸 @12→13、文章页 @3→4、热力图/收集台 @2→3、演示稿 @3→4
- 说明：封面模板（deck-stage cover-template）主题由 AI 生成时静态写入、无交互换肤，无需过渡；未引入 View Transitions API——整页快照交叉淡化适合路由切换，换肤场景颜色过渡观感更干净，不叠加双重动画

## 1.3.10（2026-11-13）

**one-pager 主题面板点色不关闭，改由 × 按钮收起（@12）**

- 25 色面板点选主题后不再自动折叠，可连续试色对比效果；面板右上角新增 × 圆钮（悬浮于色板角上，随主题换色），点 × 收起，底部「主题」标签随时可重新展开
- 模板坞保持原交互（选中即收起，无 ×）：主题是反复试色的场合，模板是选中即定的场合
- 版本戳 one-pager@11 → @12（面板交互变化）

## 1.3.9（2026-11-13）

**十二模板主题切换渐变：换肤不再生硬闪切，全页颜色 0.45s 平滑过渡**

- 换肤机制升级：点击换肤坞/主题面板的瞬间给 <html> 挂瞬态 .theming 类（650ms 后自动摘除），期间全页背景/文字/边框/阴影/SVG 填充描边六项颜色属性以 0.45s 匀速渐变，切换如墨晕开；平时类不存在，各元素既有动画与 hover 零影响
- 细节三保障：页面加载恢复记忆主题不触发动画（首屏不闪）；快速连点换肤计时器防抖互不打架；系统「减弱动态效果」偏好自动跳过渐变（无障碍惯例）
- 版本戳全量 +1：日报/周报/月报/季报 @2→3、年报/会议纪要 @3→4、锦囊 @15→16、文章页 @2→3、热力图/收集台 @1→2、一页纸 @10→11、演示稿 @2→3（旧产物说「升级旧页面」即可回炉换新）

## 1.3.8（2026-11-13）

**报告七技能数据收集配置归位：配置落 user-config，机制文档收敛（五件套 v4 / 会议纪要 v3）**

- 数据源配置统一归位：DATA_SOURCES / REPO 等数据收集配置一律只写 user-config.md（升级保护区，永不覆盖）；机制文档（data-collection.md / content-rules.md / collect.md）顶部加「不是配置区」定位声明，内置 YAML 清单示例移除，只留收集规则（type 行为 / git 命令模板 / 行数口径 / 合并去重）
- 日报/周报/月报/季报/年报 CONFIG_VERSION 3→4：升级后首次执行自动提示「数据收集配置归位」，已填数据源原样保留；此前误写在机制文档里的数据源，提示手动搬回 user-config.md
- 会议纪要 CONFIG_VERSION 2→3：素材来源节加定位声明，DATA_SOURCES 注释按实际支持类型（file）修正
- 提交热力图 / 发版说明：collect.md 顶部补定位声明（配置无变化，版本不动）
- 种草文 prompt-pouch-intro.md 升级图文版：嵌入 10 张锦囊功能截图与 ▲ 交互说明（配图落 docs/prompt-pouch-intro/，仓库页直接渲染）

## 1.3.7（2026-11-13）

**prompt-pouch 修复全屏弹框按钮被换肤坞遮挡（@15）**

- 换肤坞 z-index 1001 → 40：归位为页面层（低于弹框 50 / 确认框 300 / 通知 400），全屏弹框右下角「取消 / 复制」按钮不再被五色圆点遮挡
- 版本戳 prompt-pouch@14 → @15（层级修复）

## 1.3.6（2026-11-13）

**prompt-pouch 填充面板全屏变量区收缩，空白让给预览区（@14）**

- 全屏态变量输入区由 flex 均分改为按内容收缩（flex:0 1 auto）：变量少时中部不再出现空白，腾出的空间由顶部模板预览与底部复制结果两区分食；变量多时限高 45vh 滚动兜底，不挤爆
- 编辑弹窗全屏内容输入框弹性吃满保持（fp-fields 显式 flex:1，不受基础规则影响）
- 版本戳 prompt-pouch@13 → @14（全屏布局调整）
- 注：1.3.5 因 npm staged 冲突误发、已在 registry 弃用（内容与 1.3.4 重复），版本号顺延至 1.3.6

## 1.3.4（2026-11-13）

**prompt-pouch 弹窗全屏 + 填充面板预览区加高（@13）**

- 三个弹窗（详情 / 变量填充 / 新增编辑）头部新增 ⛶ 全屏按钮（置于头部最右）：一键铺满 96vw × 96vh，再点 ⤡ 或关闭弹窗自动还原；详情内容区、填充面板顶部预览与底部实时结果按 flex 弹性分配剩余高度，变量少时两区都放大、变量多时自动收缩且滚动兜底
- 填充面板常规态预览区加高：顶部预览 110px → 220px 上限，底部实时结果 textarea 96px → 150px
- 编辑弹窗全屏态内容输入框弹性吃满剩余空间（min 40vh 保底，仍可手动拉伸）
- 版本戳 prompt-pouch@12 → @13（页面交互与布局变化）；SKILL.md / usage-guide.md 同步（顺手修正 usage-guide「详情弹窗限高 52vh」历史笔误为 56vh）

## 1.3.3（2026-11-13）

**prompt-pouch「取用」任务类型 + 调优/效果反馈闭环（@12）**

- 新增「取用」任务（先查后用）：说「锦囊里有什么适合 XX 的」→ AI 读 prompts.json 语义匹配列候选（序号/标题/分组/匹配理由），选定直接套用执行；日常任务（写日报/周报/复盘/邮件等）动手前先静默快扫锦囊——有模板告知并套用、无则完成后轻问是否入囊；SKILL.md 任务类型三类→四类，usage-guide 新增第 11 条取用与「主动取用」场景
- 调优与效果反馈闭环：说「这条不好用，帮我改」→ 读原文 + 反馈 → 改版对照（旧→新）→ 确认写回（updatedAt 时间线可查）；说「这条好用」→ 记入可选 notes 字段（AI 代笔专属），页面详情弹窗新增「📝 使用心得」区只读展示（无则不显示，旧数据兼容），data-format.md schema 示例/字段约定/维护规则三处同步
- user-config.md 对齐 SkillForge 规范形态：yaml 围栏 + 「⚙️ 默认配置」小节 + 顶部升级保护说明 + 底部临时口头要求引用块（键值不变，CONFIG_VERSION 仍 4）
- 版本戳 prompt-pouch@11 → @12（详情弹窗新增使用心得区，页面结构变化）

## 1.3.2（2026-11-13）

**prompt-pouch 页内使用场景三处布道 + 功能体检**

- 功能体检全绿：18/18 卡片数、零 JS 报错，搜索/详情/删除确认/新增/排序/换肤全交互验证通过；删除非空分组走 toast 保护提示（组空才弹确认框，均设计内）；模板页三级兜底探测 404 为设计内行为
- 页内「锦囊用法」侧栏说明卡与「使用帮助」面板（4 段扩 6 段）补充对话保存场景：对 AI 说「把上一轮/最近几轮对话存进锦囊」两段确认入囊、删除先确认且落盘前留 prompts.json.bak-时间戳、「回退/恢复锦囊数据」选档回滚
- usage-guide 新增「典型使用场景」章节：对话沉淀 / 从零开始 / 对话删除与回退 / 换电脑迁移
- 版本戳 prompt-pouch@10 → @11（帮助面板结构变化）

## 1.3.1（2026-11-12）

**日报/周报模板示例数据通用化 + CSDN 推广文图文改版**

- 日报/周报 reference.html 模板示例彻底通用化：清除全部真实工程名/组件名/产品专名（srf-web-user/srf-web-wx/srf-web-h5-teacher、MyServiceMenu/PaymentZone/ServiceMenuGrid、MoreServicesSection/StudentProfileCard、DISPATCHING、邻音号、萤火、43001、wsprobe、APK、微信/支付宝、观众端等），业务端名与具体组件名一律换通用表述（多端、菜单/支付/网格等模块、信息卡片、支付渠道绑定、应用安装包版本门禁、观看体验等），仅保留业界通用技术术语（客户端/服务端/网关、API/JWT/SSL 等）与量化数据；DOM 展示区与 TXT 复制源逐处同步；weekly 示例「对外称呼正名」语句顺带修通
- CSDN 推广文图文并茂改版：换标题 + 六张技能实拍截图 + 两张 mermaid 结构图

## 1.3.0（2026-11-12）

**prompt-pouch 原生弹框清零：页内统一确认弹框三形态**

- 新增 cfMask 统一确认弹框（确认 / 提示 / 输入三形态），Promise 化 uiConfirm / uiAlert / uiPrompt；11 处原生 window.confirm / alert / prompt 全部收编——删除提示词/分组、标签快捷加、覆盖导入、恢复备份（损坏提示 ×2 + 覆盖确认）、自动备份授权（「授权目录」/「暂不」双语义）、更换备份目录，浏览器原生白底弹框清零
- 弹框风格与页面同源：复用 .modal-mask 遮罩体系（毛玻璃 + 弹入动画），吃五主题变量（暖棕金 / 深蓝科技 / IDEA 黑亮 / IDEA 白亮 / 薄荷绿自动换色）；危险操作（删除/覆盖/恢复）确认键红调按钮；Esc / 遮罩点击均可取消，prompt 形态 Enter 提交、默认值回填
- 版本戳 prompt-pouch@9 → @10；usage-guide 补充「统一确认弹框」说明条目

## 1.2.0（2026-11-12）

**海报国风八式 + 双坞折叠 + 目录能见度三件套**

- one-pager 国风雅韵组三套（水墨 / 红金宫廷 / 青绿山水，风格本体固定色相特许）+ 场景专用水印公文一套（跟随主题令牌）：28 → 32 套布局模板，七组流派 × 25 套配色主题 = 800 种版式（one-pager@2 → @10）；主题坞升级三件套——色点 14 → 18px、hover 弹出主题名浮签、把手常显「主题 · 当前主题名」
- one-pager 模板坞 / 主题坞折叠展开：默认折叠成胶囊把手不遮主体（把手实时显示当前模板名 / 主题名），点把手展开、选中自动收起
- prompt-pouch 排序下拉改自绘组件（弹框吃五主题变量，下拉选项与弹框统一主题渲染）+ 排序箭头贴边修复（自定义箭头留出边距）
- 目录能见度三件套：新增 SKILLS_CATALOG.md（21 技能逐条中英双语独立简介，供 skills.sh / awesome-claude-skills 等目录收录与文章引用时整段摘录）；README 双版 one-pager 漂移修复（8 套×10 主题 80 种 → 32 套七组×25 主题 800 种）+ 文档导航挂 CATALOG / 文章 / 素材包；新增 docs/articles/ 两篇实操文章（用 AI 技能包管提示词、AI 写日报的正确姿势）；新增 docs/directory-submission.md 目录收录素材包（awesome-claude-skills PR 素材与步骤 / skills.sh 发布指引 / gh 登录指引）
- skillforge-guide（根引导页 + 21 技能内置 txt/html 双版）通用小抄补文档入口行：SKILLS_CATALOG.md / docs/articles/ / docs/directory-submission.md

## 1.1.0（2026-11-12）

**技能丰收季 8 连发：13 技能扩至 21 技能七分类 + 内置使用指引 + 主题体系对齐**

- 新增 8 个技能（七分类成型）：报表汇演补 team-report-collector（团队日报收集台：口述 / 文件批量 / 页面导出三路收日报 → reports.json 数据真相源 + 单文件离线收集台 HTML + 按日期分组汇总 md）；文档装裱补 twin-docs（中英孪生文档：术语表对齐、逐项对应、双向同步检查）与 one-pager（一页纸海报：大标题渐变 + 金句 + 要点块 + 可选 PNG 截图）；工程提效补 release-notes（版本标签间提交 → 中英双语发版说明 + CHANGELOG 条目 + npm 发布自检清单）；新设数据整备类（data-prepper 清洗结构化 + commit-heatmap 提交热力图）；新设沟通协作类（decision-log 决策日志，meeting-minutes 与 prompt-pouch 迁入）；技能自造补 skill-doctor（技能体检：静态检查 + 三段式报告行级定位）；cli.js CATEGORIES 七分类映射与 README 双版同步登记
- 内置使用指引：每个技能 resources/ 内置 skillforge-guide txt+html 双版；SKILL.md 加「skillforge 怎么用」整体咨询触发规则；guide 典型链路卡场景分条（html 四卡 20 条 + txt 同步）；根 index.html 跳转 skillforge-guide.html，GitHub Pages 根地址直达在线引导页；README 双版链接改绝对地址 + package.json 补 homepage 字段
- 主题体系对齐：team-report-collector 收集台从双主题升级五主题（tech/biz/mono/light/warm 12 核心契约）+ 科技感背景层四件套 + 容器加宽 clamp(640px,60%,1200px)；one-pager 海报从三主题升级五主题 + 背景层 + 要点块三列网格铺满版心（模板升级 one-pager@2）；收集台与海报换肤坞固定右下角（right/bottom 18px）对齐报表体系
- 升级命令文档补全：README/install/usage-examples/guide 共 43 份文档补充 npm update -g skill-forge-hub（升级 CLI 本体）与 skill-forge update（升级技能）两层口径，非技术用户照抄即可
- 文档体检修复：README.en 技能清单补齐丰收季 8 行；README 双版年报口径对齐（多源数据，开发类用户可聚合 git 全年提交）；收集台「双主题」、海报「三主题」旧表述清零；产物型技能落盘后强制对话报告产物路径；meta-forge 生成技能内置 SkillForge 指引
## 1.0.7（2026-11-12）

**文档中英分离 + meta-forge 坑教训全量入规**

- 文档中英分离：README/docs/CHANGELOG 由中英混排改为纯中文 + 纯英文一一对应（README.en.md、docs/install.en.md、docs/architecture.en.md、CHANGELOG.en.md，全量英译 0.1.0→1.0.6），每份文档顶部互相链接切换；architecture 机制表四大 → 八大（CONFIG_VERSION 钥匙 / user-config 抽离 / reference 双轨 / 自检纪律 / preserve 保护清单 / 多文件隔离 / 零侵权脱敏离线 / 产物升级回炉，与 forge-rules 编号对齐）；README 两版「配置留在 SKILL.md」旧表述改为配置出站 user-config.md；package.json files 补 README.en.md 与 CHANGELOG.en.md
- meta-forge 坑教训入规补全：①仓库登记清单补 package.json files——1.0.5 体检③教训（漏 monthly-report/meeting-minutes/quarterly-report 三技能，装包却无技能）正式入规，登记后跑 `npm pack --dry-run` 验证；②验证环补自愈块双检查——静态门禁 A-14（HTML 内嵌 JS 含 id meta 校验 + 路径键自愈回写 + console.warn 报警）+ 运行时实测 B-5（改坏 id meta → 重开自愈为合法 v4 + 记忆经路径键恢复），机制六执行层自愈从此有验证兜底；SKILL.md description/流程第 4-5 步/usage-guide/README 中英文同步

## 1.0.6（2026-11-12）

**meta-forge 规范与模板对齐：三大实战教训入规 + template 模板现代化**

- template/ 模板对齐 forge-rules 新规范：SKILL.md 重写（第 0 步读 user-config、配置版本机制节、产物升级回炉节（条件）、文档同步自检纪律节、交付自检硬门禁）；新增 template/user-config.md（CONFIG_VERSION: 1 + 保护声明）与 template/resources/usage-guide.md（咨询应答模板）；README 拆掉「配置必须留在 SKILL.md」旧句改为配置出站
- forge-rules 机制三补入场动画兜底：reference.html 含滚动入场动画（IntersectionObserver + JS 门控）必须带 2s 兜底 setTimeout 强制全显——IO 不触发的环境（headless 截图/打印预览/PDF 导出/嵌入式 webview）卡片不得永久隐藏（meeting-minutes 1.0.5 空白截图教训入规）
- forge-rules 机制六补页面执行层自愈：id meta 非法/缺失时按路径键（sf-heal: + pathname）自愈为标准 UUID v4 并回写 meta、console.warn 报警——执行层第三防线入规
- forge-rules 机制八补用户数据类细则：深升级重建必须沿用原页稳定 ID meta 值（换 ID = 数据失联），数据文件一概不动
- 验证环扩充：静态门禁加第 13 项（入场动画兜底检查）；运行时实测加第 4 项（headless 截图验证内容完整，截图空白即失败）
- meta-forge 自身对齐：SKILL.md description/流程第 3 步/规则速览补 preserve 保护清单与机制条件（含 HTML 加机制三七八、localStorage 记忆加六、半定制资产加五）；usage-guide 机制清单对齐 forge-rules 八项编号；user-config.md 修复 CONFIG_VERSION 行尾注释吞掉 DIR 行的换行 bug

## 1.0.5（2026-11-12）

**月报技能上线：monthly-report + 报表家族四选一分流 + 登台月报映射**

- 新增 monthly-report 技能：四段式月报（月度概览/本月关键成果/问题与改进/下月计划），差异化资产——数据卡环比小字（较上月 ±x%，绿涨红跌）、W1-W4 周时间线、月度日历热力图（echarts calendar heatmap，CSS 变量驱动五主题换肤）；数据收集支持 git 月度聚合 + 环比上月同口径 + 日历热力图逐日统计；自然语言月份定位（这个月/上个月/近一个月/2026-10）；与三报表同构：12 行业词典、自定义模板、五主题深蓝面板、content-png 截图
- 分流升级：日报/周报/年报 SKILL.md 周期歧义分流 三选一 → 四选一（日报/周报/月报/年报）
- 登台联动：deck-stage 报告四件套（补月报段映射：概览→overview、成果→timeline W1-W4、问题/计划→bullets、日历热力图→chart-heatmap）；usage-guide 示例补月报
- CLI 与文档：cli.js CATEGORIES 报表汇演收编 monthly-report；README 分类行/技能表/安装命令同步
- 实测：月度 reference.html headless 渲染四段卡片 + 日历热力图 + 换肤坞全通过；content 截图高度公式实测校准（760 宽基准 ~2020px + 条目增减线性外推），修正旧公式低估截断问题

**纪要系列分组 + article 落盘治理 + ID 唯一性加固 + 体检四修 + 文档双语化**

- 纪要系列分组：meeting-minutes 新增 SERIES_GROUP 三态（auto 自动提取系列名建 meetings/{系列名}/、series 一律系列目录、off 纯月份平铺）；系列名提取规则 + 目录名非法字符清洗 + 改口机制（「这个系列叫 XX」当次改 /「以后这个系列叫 XX」永久记）+ 一次性整理指令（扫全部旧纪要 → 移动计划确认 → 三段式报告，不删空月份目录）；CONFIG_VERSION 1→2
- article-to-html 落盘治理：截图按篇隔离 文章截图/<标题slug>/C00-封面.png（消掉「章节截图」冗余层，多篇同名不再互相覆盖）；DIR 配置化（DIR: auto + DIR_MAC 默认 ~/articles + DIR_WIN，目录不存在回退用户主目录）；同名不同篇 slug 追加 -2/-3 序号；CONFIG_VERSION 1→2
- ID 唯一性两条加固：①格式定死——crypto.randomUUID() 标准 UUID v4（8-4-4-4-12 十六进制小写），禁止手写变体/沿用占位与旧值；②落盘前查重——写文件前顺扫落盘目录本技能命名 html 读各 id meta，撞号重掷。三层防线：8 技能 SKILL.md 生成规则 + 9 技能 reference.html「格式自愈块」（meta 非法/缺失时按路径键自愈为合法 v4，同路径跨打开稳定复用，console.warn 显性报警）+ meta-forge forge-rules 机制句与验证环；Playwright 9/9 实测通过
- 全仓体检四修：①quarterly-report user-config CONFIG_VERSION 1→3（内容已是 v3 形态，版本号漏 bump）；②prompt-pouch 补 sf-template@2 版本戳 + SKILL.md「产物升级（回炉）」节（深升级重建必须沿用原页 pouch-id——IndexedDB 用户数据按 pouch-id 命名空间，换 ID 即数据失联，prompts.json 数据文件一概不动）；③package.json files 补 monthly-report/meeting-minutes/quarterly-report（npm 包此前缺失这三个技能）；④meeting-minutes 补 2s 入场动画兜底 setTimeout（IntersectionObserver 不触发的环境——headless 截图/打印预览——卡片永久隐藏缺陷，与其余报表族对齐）+ 版本戳 @2→@3
- 文档双语化改造：README 重构为中英双语全量对应 + 新增「产物画廊」（6 张技能成品真实截图，图文并茂）；拆分 docs/install.md（两种安装方式/命令参考/升级与配置保护机制详解）+ docs/architecture.md（目录结构/技能形态/四大机制/拆分规范），全部中英对照

## 1.0.4（2026-11-11）

**图表 echarts 化 + 数据源通用化 + 升级机制强化**

- 图表 echarts 化：周报/年报四类图表（月提交柱图/日提交柱图/环形图/热力图）改 CDN echarts 渲染（jsdelivr 5.5.1）——五主题联动换肤、shot 截图模式停动画、离线自动降级提示（.ech-off 提示文案）；修复 weekly 概览 DOM 闭合层级（ov-bento 九子结构归位）与环中心文字溢出
- 数据源通用化：三报表新增 DATA_SOURCES 数据源清单（git 仓库聚合 / file 文件目录 / remote 远程源三类型示例，mac/win 双字段），默认模板不再出现真实机器地址（~/reports、%USERPROFILE%\reports 通用路径模板）；CONFIG_VERSION 2→3；deck-stage/prompt-pouch 模板值同步通用化；全仓零真实地址残留
- 升级机制强化：①新增 .installed-manifest 安装清单——升级时只清理清单内官方已删除的文件与空目录，用户自建文件一律不动（旧版本安装无清单时跳过清理，升级后补写清单）；②article-to-html 植入 .preserve 保护清单（design-system.md 永不覆盖，官方更新另存 .upstream 对照）；③meta-forge 机制五——.preserve 清单条件植入规范 + 校验清单 4b 项
- 验证：升级机制三场景真机测试 12 项断言全过（旧版无清单升级 / 官方删文件精准清理 / 用户自建与定制文件保护）

## 1.0.3（2026-11-11）

**窄屏分辨率适配 + 图表默认动画补齐**

- 窄屏适配：三报表 <680px 断点收敛（wrap 满宽流式、边距收窄、h1 统一 26px，clamp 640px 下限不再横向溢出）；年报月提交柱图 12 列 flex 收缩 + tip 浮层首末列锚定；周报日提交柱图 tip 长文本换行限宽；封面 <1280px 视口等比缩放预览（calc 除法 length÷length 类型正确，截图走 headless 1280×720 不受影响）
- 图表默认动画：年报月提交柱图 cbGrow 生长动画（对齐周报）；周报环形图 ringSweep sweep 描边（--ring-offset 数据驱动，动画自动停到目标值）；周报热力图 hmOn 错峰点亮（上午/下午/晚上三批）
- 验证：九档视口（1920→390）溢出全清零；封面视觉右缘逐档精确贴边；动画时序采样 + 中间态截图验收；pageerror 零

## 1.0.2（2026-11-11）

**三报表滚动入场：视口外卡片滚到才上浮渐显**

- 滚动入场：初始视口外的卡片滚到视口才上浮渐显（首屏卡维持加载错峰动画；IntersectionObserver + html.js 门控，无 JS/打印/截图模式一律全显）
- translate 独立属性不碰 transform——hover 3D 偏转零冲突；入场完即清 transition-delay 不拖慢 hover；stagger 70ms 封顶 280ms；2s 兜底强制显示

## 1.0.1（2026-11-11）

**发布后三连修：三报表 mono 氛围换装 + 锦囊四层科技氛围 + 日报/周报噪点退隐**

- 日报/周报/年报 mono 氛围换装：黑色主题下条纹留存、颜色去彩——星点改中性灰白、网格/扫描线/光带随 --scan-dim 改用 IDEA 文本色低透明度灰白，body 纯色 #1e1f22 不再被蓝色氛围污染（此前泛蓝 (38,45,60)，换装后纯背景像素级恢复纯正 (30,31,34)，条纹行灰白中性）；tech/biz/light/warm 氛围照旧
- 日报/周报 mono 噪点层退隐：body::before 灰度颗粒在 mono 下 display:none（年报/锦囊本无噪点），纯背景与年报逐像素一致；有色主题噪点照旧保留
- 锦囊披四层科技氛围：网格/星点/扫描线/光带与三报表同源（透明度淡半档不扰读），卡片加 8px 细横纹，mono 换装灰白

## 1.0.0（2026-11-11）

**1.0.0 正式版**：历经 0.1.x—0.5.x 十余版锤炼，九技能 + 升级保护 CLI + 五主题体系均已稳定，正式转正。本版收口三项大改：全坊体检三修、CLI init/update 机制审查修复、锦囊续锻（两段确认/标签全交互/emoji 面板/弹框放大/背景正名）。

**全坊体检三修：意图分流 + 使用指导 + 锦囊三功能**

- 意图分流①：magic-deck（HTML 网页幻灯）与 deck-stage（.pptx 可编辑文件）加「意图边界」节——「做 PPT」未言明形态时 AskUserQuestion 二选一，不再两个 skill 撞车；顺带修正 magic-deck description 遗留「十六套主题」→「十七套」
- 意图分流②：日报/周报/年报加「0.5 周期歧义分流」——「写总结/工作总结」未言明周期时 AskUserQuestion 三选一，不擅自默认
- 意图分流③：spec-doc2spec / spec-spec2doc 的 description 补用法咨询触发词（问「怎么用/使用说明」时走 usage-guide 应答，不再漏触发）
- 使用指导：article-to-html 的使用说明从 SKILL.md 抽出为独立 resources/usage-guide.md（「文章装裱师使用指南」），与工坊其余 8 个技能对齐
- 锦囊三功能：①导入/导出——顶栏「⤓ 导出」下载全量 JSON 备份（带时间戳）、「⤒ 导入」选择文件整库覆盖（导入前自动备份可回滚，未授权目录禁用导入）；②标签点击过滤——点卡片标签即按标签筛选（顶栏胶囊显示当前标签、点 ✕ 或再点同标签取消、切分组自动清除，与搜索叠加）；③分组侧栏拖拽排序——分组条拖拽重排 groups 顺序（授权目录即写即存，未授权生成「分组顺序调整为…」指令给 AI 落盘）

**CLI init/update 机制审查修复**

- 复制排除杂质：copyDir 跳过 .DS_Store/.git 等元数据文件，不再随技能复制进用户目录
- 升级结构同步：新增 pruneDir——升级前清理官方已删除的文件与空目录（历史只增不删的废弃文件不再残留）；user-config.md、.preserve 清单文件、.upstream 对照、.bak- 备份、node_modules 依赖一律不动
- 三选一 [3] 差异化：[3] 稍后处理不再生成 .upstream 对照文件（与 [2] 保留我的真正区分开）；配置内容与官方一致时自动清理旧 .upstream 对照
- deck-stage 补「配置版本机制（升级保护）」节（当前要求版本 2），与工坊其余技能对齐；全目录「四主题」表述同步为五主题（含 light IDEA 白亮）
- prompt-pouch 机制节补显式「当前要求版本为 4」声明
- README 升级保护说明同步（三选一 [3] 语义 + 新增「结构同步」条目）

**锦囊续锻：批量整理两段确认 + 标签全交互 + emoji 快捷面板**

- 批量整理升级两段确认：第一段定条目（默认 AI 智能打标——每条自动配 1-3 个语义标签，用户可改可删 + 插值泛化建议）→ 第二段定分组（归组理由 + 新组推荐名）；条目少（≤3 条）两段合一
- 标签全交互：卡片标签悬停出「✕」点删单个标签、标签不满 3 个悬停出「＋」快速加标签（授权目录即写即存，未授权生成指令交 AI）；与既有点击过滤、编辑表单改标签组成闭环
- 分组弹窗 emoji 快捷面板：图标输入框下方预置 95 个常用 emoji 网格（9 列可滚动，点击即填入、当前选中高亮），输入框保留手输/粘贴任意字符
- 分组弹框放大：弹框宽度 460→640px，emoji 面板字号 17→28px、格子间距加大、可视区加高（96→200px 多行展示），观感更舒展
- mono/light 主体背景正名：body 三层合成背景（顶部光晕 + 网格线 + 160° 渐变）改为主题纯色——mono 纯 #1e1f22、light 纯 #ffffff，消除「上灰下黑」渐变断层，与 IDE 编辑区观感一致（tech/mint 保留原氛围背景）

## 0.5.5（2026-11-11）

**全坊主题换装 IDEA 黑亮 + 新增 IDEA 白亮**

- mono「黑」主题升级为 IDEA 黑亮（JetBrains New UI Dark 官方色系）：编辑区/主体 #1e1f22 + 面板/弹框 #2b2d30 + 描边 #3c3f41 + 文字 #dfe1e5 + IDEA 蓝 #3574f0，修正上一版老 Darcula 色板（#2b2b2b 系）与 IDE 观感不符的问题
- 新增 light「白」主题（IntelliJ Light 官方色系）：白编辑区 #ffffff + 浅灰面板 #f2f2f2 + 描边 #d1d1d1 + IDEA 蓝 #2675bf
- 覆盖范围：锦囊（四主题→五主题）、日报/周报/年报（四主题→五主题）、magic-deck（十六主题→十七主题）、deck-stage（四主题→五主题），换肤坞/主题数组/文档清单全同步
- article-to-html 不参与：A 款四主题是「主色调 accent」体系非明暗语义，D 终端极客（黑）与 C 极简白（白）已由风格款覆盖

## 0.5.4（2026-11-11）

**锦囊交互完善（SKILL.md）**

- 意图识别与确认：明确入囊触发短语（把这段话/这段对话/这个文件加进锦囊等）；模糊意图（「保存这个」）先确认再执行；普通对话不触发文件操作
- 已有页面三分支：创建时目录已有页面 → 打开现有（推荐）/ 覆盖重建（旧页面 .bak 备份，数据目录不动）/ 取消
- 落盘确认：写回前展示待写入内容等用户确认（「直接存」则跳过）；分组智能匹配（语义匹配现有分组并说明理由）
- 插值泛化建议：新增/整理时识别可泛化具体词，建议改 {变量}（附改写示例与复用效果），用户确认才改

## 0.5.3（2026-11-11）

**锦囊数据目录正名：cache/ → data/**

- DATA_DIR 默认值 `cache` → `data`（语义正名：目录放的是全量数据不是缓存，缓存语义留给将来真正的过程性缓存）；CONFIG_VERSION v3 → v4
- 页面读侧三级兜底：`data/prompts.json` → 旧默认 `cache/prompts.json` → 根目录旧平铺文件；写侧一律写 `data/`；页面文案全部同步
- 升级迁移：AI 发现 v3 旧默认 cache/ 目录 → 备份后改名迁移为 data/ 并告知用户（用户显式自定义目录名则尊重不动）

## 0.5.2（2026-11-11）

**锦囊 mono 主题换装 JetBrains Darcula**

- 从「Linear 式纯黑」改为 Darcula 官方色板：背景 `#2b2b2b` / 面板 `#3c3f41` / 卡片渐变 `#313335` / 正文蓝灰 `#a9b7c6` / 边框 `#4e5254`——深灰底 + 蓝灰字 + 灰阶面板，与 JetBrains IDE 观感一致，久看不累
- 组件适配全面蓝灰化：魔法棒/图标滤镜、标签、星标、弹层、输入区、卡片内描边与 hover 描边、换肤坞色点
- 主题名同步：「极简黑白」→「Darcula 深灰蓝」（SKILL.md / user-config.md / usage-guide.md / 换肤坞 title）

## 0.5.1（2026-11-11）

**自检闭环补全**（交付前硬门禁，四技能全覆盖）

- magic-deck：SKILL.md 加「2.5 交付前自检」（Playwright 零报错 + 逐页翻完 + 首中末三页截图自查），新增 `resources/content-guide.md` 内容适配手册（内容气质→版式 / 领域→成套模板 / 页数节奏 / 图表选型）
- 锦囊：SKILL.md 加「2.5 交付前自检」（json 机器校验 + 页面零报错 + 卡片数等于数据条数）
- deck-stage：步骤 5 校验强化为「交付前自检」硬门禁（slide XML 数量与 pages 一致、每页非空）
- template：新技能模板加「3.5 交付前自检」占位（按技能类型选自检手段）

## 0.5.0（2026-11-11）

**新增**

- **deck-stage 入坊**：报告 / 素材转专业 .pptx 登台文稿——三问交互（素材 → 页骨架表 → 成片方式），常规页原生可编辑（数据卡/时间线/柱图/饼图/折线），封面与结尾页 HTML 截图保真，每页可带演讲备注；视觉与报表同源（tech/biz/mono/warm 四主题）
- magic-deck「💼 领域」Tab 二十一套成套模板（六分类，一键生成整套页面，两段确认可撤销）
- magic-deck 新增 `resources/usage-guide.md`（使用咨询应答源），SKILL.md 步骤 4 挂接

**改进**

- 锦囊时间字段精确到时分秒（卡片 / 详情时间线 / AI 文案）
- 锦囊默认落盘结构调整：数据与备份子目录化（`cache/prompts.json` + `backup/` 滚动备份），`DATA_DIR` / `BACKUP_DIR` 可配置，旧平铺结构兼容读取
- 锦囊侧栏局部滚动（分组多时收藏+分组区滚动，「全部」/新建分组/用法固定）+ 弹框加宽 + 备份区按钮不换行
- magic-deck 模板面板弹框加宽；「职业」文案统一改「领域」（更通用，适配六分类）
- CLI：init/update 对带 package.json 的技能做依赖检测（缺 node_modules 时提示 npm install）
- README 重写：补命令参考（完整参数表）、deck-stage 登记、目录结构全量更新、过时文案修正

**修复**

- **npm 包内容遗漏**：0.4.0 的 `files` 清单漏了 prompt-pouch（包内没有锦囊），已补上并加 deck-stage

## 0.4.0（2026-11-10）

- magic-deck 模板运行时切换：工具栏「🎨 模板」面板五套版式即点即换（全部页/仅本页/勾选页），标题自动映射，切回经典商务复原不丢内容
- 锦囊提示词时间字段：createdAt / updatedAt 落盘与展示
- 报表技能对外表述去 git 化：多源数据口径改为一段文字 / 文件里的描述 / 图片 / 口头补充，适配各行业
- 锦囊默认落盘目录迁移至 MyWork/prompt-pouch（html/json/备份同目录归集）

## 0.3.0（2026-11-09）

- magic-deck 魔法幻灯入坊（16:9 舞台 + 播放引擎 + 模板主题 + 选页截图 + 全屏放映）
- meta-forge 元锻炉入坊（造 skill 的 skill，四大机制自指）
- 三件套机制回填：CONFIG_VERSION 钥匙、reference 双轨、自检纪律
- spec-doc2spec / spec-spec2doc 彻底脱离 Speccore，改为以 Pandoc 为核心依赖的独立技能（探测安装引导 + AI 校对闭环），配置抽离 user-config
- 三件套专业汇报规范（结论先行、风险四环、价值翻译）+ HTML 效果层升级

## 0.2.0（2026-11-08）

- 新增 annual-report 年度总结技能（五段式，行业无关骨架）
- 升级保护机制：user-config.md 配置抽离 + copyDir 保留名单 + .preserve 清单
- 日报周报整页内容区截图 + 流星进度条粒子流打磨
- spec-doc2spec / spec-spec2doc 高阶升级带 resources 分册

## 0.1.0（2026-11-06）

- 首个 npm 版本：`skill-forge-hub`（命令名 `skill-forge`），零依赖 Node>=14
- CLI：ls 列表 / init 交互多选安装（自动探测常见 AI 助手技能目录，支持 --target/--skills）
- 收录技能：daily-report、weekly-report、article-to-html、spec-doc2spec、spec-spec2doc
