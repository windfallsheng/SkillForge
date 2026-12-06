# magic-deck（魔法幻灯）· 设计文档

> 本文件是 `magic-deck` skill 的独立设计文档，记录它的定位、理念、架构与升级方案，供人阅读与维护。
> 实现入口见 `../magic-deck/SKILL.md`。

## 1. 定位（一句话）

把内容做成 **HTML 形态、PPT 体验**的魔法幻灯：单文件离线双击打开、零外部依赖，内置播放引擎、模板/主题/动画/图表/编辑/截图全套放映能力。

## 2. 设计理念

1. **单文件零依赖**：所有 CSS/JS/字体内联在 HTML，禁 CDN/@import/外链，双击 `file://` 即可放映。
2. **模板（版式）与主题（配色）正交**：版式骨架 × 配色换肤，两轴独立即点即换，运行时组合不固化。
3. **数据驱动、运行时可换**：模板经 `data-template` 声明，主题经 `data-theme`，动画经 `data-anim*`——全部运行时即点即切，非生成时写死。
4. **编辑可回退**：所有编辑操作（换模板/换主题/增删页/成套生成）走 undo/redo 快照栈。
5. **产物自包含**：每次生成落盘到 `{DIR}/{文件名}/` 子目录，各次互不干扰；重名加日期后缀不覆盖。
6. **单文件产物可升级（回炉）**：HTML 头部写版本戳 `<meta name="sf-template">`，模板升级后可对旧产物做浅/深升级。

## 3. 现有架构（已很丰富）

- **21 套内置版式模板**（TPLS：classic/minimal/magazine/keynote/timeline/steps/poster/vintage/finance/blueprint/education/executive/metro/bento/dark/nature/stats/editorial/neon/aurora/paper/profile/travel/gallery/feature）。
- **17 套内置主题**（tech/biz/mono/light/warm/aurora/dracula/nord/midnight/matrix/cyber/apple/stripe/notion/gruvbox/gold/ocean）。
- **22 套领域成套模板**（六分类，一键生成整套页面）。
- **图表动画五式**（柱状/折线/饼图/仪表/数字滚动）。
- **动画库**（翻页 8 + 入场 12 + 离场 12 + 强调 8 + 标题 4）。
- **编辑能力**（撤销重做 / 页面管理边栏）、**播放引擎**、**热键**、**截图/复制**、玻璃拟态、3D 翻页。
- **演示氛围交互**：光标 spotlight（主题色光标光晕）、卡片翻转揭示 `.card.flip`、图片溢出卡片 `.card.over`。

## 4. 升级目标（本次）

### 4.1 用户自定义模板机制（最高优先）

**问题**：内置模板是官方写死的（在 `reference.html` 的 `TPLS` 数组），用户想保留自己调好的「布局 + 主题 + 动画 + 配色」组合时，升级 skill 会被覆盖。

**方案：双轨分离（复用 prompt-pouch 已验证模式）**

```
官方模板（真相源）          用户模板（数据，升级不覆盖）
reference.html 内 TPLS  ←→  data/custom-templates.json
   ↑ skill 升级时覆盖           ↑ skill 升级时绝不覆盖
```

- **官方模板**：`TPLS` 数组，硬编码在 `reference.html`，skill 升级时随 reference.html 更新（被覆盖，正是预期——官方要能持续上新模板）。
- **用户模板**：`data/custom-templates.json`（用户数据文件），与官方模板**同构**（数据驱动，同样含 id/name/ds/迷你预览/base/theme/transition/anim），skill 升级**绝不覆盖**。
- **模板面板加 Tab「我的模板」**：与「版式 / 领域」并列，渲染用户模板，可应用/删除/改名/分组。
- **「存为我的模板」按钮**：用户把当前 deck 调好（布局/主题/动画/配色）后一键保存为我的模板。
- **应用用户模板** = 应用其 base 版式 + theme 主题 + transition 翻页 + anim 动画设置（同构，走同一套 apply 逻辑）。

**落盘与浏览器读写**（对齐 prompt-pouch 的「页面与数据分离」）：

- 用户模板存 `data/custom-templates.json`，页面经 HTTP 服务读取；`file://` 直开时回退 `localStorage` 快照。
- 页面「存为我的模板」写 `localStorage` 立即生效，同时产出 JSON 交回 AI 落盘到 `data/custom-templates.json`（或目录授权时经 File System Access API 直写）。
- AI 落盘前重读最新文件合并写回，避免覆盖页面刚写入的改动。

### 4.2 editorial 编辑式模板

杂志「编辑感」版式：超大数字 section marker（作图形元素）+ 非对称左窄栏（metadata）+ letter-spaced 大写小标 + 竖线分隔 + 双色标题（黑 + 强调色）。magazine 已有左文右图雏形，但缺「杂志编辑感」的排版语言，editorial 补上。

### 4.3 图片溢出卡片 + 独立投影（layered depth）

图超出卡片边缘制造层次，卡片与图片各自独立阴影，形成「叠层深度」。

### 4.4 氛围模板（第二批）

三套「氛围」模板，走页面级变量覆盖（同 dark 模式，纯 CSS 无包装器），即点即换、切回经典恢复：

- **neon 霓虹光效**：暗紫黑底 + 霓虹描边发光（卡片 1px accent 边 + 外发光，hover 换 accent2 色，标题/标签加光晕）。
- **aurora 极光液态**：135deg 四色液态渐变背景 + 16s 流动动画，卡片半透明 backdrop-blur。
- **paper 纸张印刷**：暖白纸底 + 点阵纹理 + 衬线印刷字 + 浅投影卡片。

### 4.5 演示氛围交互（第二批）

- **卡片翻转揭示 `.card.flip`**：hover 3D 翻转，正面标题 + 背面详情（accent 渐变 + 白字）。
- **光标 spotlight**：舞台随鼠标位置透出主题色光晕，⚙ 工具面板开关、localStorage 记忆、默认关，适合投影/录屏。

### 4.6 图文混排版式（第三批）

图片 + 文字交叉排版的成套版式，覆盖人物/风景/产品/抽象四类题材。图片用纯 CSS 占位类（`.ph-person/.ph-scenery/.ph-product/.ph-abstract`），单文件离线零依赖，真实使用时换成 `<img src>` 即可：

- **profile 人物介绍**：左人物大图 + 右姓名/职位/简介/标签。
- **travel 风景大图**：满版风景图 + 底部渐隐标题。
- **gallery 图库拼贴**：多图不规则拼贴 + 图片说明。
- **feature 图文卡片**：上图下文一图一卡。

### 4.7 布局扩展（第四批）

- **split 分屏对比**：左右对半 + 中间 VS 徽章，AB 对比。
- **immersive 全屏沉浸**：满版背景 + 居中大字标题。
- **quote 金句引用**：超大引号 + 居中引言 + 署名。
- **chapter 章节分隔**：超大页码 + 章节标题 + 一句话。
- **asym 不对称双栏**：左窄栏竖排 meta + 右宽栏正文。
- **dashboard 仪表盘**：KPI 大数字卡片拼装。

### 4.8 后续分批（暂缓，记录在案）

热点标注、演讲者模式、互动问答/投票、雷达/桑基图/漏斗图/热力图/地图/甘特图、磁吸按钮、视差、打字机/涂改液标题、渐变网格、噪点颗粒、赛博朋克、新拟态、粗野主义、Y2K、孟菲斯、粒子背景、SVG 描边动画、页面 morph 过渡。

## 5. 关键文件与真相源

| 文件 | 角色 |
|:---|:---|
| `resources/reference.html` | **样式真相源**（巨大 HTML，布局/主题/动画/播放引擎/模板面板全在代码里），升级时更新 |
| `resources/deck-spec.md` | reference.html 的规格说明（双处同步纪律） |
| `resources/content-guide.md` | 按内容气质选版式的指导 |
| `data/custom-templates.json` | 用户自定义模板（用户数据，升级不覆盖） |
| `user-config.md` | 默认配置（DIR/TEMPLATE/THEME/...），升级不覆盖 |

## 6. 双处同步纪律（维护必读）

- 改 HTML 效果必须双处同步：`reference.html` 与 `deck-spec.md`。
- 改配置键必须三处同步：`user-config.md` yaml、`SKILL.md` 配置键清单、`deck-spec.md` 规则。
- 改版式/主题/动画后 grep 全仓核对新词命中、旧词零残留。
- 模板改动分级（业务/数据格式/页面改动任一 → 版本戳 +1 并同步 reference.html 与 deck-spec.md）。

## 7. 升级保护（核心原则）

**官方模板能升级（覆盖 reference.html），用户模板永不覆盖（留在 data/custom-templates.json）**——两轨分离，互不干扰。这是本次升级的第一优先目标。
