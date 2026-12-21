# magic-deck（魔法幻灯片）· 设计文档

> 本文件是 `magic-deck` skill 的独立设计文档，记录它的定位、理念、架构与升级路线，供人阅读与维护。
> 实现入口见 [SKILL.md](../magic-deck/SKILL.md)，样式真相源为 [resources/reference.html](../magic-deck/resources/reference.html)。

## 1. 定位（一句话）

把内容做成 **HTML 形态、PPT 体验**的魔法幻灯片：单文件离线双击打开、零外部依赖，内置播放引擎、模板/主题/动画/图表/编辑/截图全套放映能力。与 deck-stage 分流：本 skill 产 HTML 网页幻灯片，deck-stage 产 .pptx 可编辑文件。

## 2. 设计理念

1. **单文件零依赖**：所有 CSS/JS/字体内联在 HTML（系统字体栈），禁 CDN/@import/外链，双击 `file://` 即可放映。
2. **模板（版式）与主题（配色）正交**：六十一套版式骨架 × 十七套配色换肤，两轴独立即点即换，运行时组合不固化。
3. **数据驱动、运行时可换**：模板经 `data-template` 声明，主题经 `data-theme`，动画经 `data-anim*`——全部运行时即点即切，非生成时写死。
4. **编辑可回退**：所有编辑操作（换模板/换主题/增删页/成套生成）走 undo/redo 快照栈；全部编辑只作用于内存，刷新后回到原始 deck。
5. **产物自包含**：每次生成落盘到 `{DIR}/{文件名}/` 子目录，各次互不干扰；重名加日期后缀不覆盖。
6. **单文件产物可升级（回炉）**：HTML 头部写版本戳 `<meta name="sf-template">`，模板升级后可对旧产物做浅/深升级。
7. **官方模板能升级、用户模板永不覆盖**：官方模板硬编码在 reference.html 的 TPLS（随升级覆盖更新），用户模板存 `data/custom-templates.json`（用户数据，升级绝不覆盖）——两轨分离。

## 3. 现有架构

- **六十一套内置版式模板**（TPLS：classic/minimal/magazine/keynote/timeline/steps/poster/vintage/finance/blueprint/education/executive/metro/bento/dark/nature/stats/editorial/neon/aurora/paper/profile/travel/gallery/feature/split/immersive/quote/chapter/asym/dashboard/radial/staircase/checkerboard/masonry/qa/corewing/dualwheel/triunity/highlights/fishbone/pipeline/quadrant/pyramid/kanban/converge/swot/roadmap/pricing/org-chart/iceberg/cycle/comparison/agenda/mesh/grain/cyberpunk/neumorphism/brutalism/y2k/memphis）。
- **十七套内置主题**（tech/biz/mono/light/warm/aurora/dracula/nord/midnight/matrix/cyber/apple/stripe/notion/gruvbox/gold/ocean）。
- **二十五套领域成套模板**（六分类：教育学术/职场商务/企业运营/专业领域/党政政务/生活场景，面板「💼 领域」Tab 一键生成整套 6-8 页）。
- **用户自定义模板**（面板「👤 我的」Tab）：官方模板与用户模板同构（base 版式 + theme 主题 + transition 翻页 + anim 动画 + group 分组），「＋ 存为我的模板」采集当前态一键保存（localStorage 快照 + 导出 JSON 交 AI 落盘 data/custom-templates.json）。
- **图表动画九式**（bars 柱状生长 / line 折线描画 / pie 饼图扇入 / ring 仪表扫弧 / count 数字滚动 / radar 雷达描画 / funnel 漏斗展开 / gantt 甘特铺排 / heatmap 热力渐显，容器挂 data-anim-chart，独立于元素入场体系）。
- **动画库**（翻页 9 套含视差 parallax + 入场 16 式含 draw 描画/path-slide 路径滑动 + 离场 12 式 + 强调 10 式 + 标题文字动画 6 式（char 逐字/word 逐词/line 逐行 + 打字机/涂改液/SVG 描边），收纳在右侧边栏「⚙ 工具」Tab）。
- **编辑能力**（撤销重做/页面管理边栏：新页/复页/排序/删页）、**播放引擎**、**热键**（翻页/直达/截图/复制/全屏）、**全屏放映纯净模式**、**演讲者模式**（V 键：计时/下一张/备注）、**热点标注**（脉冲圆点 hover 弹卡）、**互动问答/投票**（qa 模板：data-qa-key 标正确项判分，无 key 为投票百分比条）、**长滚动模式**（边栏页面组织区切换，纵向滚动翻页 + data-plx 多层背景滚动视差）、**页内 3D 视差翻页**（parallax 过渡 + data-depth 五档分层）、**生长动画**（data-anim 的 draw 线条描画 / path-slide 路径滑动）。
- **演示氛围交互**：光标 spotlight（⚙ 工具 Tab 开关，主题色光晕）、卡片翻转揭示 `.card.flip`、图片溢出卡片 `.card .img` + `.card.over`（独立投影叠层深度）。
- **布局扩展**：split 分屏对比/immersive 全屏沉浸/quote 金句引用/chapter 章节分隔/asym 不对称双栏/dashboard 仪表盘/radial 中心圆盘/staircase 错落阶梯/checkerboard 交错方格/masonry 三列瀑布流/corewing 一核两翼/dualwheel 双轮协同/triunity 三位一体/highlights 编号圆阵/fishbone 鱼骨图/pipeline 管道流程/quadrant 四象限/pyramid 金字塔/kanban 看板三列/converge 汇聚目标。

## 4. 后续路线（暂缓项，记录在案）

- **图表扩展**：桑基图、地图
- **氛围扩展**：页面 morph 过渡

> 说明：本清单随实现滚动更新——雷达/漏斗/热力/甘特已并入图表九式，打字机/涂改液/SVG 描边已并入标题文字动画（L5b），磁吸按钮与粒子背景已并入「演示氛围」开关（⚙ 工具 Tab）。

## 5. 关键文件与真相源

| 文件 | 角色 |
|:---|:---|
| `resources/reference.html` | **样式真相源**（巨大 HTML：61 版式/17 主题/动画库/播放引擎/模板面板全在代码里），升级时更新 |
| `resources/deck-spec.md` | reference.html 的规格说明（双处同步纪律） |
| `resources/content-guide.md` | 按内容气质选版式的指导 |
| `data/custom-templates.json` | 用户自定义模板（用户数据，升级不覆盖） |
| `user-config.md` | 默认配置（TEMPLATE/THEME/TRANSITION/ANIM/WIDTH/HEIGHT/SEC/FILENAME/DIR），CONFIG_VERSION: 2，升级不覆盖 |

## 6. 双处同步纪律（维护必读）

- 改 HTML 效果必须双处同步：`reference.html` 与 `deck-spec.md`。
- 改配置键必须三处同步：`user-config.md` yaml、`SKILL.md` 配置键清单、`deck-spec.md` 规则。
- 改版式/主题/动画后 grep 全仓核对新词命中、旧词零残留。
- 模板改动分级（业务/数据格式/页面改动任一 → 版本戳 +1 并同步 reference.html 与 deck-spec.md）。

## 7. 升级保护（核心原则）

- **官方模板能升级（覆盖 reference.html），用户模板永不覆盖（留在 data/custom-templates.json）**——两轨分离，互不干扰。
- **CONFIG_VERSION=2**：发现版本不一致 → 备份 `.bak-时间戳` → 迁移 → 告知；无法迁移项三绝不 + AskUserQuestion 三选项。
- **产物回炉**：浅升级（替换 style+脚本）/深升级（reference.html 重建），重建沿用原页 deck-id（换 ID = localStorage 记忆失联）；顺扫旧版主动提示一键升级。
- **报修流程**：reference.html + deck-spec.md 立标准 → 逐处比对定位 → 修复 → Playwright 自证 → 汇报。
