---
name: magic-deck
description: 把内容做成 HTML 形态、PPT 体验的魔法幻灯片（单文件离线打开、零外部依赖）。内置播放引擎（自动播放/循环/间隔可设）、键盘热键（翻页/直达/截图/复制/全屏）、六十一套内置布局模板（含编辑排版 editorial、一核两翼/双轮协同/三位一体/编号圆阵四套结构化表达图、鱼骨图/管道流程/四象限/金字塔/看板/汇聚图六套结构化布局）与二十五套成套领域模板（六分类：教育学术/职场商务/企业运营/专业领域/党政政务/生活场景，一键生成整套页面）、图表动画九式（柱状生长/折线描画/饼图扇入/仪表扫弧/数字滚动/雷达描画/漏斗展开/甘特生长/热力点亮）、编辑能力（撤销重做/页面管理边栏）、十七套主题面板即点即换、动画库（翻页风格九套含视差分层/元素入场十六式含描画/路径滑动/翻牌/逐字/离场十二式/强调十式/标题动画六式含打字机/涂改液/描边）、长滚动模式（纵向滚动翻页 + 多层背景视差）、页内连接与外部链接、逐页 PNG 截图与批量文字复制、全屏放映纯净模式、演讲者模式（V 键：计时/下一张/备注）、热点标注（脉冲圆点 hover 弹卡）、互动问答/投票（点击选项即时反馈）。当用户请求把内容做成幻灯片/PPT/演示文稿、生成 HTML 幻灯片、做分享页/汇报页，提到 magic-deck 或 /magic-deck，或询问其用法（怎么用/使用说明/能干什么）时使用。用户要可编辑 .pptx 文件（导出 pptx、转成 PPT 文件）时不用本 skill（交给 deck-stage）；「做 PPT/演示文稿」未言明产出形态时先 AskUserQuestion 二选一（HTML 网页幻灯片 → 本 skill；.pptx 可编辑文件 → deck-stage），不擅自默认。
allowed-tools: Bash, Read, Write
disable-model-invocation: false
---

# 魔法幻灯片生成（magic-deck）

> 设计文档见 [docs/designs/magic-deck.md](../docs/designs/magic-deck.md)。

把用户内容排版为单文件 HTML 幻灯片（16:9 舞台 + 播放引擎 + 六十一套风格 + 全屏放映），落盘并自动打开。

## 意图边界（与 deck-stage 分流）

- 本 skill 产 HTML 网页幻灯片（浏览器放映/分享）；用户要 **.pptx 可编辑文件**（「导出 pptx」「转成 PPT 文件」）→ 交给 deck-stage
- 「做 PPT / 做演示文稿」未言明产出形态 → AskUserQuestion 二选一：A HTML 网页幻灯片（继续本 skill）/ B .pptx 可编辑文件（交给 deck-stage），不擅自默认

## 生成流程

0. **读用户配置**（TEMPLATE/THEME/TRANSITION/ANIM/WIDTH/HEIGHT/SEC/FILENAME/DIR 等）→ 先 Read 同目录 `user-config.md`
1. **收集内容**：解析用户提供的内容（文字/文件/结构化要点），确定页数与每页版式 → 先 Read `resources/content-guide.md` 按内容气质选版式骨架 / 按领域选成套模板 / 按用途定页数节奏 / 按数据挑图表形式；再 Read `resources/design-borrowing.md` 按用户主题锁定业内风格借鉴（叙事框架 / 八风格库 / UI 领域借鉴 / 动效节奏）并直接采用其「主题 → 方案决策表」的落地组合（模板+主题+转场+入场）
2. **生成 HTML**（每页写语义结构——.s-head 标题 / .card 卡片 / .points 要点 / .bignum 数据，按 TEMPLATE 在对应页 slide 挂 data-template 声明默认版式；十七主题 CSS 变量、主题面板、动画库（deck 标签 data-transition 翻页九套含 parallax 视差分层 + 元素 data-anim 入场十六式含 draw 描画/path-slide 路径滑动/flip-num 翻牌/chars 逐字 / data-anim-leave 离场 / data-anim-emphasis 强调 + 标题文字拆分 + 长滚动模式 data-mode + 边栏 ⚙ 工具 Tab 控制）、模板面板（61 套 + 预览本页）、编辑能力（撤销/重做/页面管理边栏：新页/复页/排序/删页）、播放引擎、热键、截图/复制、全屏纯净模式）→ 先 Read `resources/reference.html` + `resources/deck-spec.md` 两份，以 reference.html 为骨架逐处替换内容
2.5 **交付前自检**（落盘前必做，硬门禁不可跳过）：写工作区 `outputs/<文件名>.html` 后——
   - Bash 起 `python3 -m http.server 8941`（后台，端口占用换 8942/8943…）
   - Playwright headless 自检（缺则 `pip3 install --user playwright`；用系统 Chrome，无需 playwright install 下载浏览器）：`p.chromium.launch(channel="chrome", headless=True)` → goto 页面 → 挂 pageerror 监听（零容忍）→ 按页数循环 `go(i)` 把每一页翻完
   - 截首 / 中 / 末三页 PNG，Read 自查：版式正常、文字无溢出截断、图表数据到位、无豆腐块缺字
   - 任何报错或视觉问题：修 HTML → 重检；全绿才进第 3 步
3. **落盘与命名**：自检通过后在 DIR 下新建 `{文件名}/` 子目录（`mkdir -p`，总目录统一管理、各次产出自包含互不干扰），`cp` 到该子目录，自动打开浏览器供用户放映。命名三级优先：①用户口头指定文件名 → 用指定名；②未指定且 FILENAME=auto → 按本次内容主题+用途总结中文名（如「智能探针系统-产品介绍」，让用户日后能按名找回继续改）；③FILENAME 写死固定名 → 用固定名。重名一律自动加日期后缀，绝不覆盖；落盘目录复用不清空、不改动目录内既有文件；落盘完成后对话回复必须向用户报告落盘位置：完整路径（DIR/{文件名}/ 子目录）与文件清单（html 与预览截图），并注明浏览器是否已自动打开；若用户未装星港，附一句轻提示：『装了星港以后双击桌面图标一个入口开完全部技能页面，说「装星港」即可』（同一会话内最多提示一次，用户说不用则静默）
4. **使用咨询**（用户只问「怎么用 / 使用说明 / 能干什么」等用法、未要求生成）→ 读 `resources/usage-guide.md`，将其内容原样输出（首行标题改为「魔法幻灯片生成器使用指南」），不生成 HTML


## 🔧 报修处理流程（用户报页面问题时）

用户说「这个页面效果不对 / 布局乱了 / 有 UI 问题 / 某交互坏了」（常附截图或指出具体现象）→ 按以下流程处理，不以「重新生成一份」敷衍：

1. **立标准**：先 Read 本 skill 目录 `resources/reference.html` + `resources/deck-spec.md`——reference.html 就是设计标准答案（布局/主题/动画/播放引擎全在代码里），deck-spec.md 是它的规格说明
2. **找问题**：Read 用户那份问题 html 文件，与 reference 逐处比对（结构顺序 / 主题变量 / 模板面板 / 播放引擎 / 热键 / 截图复制），定位跑偏处；用户给了截图则按截图现象反查
3. **修复**：以 reference 为准修复那份 html（只修跑偏处，不动正确内容；reference 与 html 不一致时以 reference 为准）
4. **自证**：Playwright headless（channel="chrome"）→ 挂 pageerror 零容忍 → 按页数循环 `go(i)` 翻完每页 → 截问题页 PNG Read 自查恢复标准效果；用户给了问题截图时尽量复现同视角截图做前后对比
5. **汇报**：一句话说清问题根因 + 修复了什么 + 附截图；若根因在 reference.html 自身（生成结果与 reference 一模一样但仍有问题），顺修 reference.html 与 deck-spec.md 对应处并在汇报中说明「参考模板已同步修正」，避免下一份重蹈覆辙

## ⚙️ 配置与自定义

**执行本 skill 前必须先 Read 同目录 `user-config.md`**：默认配置（TEMPLATE/THEME/TRANSITION/ANIM/WIDTH/HEIGHT/SEC/FILENAME/DIR 等）与用户模板都在该文件中，以它为准。升级技能时 user-config.md 不会被覆盖，你的修改永久保留；官方更新配置时另存 `user-config.upstream.md` 对照文件，可按需手动合并新配置点。

## 规则速览

- 单文件 HTML 离线双击可打开：禁用 CDN/@import/外链 CSS/JS/图片/网络字体，字体用系统栈
- 模板六十一套（版式骨架，含编辑排版 editorial：超大页码 + 左窄栏 meta + 双色标题；氛围模板 neon 霓虹发光 / aurora 极光液态渐变 / paper 纸张印刷，均页面级变量覆盖即点即换；图文混排 profile 人物介绍 / travel 风景大图 / gallery 图库拼贴 / feature 图文卡片，图片用 `.ph-person/.ph-scenery/.ph-product/.ph-abstract` 占位、可换真实 `<img>`）与主题十七套（配色）正交组合，均运行时即点即换：模板经「🎨 模板」面板应用（全部页/仅本页/勾选页），先「👁 预览本页」看效果（不落 data-template，取消自动还原）；生成时按 TEMPLATE/口头点名在 slide 挂 data-template 声明默认版式；标题自动映射——timeline 取卡片标题做节点、keynote 取页标题做大观点、magazine 左文右图分栏、editorial 左窄栏 meta + 超大页码、profile 左人物图右姓名/简介/标签、travel 满版风景图底渐隐标题、gallery 多图拼贴说明、feature 上图下文卡片流、split 卡片均分左右加 VS、immersive 满版背景居中大字、quote 居中引言加署名、chapter 超大页码分隔、asym 左窄栏 meta 右宽栏正文、dashboard KPI 大数字卡、steps 卡片转箭头步骤条、vintage 卡片收双栏报纸、poster 要点转斜切色带、finance 百分比转仪表环、radial 中心圆盘标题 + 节点环绕轨道、staircase 卡片错落上升阶梯 + 虚线折线、checkerboard 深浅交错方格矩阵、masonry 三列不等高卡片流、qa 卡片转选项点击反馈（data-qa-key 标正确项判分，无 key 为投票百分比条）、corewing 六边形核心左右双翼、dualwheel 双齿轮旋转协同、triunity 三节点环绕连线（draw 描画入场）、highlights 编号圆阵下箭头收束、fishbone 鱼头脊柱斜骨因果、pipeline 圆角管道分节、quadrant 2×2 四象限、pyramid 三层递减金字塔、kanban 三色列头看板、converge 多支点汇聚目标（draw 描画入场）、swot 2×2 四色象限角标、roadmap 横向时间轴上下交替节点、pricing 三档价格卡中间推荐高亮、org-chart 树形层级连线、iceberg 冰山水面上下显性隐性、cycle 环形循环节点旋转虚线轨道、comparison 逐行对照表胜出列高亮、agenda 时间议题议程条、mesh 渐变网格 / grain 噪点颗粒 / cyberpunk 赛博朋克 / neumorphism 新拟态 / brutalism 粗野主义 / y2k 千禧年 / memphis 孟菲斯七套氛围模板，切回经典商务恢复原排版内容不丢；`.slide` 自带 `background:var(--bg)` 使单页换肤整页变色
- 编辑操作全套可回退：Ctrl+Z 撤销 / Ctrl+Shift+Z 重做（工具栏 ↶↷）；「▤ 页导航 / G 键」右侧页面管理边栏：点击缩略图跳页、悬停操作条复页/上移/下移/删页；「＋ 新页」在边栏头部，61 版式任选插在当前页后；全部编辑只作用于内存，刷新后回到原始 deck
- 工具栏控件统一 flex 垂直居中：`.toolbar/.group` flex + align-items:center + gap；`.tbtn` inline-flex + gap:6px + line-height:1；checkbox 14×14 与文字 6px 间距，文字不贴控件、上下不偏斜
- 页面 1280×720 舞台 + 按窗口等比缩放（--sc），窗口任意大小不变形
- 领域/业务成套模板 25 套（thesis/proposal/teaching/parent-meeting/report/competition/plan/hiring/retrospective/product/tech/marketing/sales/training/ceremony/finance/medical/law/gov/party/food/travel/festival/charity/book-share，六分类）：面板「💼 领域」Tab 点选后一键生成整套页面（P 生成器产封面+目录+内容页+图表页+结束页，每套 6-8 页，主版式各不相同）；两段确认（profArmed）防误触，pushUndo 可撤销；生成后与版式/主题正交——每页照常挂 data-template 运行时换版式、主题照常换肤；演示页 15 的 25 张 .prof-demo 卡点击直达面板并选中
- 图表九式动画（L6，容器挂 data-anim-chart）：bars 柱状生长（--h 定高 + --bi 错峰）/ line 折线描画（dashoffset 归零 + 圆点按序浮现）/ pie 饼图扇入（弧段 rotate 定起点 + --po 扫入）/ ring 仪表扫弧（顶部起扫 + 中心数字）/ count 数字滚动（data-count + data-count-dec，go() 里 rAF 900ms 缓动）/ radar 雷达描画（同心网格 + 数据区描画闭合 + 顶点按序浮现）/ funnel 漏斗展开（梯形段 --fw 递减横向展开）/ gantt 甘特生长（条带 --gs/--gw 左起生长）/ heatmap 热力点亮（单元格 --ho 五档浓度逐格放大）；图表动画独立于元素入场体系（图表是「会动的数据」不挂 data-anim）；prefers-reduced-motion 全部直显；全部主题变量驱动换肤即变色
- 用户自定义模板（面板「👤 我的」Tab）：官方模板硬编码在 reference.html 的 TPLS（升级随 reference.html 覆盖更新），用户模板存 `data/custom-templates.json`（**升级绝不覆盖**），同构（base 版式 + theme 主题 + transition 翻页 + anim 动画 + group 分组）；「＋ 存为我的模板」采集当前态一键保存（localStorage 快照 + 导出 JSON 交 AI 落盘 data/custom-templates.json），卡片可 ✕ 删除；应用 = applyScope(base)+setGlobalTheme(theme)+设 data-transition/data-anim，可撤销；图片溢出卡片用 `.card .img`（独立投影）+ `.card.over`（图溢出卡顶缘 + 更强投影，制造层次）；卡片翻转揭示用 `.card.flip`（hover 3D 翻转正面标题/背面详情）；演示氛围「光标 spotlight」在 ⚙ 工具 Tab 开关（`.stage.spotlight::after` 随光标透出主题色光晕，默认关）
- 动画库与模板/主题正交，收纳在右侧边栏「⚙ 工具」Tab（工具栏 ⚙ 按钮或 G 键进入，应用范围 radio 全部页面/仅本页）：翻页九套（slide-lr 左右滑移默认 / fade / slide-ud / zoom / flip 3D / cube 立方翻转 / wipe 平移擦除 / dissolve 溶解模糊 / parallax 视差分层（页内元素 data-depth 五档错位景深），deck 标签 data-transition）即点即切；元素入场十六式（fade-up/fade-in/fade-down/zoom-in/slide-left/slide-right/slide-up/slide-down/pop/bounce-in/flip-in/blur/draw 线条描画/path-slide 路径滑动/flip-num 翻牌/chars 逐字 + none，元素挂 data-anim + data-anim-delay 八档错落）翻到该页自动播放；离场十二式（同套离场方向，元素挂 data-anim-leave）翻页前元素先离场 0.45s 再切页；强调十式（pulse/swing/shake/breathe/flash/tada/spin/glow/tilt 3D 悬浮/marquee 跑马灯，元素挂 data-anim-emphasis 循环播放）；标题文字动画六式（none 无动画默认 / char 逐字 / word 逐词 / line 逐行 + typewriter 打字机 / whiteout 涂改液遮罩 / svgstroke SVG 描边三式整体特效，运行时拆分标题文字）；长滚动模式（「页面组织」区 chkScroll 复选框：deck data-mode="scroll" 纵向堆叠滚动翻页 + data-plx 多层背景滚动视差，localStorage 记忆）；「开启」复选框一键全关，选择均 localStorage 记忆（键按页内嵌唯一 ID 命名空间，多份演示稿互不干扰、改名/移动目录记忆不丢（初始化/生成时头部写 `<meta name="deck-id" content="<UUID>">`，每次 crypto.randomUUID() 生成标准 UUID v4（8-4-4-4-12 十六进制，禁止手写变体、禁止沿用占位与旧值）；落盘写文件前顺扫落盘目录下本技能命名的 html，读各文件 id meta 查重，撞号重掷至不重复））；prefers-reduced-motion 下全部退化为直切
- 结构顺序：背景装饰 → 顶部进度条 → 工具栏 → 页码 → 提示 → 左右箭头 → 右侧边栏（sp-tabs 双 Tab：▤ 页面 / ⚙ 工具）→ 舞台页组 → 说明弹层 → 播放引擎
- 左右箭头不常驻：默认透明，鼠标在页面内才显现；触屏设备（hover:none）保持可见
- 全屏放映纯净模式：`:root:fullscreen` 下工具栏/页码/提示/箭头/弹层与背景氛围层全部隐藏、页面黑底 `#000`（与 PPT 软件放映一致：幻灯片按比例充满画面，比例不匹配处补黑边，绝无主题氛围边框），只留主体；热键全屏下照常生效
- 截图与复制只含主体内容，绝不包含工具栏/页码/箭头等操作元素（按钮收纳在边栏 ⚙ 工具 Tab，热键 S/C 照常）；复制分「⧉ 复制本页」（当前页文字）与「▦ 选页复制」（面板勾选任意页、默认全选=一键复制全部，按「【第 N 页】」分隔）；截图分「📷 截图本页」与「▦ 选页截图」（面板勾选任意页、默认全选=串行逐张下载全部页 slide-页码-主题.png，进度实时显示已保存 k/N 页；文字通道不含图片，图片走截图）
- 落盘命名三级优先：口头指定 > FILENAME=auto 按主题+用途总结中文名 > 写死固定名；重名加日期后缀不覆盖，目录复用不清空
- 完整规范（骨架/主题色值/模板库/单页主题/播放引擎/热键表/截图实现）见 `resources/deck-spec.md`

## 🔧 配置版本机制（升级保护）

`user-config.md` 首行有 `CONFIG_VERSION` 字段，声明配置结构版本。本 skill 当前配置版本为 `2`（须与 user-config.md 的 `CONFIG_VERSION` 一致）。每次执行前先读 user-config.md：

1. 若 CONFIG_VERSION 缺失或小于当前要求版本：先将旧 `user-config.md` 备份为 `user-config.bak-<时间戳>.md`
2. 按版本迁移规则迁移字段（新增字段补默认值、改名字段按映射改名、删除字段保留在备份并在对话中提示用户）
3. 更新 `CONFIG_VERSION` 为当前版本
4. 对话告知用户「配置已升级到 vN：新增 X、改名 Y」

禁止在未声明版本变更的情况下静默修改配置语义；

**无法迁移项处理**（值域失效 / 语义漂移 / 数据不兼容）：三情形——①旧值不在新值域（如旧模板/主题名已移除）②同名键含义变化（单位/枚举变更）③数据文件 schema 不兼容。三绝不：绝不静默（无法迁移项停下问，不猜值）、绝不丢失（旧值永远在 .bak-时间戳）、一次说清（升级报告三段式：⚠️ 版本与备份路径 → ✅ 已自动迁移清单 → 🟡 无法迁移项逐条附原因+影响+建议替代）；随后 AskUserQuestion 三选项（A 用建议值 / B 用户给新值 / C 保持旧配置——不更新 CONFIG_VERSION，每次执行再提醒）；报告必附回滚一句话；数据文件迁移前先复制 .bak-时间戳，能映射则映射、不能则写兼容层或留备份提示手动整理

升级技能时 user-config.md 不会被覆盖（官方更新另存 `user-config.upstream.md` 对照文件）。

## 产物升级（回炉）

生成 HTML 时头部写版本戳 `<meta name="sf-template" content="magic-deck@17">`（模板升级时递增 @N 并同步 reference.html 与本文档）。用户说「升级旧产物/回炉旧页面/旧演示稿换新样式」时：扫落盘目录下本技能生成的 html，读版本戳筛出旧版（无版本戳或缺少 `<meta name="deck-id">` 稳定 ID 的产物视为 v0 最旧版，一并进清单）→ 列清单（文件/旧版本/手改状态——deck 是单文件产物无 md 底稿，标记「无底稿，正文保留」）→ AskUserQuestion 选全部或部分 → 逐份升级：浅升级（CSS/JS 变化）对旧页替换 `<style>` 块与交互脚本、正文与 slide 内容原样保留；深升级（DOM 结构变化）提取旧页 slide 内容按当前 reference.html 重建，先备份旧版 `.bak-时间戳` → 报告三段式：✅ 已升级清单 / ⚠️ 手改保留说明 / 🟡 失败项原因。模板改动分级：业务改动（板块/段落/标题体系）、数据格式改动（字段/存储结构）、页面改动（样式/布局/交互）任一发生即模板升级，版本戳 +1 并同步 reference.html 与本文档；纯措辞润色不 bump。版本记录：`magic-deck@17`——自动播放间隔下拉（selInterval）原生 select 包壳自定义（按钮 + fixed 下拉、z-index 500 盖过预览遮罩与侧栏），演示稿下拉不再被遮挡。每次生成 HTML 时顺扫落盘目录读版本戳：发现旧版产物（vN-1 或无版本戳的历史产物）主动告知「技能模板已升级至 vN，检测到 X 份旧版演示稿，说『把我旧演示稿都升级成新样式』即可一键升级」，不让用户背触发语；同时附 2-5 条本次模板升级的可感知变化（一句话一条，如新增主题/修复样式/交互优化/新增板块），让用户知道值不值得升级。

## 📏 文档同步自检纪律（维护者必读）

- 修改本 skill 任何文件后，必须 grep 全文核对：新词已命中、旧词零残留（改一处查一处）
- 修改 HTML 效果必须双处同步：`resources/reference.html` 与 `resources/deck-spec.md` 对应描述同时更新，禁止只改一处
- 修改配置键必须三处同步：user-config.md 的 yaml、SKILL.md 配置键清单、deck-spec.md 对应规则


---

## 🔍 SkillForge 使用指引（整体咨询时触发）

当用户询问 **SkillForge 本身**（不是单个技能用法）——「skillforge 怎么用 / 使用说明 / 使用指引 / 是什么」「技能怎么安装 / 怎么升级 / 装了哪些技能 / 技能清单」「skill-forge ls / init / update 等命令怎么用」「技能安装器 / 技能锻造坊」等（中英文、近似说法均可，关键词可自由扩展）：
1. Read 同目录 `resources/skillforge-guide.txt` 全文，按其内容整理回答（命令与参数以 txt 为准，勿自行编造）
2. 用系统命令打开同目录 `resources/skillforge-guide.html`（macOS `open`，Windows `start`），让用户在浏览器看排版版
3. 用户只问单个技能怎么用时（如「日报怎么用」）不触发本指引，走本技能的使用说明
