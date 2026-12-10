# 设计借鉴指南（生成前必读：从主题出发借行业优秀方案 · .pptx 版）

> 生成 pptx 前必读：先按用户主题锁定可借鉴的业内风格（第二节风格库），再按借鉴要点落地为「theme + 节色 + 页类型 + 封面气质 + 演讲话术」的具体组合（第五节决策表）。与 data-schema.md 分工：data-schema 管「内容怎么映射成页」，本指南管「整份 deck 该是什么气质、向谁借灵感」。与 magic-deck 版同源，但落地目标不同：deck-stage 产出**静态可编辑 .pptx**——无动画、原生形状、16:9 固定，因此借鉴重心放在**结构叙事 / 信息设计 / 版面节奏 / 封面气质 / 演讲话术**，动效借鉴一律转译为版面节奏。拿不准风格归属时用 AskUserQuestion 让用户在 2-4 款候选里挑，不替用户做有风格争议的决定。

## 一、内容叙事框架借鉴（先于视觉：好 PPT 的结构都是借来的）

| 框架 | 核心结构 | 适用场景 | 落地到 deck-stage 页型 |
|:---|:---|:---|:---|
| 金字塔原理（麦肯锡） | 结论先行 → 分组论据 → 逐层展开 | 工作汇报 / 述职 / 高管简报 | overview 页 tlDr 即结论句；bullets 页每条 t=行动句（结论），d=论据；chart 页标题=数据结论 |
| SCQA（麦肯锡情景法） | 情境 → 冲突 → 问题 → 答案 | 方案提案 / 销售方案 / 咨询报告 | 前置 bullets 页（rose 节色）做现状与冲突，之后才进方案 bullets（green） |
| STAR 法则 | 情境 → 任务 → 行动 → 结果 | 求职简历 / 竞聘述职 / 项目复盘 | timeline 页 q=项目名、desc=任务与行动、metric=量化结果 |
| 黄金圈（Why-How-What） | 为什么 → 怎么做 → 是什么 | 品牌发布 / 创业路演 / 公益宣讲 | cover 封面放 Why 金句（title ≤ 12 字）；bullets（purple）讲 How；bullets（blue）讲 What |
| 英雄之旅（TED 式） | 平凡 → 挑战 → 低谷 → 转折 → 归来 | 个人故事 / 年会盛典 / 读书分享 | timeline 页叙事 + 情绪节色：低谷段 rose、转折段 green、归来段 orange |
| 时间线叙事 | 过去 → 现在 → 未来 | 年终汇报 / 里程碑复盘 / 企业历程 | timeline 页三段式：回顾（green 成果）→ 现状（rose 差距）→ 规划（orange 可验证目标） |

页内纪律（所有框架通用）：一页一观点；bullets 每页 ≤ 6 条、timeline 每页 ≤ 8 条（builder 自动续页）；stats 数据卡 3-6 张；数字必带对比基准（同比/环比）。

## 二、业内优秀 PPT 风格库（八风格 × 借鉴要点 × 落地组合）

> 每种风格给出：风格基因（它为什么好）、分项借鉴要点（内容/版面/配色/封面/话术五维）、适用主题、deck-stage 落地组合（theme / 节色与页型 / 封面要点）。

### S1 麦肯锡咨询风（顾问式汇报的行业基准）

- **风格基因**：行动标题（每页标题就是结论句）、蓝灰配色、图表克制（数据墨水比高）、信息密度高但层级清晰。
- **借鉴要点**：
  - 内容：bullets 的 t 写行动句（「华南区驱动营收增长 12%」而非「营收分析」）；每个 chart 页标题配一句 takeaway；数字必带基准
  - 版面：overview 数据卡 3-4 张横排 + 左缘节色竖线；页脚来源统一
  - 配色：theme biz（白底蓝）或 tech（深蓝底）；节色仅用于左缘竖线与图表系列
  - 封面：cover-template 的 stats 满 4 张数据卡、title 即结论；badge 写单位名
  - 话术：notes 用「结论 + 一个数据 + 一句解读」三段式
- **适用**：工作汇报、述职、财报、商业计划书
- **落地组合**：theme biz/tech + blue overview → green timeline → purple bullets → rose bullets → orange chart → closing-image

### S2 苹果发布会风（Keynote 极简美学的顶点）

- **风格基因**：单页单焦点、超大字号、巨幅留白、深底渐变、数据只用大数字。
- **借鉴要点**：
  - 内容：每页只讲一件事；bullets 每条 ≤ 12 字短句；stats 只留 1-2 张关键数字
  - 版面：大留白——bullets 条目数主动压到 3-4 条（不用满 6 条上限）；标题字距放开
  - 配色：theme tech/mono 深底；对比全靠深浅，几乎不用节色（或仅 1 处）
  - 封面：cover-template 的 stats 压到 1-2 张甚至清空，title 超大字；closing-image 纯色底 + 一句致谢
  - 话术：notes 每页只写一句话钩子，节奏慢
- **适用**：产品发布、品牌发布、活动开场、个人主页
- **落地组合**：theme tech/mono + 封面大字 → bullets 特点 3-4 页 → chart 数据 1 页 → closing-image

### S3 华为/科技发布会风（参数化硬核发布）

- **风格基因**：深色太空感底、高对比参数卡片、数据规格表、信息密度高、科技光效。
- **借鉴要点**：
  - 内容：stats 数据卡 4-6 张满排；chart 柱状对比做参数碾压；每页一指标群
  - 版面：overview 数据卡横排到底；chart 柱顶数值 + 基线
  - 配色：theme tech（深蓝科技）或 mono（深灰蓝）；accent 高亮描边感靠数据卡色条
  - 封面：cover-template stats 满 4 张 + badge 写「参数/规格」标签
  - 话术：notes 数据解读用「指标 → 规格 → 领先幅度」递进
- **适用**：科技发布会、技术分享、产品参数讲解、架构汇报
- **落地组合**：theme tech/mono + overview 参数卡 → bullets 特性 → chart 对比 → chart-line 趋势 → closing-image

### S4 TED 演讲风（故事驱动的传播设计）

- **风格基因**：一页一观点、金句大字、故事先行、图表极简（甚至无图表）、演讲者靠嘴讲。
- **借鉴要点**：
  - 内容：bullets 条目写金句短句（t ≤ 14 字）；数据只留 1 个惊人数字在 overview；timeline 讲故事弧线
  - 版面：条目 3-4 条大字号；配图用 bullets 的 image 字段（右侧大图）
  - 配色：theme warm（暖棕）或 light（纸感白）；深色仅用于情绪低谷段
  - 封面：cover-template 只放 title 一句金句，stats 清空
  - 话术：notes 写完整故事脚本（开场钩子 15 秒 + 情绪转折 + 行动号召），页面本身只留关键词——这正是 TED 式「幻灯片是配角，演讲者是主角」
- **适用**：读书分享、公益宣讲、个人演讲、年会
- **落地组合**：theme warm/light + cover 金句 → timeline 故事 → bullets 洞察 → closing-image 号召

### S5 学术答辩风（严谨规范的专业范式）

- **风格基因**：结构完全可预期（背景→问题→方法→实验→结论→致谢）、图表带完整标注、低装饰、学术蓝。
- **借鉴要点**：
  - 内容：目录页用 bullets（t=章节名，d=页数）；每页标题=章节名；chart 页标题写数据结论
  - 版面：三段式（标题行 → 主体 → 底部标注）；图表标签完整
  - 配色：theme light（白底）或 biz（浅蓝）；节色 blue 主导，其余节色仅点缀
  - 封面：cover-template badge 写学校/院系，subtitle 写导师与答辩人
  - 话术：notes 用「背景一句话 → 方法一句话 → 结果数字」规范句式
- **适用**：毕业答辩、开题报告、课题申报、教学课件
- **落地组合**：theme light/biz + cover → bullets 目录 → overview 背景 → timeline 方法 → chart 实验 → bullets 结论 → closing-image 致谢

### S6 投资路演/BP 风（说服逻辑的完整闭环）

- **风格基因**：痛点→方案→市场→团队→财务的固定叙事链、数据可信度优先、增长曲线是灵魂。
- **借鉴要点**：
  - 内容：痛点 bullets（rose）、方案 bullets（green）、市场数据 chart-pie（构成）、财务 chart-line 增长曲线（多 series 带对比）
  - 版面：overview 数据卡给核心指标（用户数/收入/增速）；timeline 做里程碑路线
  - 配色：theme tech 深蓝 + 数据严肃；节色 green 用于增长、rose 用于风险
  - 封面：cover-template stats 放 3 张关键融资数据（融资额/用户/增速）
  - 话术：notes 每页写一个「投资人问题」并自答
- **适用**：融资 BP、商业计划书、创业路演
- **落地组合**：theme tech + cover → bullets 痛点 → bullets 方案 → chart-pie 市场 → chart-line 财务 → timeline 里程碑 → closing-image

### S7 政务党建汇报风（稳重庄重的规范美学）

- **风格基因**：对称构图、红金/蓝金色系、三级标题体系、数据面板化、样式统一。
- **借鉴要点**：
  - 内容：标题体系规范（一、（一）1. 三级）；每页结构「标题 + 数据面板 + 要点」；用语规范
  - 版面：overview 数据卡面板化；对称双栏布局；装饰零花哨
  - 配色：theme warm（暖棕红金感）或 tech（政务蓝）；节色只用 blue/green 两档
  - 封面：cover-template badge 写单位全称，subtitle 写汇报人
  - 话术：notes 庄重句式，开头「各位领导、同志们」式称谓按 AUDIENCE 画像
- **适用**：政务汇报、党建汇报、述职述廉
- **落地组合**：theme warm/tech + cover → overview 数据面板 → bullets 分项 → chart 数据 → bullets 展望 → closing-image

### S8 杂志品牌画册风（编辑设计的印刷质感）

- **风格基因**：网格系统、超大标题、大图出血、字体层级分明、图文比 60/40。
- **借鉴要点**：
  - 内容：bullets 配图页用 image 字段（右侧大图）；标题短而有力；条目像杂志导语
  - 版面：图文页第一页带图；timeline 做品牌历程；留白大方
  - 配色：theme light（纸感白）或 mono（印刷黑白）；节色仅做小面积点缀
  - 封面：cover-template 用 title 大字 + subtitle 导语，stats 清空
  - 话术：notes 用「画面引导 + 品牌故事」叙事语气
- **适用**：品牌介绍、画册、作品集、探店、旅游攻略
- **落地组合**：theme light/mono + cover 大图 → bullets 图文页 3-4 → timeline 历程 → chart 数据 → closing-image

## 三、版面与 UI / 数据可视化领域借鉴（跨领域营养）

| 领域 | 核心原则 | 落到 deck-stage |
|:---|:---|:---|
| 瑞士网格系统（杂志排版） | 栏宽一致、基线对齐、留白即设计 | 内容页标题左缘与封面 title 左缘对齐（builder 已保证）；配图页图文比例固定 |
| Dieter Rams 十原则（工业设计） | 好的设计是克制的、诚实的 | bullets ≤ 6 条 / timeline ≤ 8 条上限主动少用；stats ≤ 4 张克制排；删除一切非必要装饰 |
| Tufte 数据墨水比 | 图表里每一点墨都要承载数据 | chart 自绘柱去网格只留基线；chart-line 平滑曲线 + 直接数值标签；chart-pie 分类 ≤ 5 类 |
| IBCS 商业图表规范 | 同类元素同色、场景图统一、突出差异 | 节色体系即 IBCS 场景图（blue 概览/green 成果/rose 反思…）；同指标跨页同节色；deltaUp 红绿语义全 deck 一致 |
| 金字塔层级（麦肯锡表达） | TL;DR → 支撑数据 → 细节 | overview 的 tlDr 一行结论 + 数据卡；每页标题行即结论，正文是论据 |
| 杂志编辑设计 | 图文比 60/40、导语 + 正文分层 | bullets 配图页（image 字段）图占右侧 40%；t 是导语、d 是正文 |
| 苹果官网大图美学 | 一屏一焦点、大图出血、留白呼吸 | cover-image/closing-image 整页铺图；bullets 主动压条目数保呼吸感 |
| 无障碍与可读性 | 对比度、字号层级、色盲友好 | 文字对比度以 theme 令牌为准不自定义；数据传达不依赖颜色（deltaUp 红绿 + ↑↓ 符号/文字并写） |

## 四、节奏与演讲话术借鉴（静态 PPT 的「动效」）

- **版面节奏（动效的静态替代）**：字号三级对比（页标题 / 条目 t / 描述 d）；留白即节奏——信息密度高的页接一页大留白页；相邻页版式不重复（overview → timeline → bullets → chart 交替）。
- **颜色节奏**：节色随叙事递进——blue（总览）→ green（成果）→ purple（成长）→ rose（反思）→ orange（展望），读者靠颜色感知进度；单页节色元素 ≤ 2 处。
- **翻页节奏**：年报 8-10 页、月报 7-9 页、周报 6-8 页、日报 4-5 页；每 3-4 页内容接 1 页图表或大图页换气。
- **话术借鉴（notes，TED 演讲结构）**：
  - 开场白：15 秒钩子（一个数字 / 一个问题 / 一句断言），不念封面标题
  - 数据解读三句式：「这个数是多少 → 为什么重要 → 和基准比怎么样」
  - 过渡句：每页结尾一句「那具体怎么做的呢 / 接下来看什么」衔接下一页
  - 收尾：号召句（行动 / 展望），不写「谢谢观看」照读
  - 语气与深度按 user-config.md 的 AUDIENCE 画像：高管听结论、同行听方法、客户听价值
- **静态可编辑优先**：能用原生形状（chart/chart-pie/chart-line/overview 数据卡）呈现的信息绝不用截图；截图只留给封面/结尾的视觉冲击页。

## 五、主题 → 方案决策表（先锁定风格，再套组合）

> 生成时按用户主题词命中第一列，直接采用推荐组合；主题横跨多格时取内容占比最高者。theme 与 cover-template 截图的 `data-theme` 必须一致。

| 用户主题（关键词） | 推荐风格 | theme | 节色与页型结构 | 封面要点 |
|:---|:---|:---|:---|:---|
| 述职/汇报/年报/月报 | S1 麦肯锡 | biz（浅）或 tech（深） | blue overview → green timeline → purple bullets → rose bullets → orange chart → closing | stats 4 张数据卡，title=结论句 |
| 周报/日报 | S1 数据化 | biz | blue overview → green timeline → rose bullets → orange bullets | stats 2-3 张，badge=周期 |
| 产品发布/新品/上线 | S2 苹果 | tech | cover → bullets 特点 3-4 → chart 数据 → timeline 里程碑 → closing | stats 1-2 张，title 大字 ≤ 12 字 |
| 技术分享/架构/参数 | S3 华为 | tech 或 mono | overview 参数卡 → bullets 特性 → chart 对比 → chart-line 趋势 → closing | stats 4 张满排，badge=规格标签 |
| 演讲/读书/公益/故事/年会 | S4 TED | warm | cover 金句 → timeline 故事 → bullets 洞察 → closing 号召 | stats 清空，title 一句金句 |
| 答辩/开题/论文/课题/课件 | S5 学术 | light 或 biz | cover → bullets 目录 → overview 背景 → timeline 方法 → chart 实验 → bullets 结论 → closing 致谢 | badge=院校，subtitle=答辩人+导师 |
| 融资/BP/商业计划/路演 | S6 投资 | tech | cover → bullets 痛点 → bullets 方案 → chart-pie 市场 → chart-line 财务 → timeline 里程碑 → closing | stats 3 张融资数据 |
| 政务/党建/述职述廉 | S7 政务 | warm 或 tech | cover → overview 数据面板 → bullets 分项 → chart 数据 → bullets 展望 → closing | badge=单位全称 |
| 品牌/画册/作品集/探店/旅游 | S8 杂志 | light 或 mono | cover 大图 → bullets 图文页 3-4 → timeline 历程 → chart 数据 → closing | stats 清空，title+导语 |
| 培训/教学 | S5 教育化 | light | cover → bullets 目标 → bullets 讲解 → chart 示例 → bullets 练习 | badge=课程名 |

## 六、纪律

- **借鉴 ≠ 照搬**：风格库是思考起点与质量底线，不是硬套模板；用户已有品牌色/VI 时以其为准
- **克制优先**：Dieter Rams 十原则——能删的装饰都删；条目数主动低于上限（6/8）比满排更高级
- **一次一风格**：整份 deck 锁定一种风格（节色体系除外，节色是叙事进度不是风格），禁止每页换风格
- **封面主题一致**：cover-template 截图的 `data-theme` 必须与 data.json 的 theme 一致，禁止封面 tech 深蓝配正文 light 白底
- **静态可编辑优先**：原生形状能表达的信息不截图；截图只留给封面/结尾视觉页
- **拿不准就问**：主题风格归属不明 / 用户审美偏好不明时，AskUserQuestion 列 2-4 款候选（各附一句话气质描述），不替用户决策
- **组合可微调**：决策表组合是默认起点，用户口头指定（「换个浅色的」「要庄重点」）即按指定微调并沿用其余
