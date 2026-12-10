# CHANGELOG · 谋定（mentor）

谋定个人投资罗盘技能与看板页面（mentor.html）的版本变更记录。版本戳 `mentor@N` 写在页面 `<meta name="sf-template">` 与 SKILL.md；本文件记录每个版本改了什么，每次升级时同步记一条。

## @20（2026-12-09）方案分段条 + 锚点导航 + 信号色块 + 仓位进度条
- 方案分段条：头部「方案」pill 内嵌 select 下拉升级为胶囊分段条（.preset-seg：轨道内按钮组 + 主题色渐变滑动指示器，left/width 丝滑滑动对齐当前项，窄屏横向滚动），与弹框方案匣同源（data/presets.json），点击即切换（applyPreset 复用）；syncPresetHead 重写渲染按钮 + movePresetInd 定位指示器（含滚动偏移），resize 重定位
- 锚点导航：hero 新增 .anchor-nav（9 胶囊：概览 + 8 区块，自动收集 section h2 标题去图标/徽章），点击平滑滚动（section scroll-margin-top 避吸顶遮挡）+ IntersectionObserver 视口联动高亮，窄屏横向滚动
- 信号色块单元格：信号清单表格升级为网格色块（.sig-grid/.sig-cell），整格按动作染色（买红/卖绿/暂停琥珀/观察粉/持有中性，左色带 + 低透明度整格底），涨跌幅按 A股红涨绿跌，动作变标签芯片，底部一行参考价/建议仓位/风险态，hover 上浮 + 主题色描边
- 信号毛玻璃浮层：点击色块弹出 .sig-pop（backdrop-filter blur 遮罩 + 居中卡片 scale+fade 丝滑入场），详情含动作/类型/风险芯片 + 参考价/涨跌幅/建议仓位/优先级/来源/日期六格 + 触发理由全文，Esc/点遮罩/✕ 关闭（锁滚动）
- 仓位进度条：持仓组合总仓位升级大数字卡（.pos-big + 上限标注 + 渐变进度条，仓位/上限比例超 80% 变红警示 hot），每只持仓新增仓位行（市值大数字 + 占比条 + 百分比），进度条 rAF 生长动画（先 0 宽后拉目标，animatePosBars 提取复用）；修复仓位条单位 bug（posPct/maxPos*100 换算错误）

## @19（2026-12-08）原生弹框清零（自定义确认弹框 qdDialog）
- 页面新增通用确认弹框 #qdMask（Promise 式 qdDialog：QD_RESOLVE 状态机，title/body/okText/okClass 可配，支持输入模式（input/def，Enter 确认/Esc 取消）与危险操作 danger 红色按钮，确定/取消/遮罩点击/Esc 关闭全部 resolve 归一）
- 方案匣两处原生弹框替换：另存方案名（prompt → qdDialog 输入模式，默认值取自原方案名）与删除方案确认（confirm → qdDialog danger 模式），全局 Esc 关弹框并入 qdClose
- 修复：#qdMask .dialog-body 覆写 min-height:0（防继承大面板 38vh 把小弹框撑高）

## @18（2026-11-17）头部方案下拉 + 回测报告新窗口 tab
- 头部「方案」pill 改下拉：pill 内嵌原生 select（appearance:none + SVG 箭头 data URI，移动端走原生滚轮），options 与弹框方案匣同源（data/presets.json），change 即切换（applyPreset 抽取复用：PUT config.json → active 更新 → PUT presets.json → toast；失败回滚同步下拉，同名不切）
- 回测报告改新窗口 tab：点击「回测」时预开空白 tab 写「回测进行中」等待页（异步回调 window.open 易被弹窗拦截），跑完 openBacktestReport 指向报告；弹窗被拦兜底退回当前页跳转，主页面不再被带走

## @17（2026-11-17）贵金属行情区块 + 黄金 ETF 进网格
- 数据层：fetch_indices.py 接入新浪外盘接口（hf_XAU/hf_XAG/hf_GC/hf_SI），一次请求拉齐伦敦金/伦敦银/纽约金/纽约银，涨跌%由昨收自算；单标的失败只进告警不阻塞
- 页面：大盘行情卡新增「贵金属」分组（4 卡），按国际惯例涨绿跌红（与美股同款 us 反转）；标题徽章自动计入「贵金属 4」；hint 标注「仅行情参考，不参与网格」
- 网格池：华安黄金ETF（518880）以 etf 类型加入 targets，走现有 AkShare 前复权链路

## @16（2026-11-17）表格隔行斑马纹
- 看板所有 .tb 表格加 zebra（rgba(127,140,160,.06) 中性灰蓝半透明，深色/浅色主题通吃），zebra 规则写在 hover 之前保证悬停行优先
- 部署版 serve.py /admin 管理页三张表同步加 td 级 zebra

## @15（2026-11-17）卡片标题右侧统计徽章
- 新增 .h-stats/.h-stat 胶囊徽章组件（ok/warn/bad/up/down 语义色），6 张卡各配统计：数据健康三态计数+数据源数、大盘指数分组数、快照涨跌家数、信号买卖计数、持仓只数、阶梯标的数
- 手机端自动换行，375px 无溢出

## @14（2026-11-17）手机端适配
- 375px 窄屏五类溢出修复：主网格 minmax(0,1fr) 防 min-content 撑破、阶梯网格 min(min(320px,100%),1fr)、持仓行 flex-wrap、dvh 动态视口单位（iOS 地址栏）、警告 chip 省略号
- 弹框全屏贴合、表单两列换行、右下 dock 图标化

## @13（2026-11-17）弹框底部操作区优化
- 参数配置/持仓回填两个弹框底部操作区一致化：保存/取消按钮右对齐放大、消息区让位，入场动画细节微调

## @12（2026-11-17）两张图表
- 网格阶梯卡内 SVG 价格阶梯图：卖 5 档在上（红）、买 5 档在下（绿）、现价黄色虚线居中，Y 轴严格按价格比例——档距是否均匀一眼看清
- 持仓市值占比堆叠条（网格/转债/现金占比）

## @11（2026-11-17）回测按钮 + 后台回测接口
- 页面「回测」按钮 + serve.py 新增 /api/backtest（skill 版与部署版同加）：后台跑网格回测压力测试，跑完自动打开报告
- 修复两个 bug：window.open 包在 setTimeout 被 popup 拦截（改 location.href）；跑完按钮 disabled 未恢复

## @10（2026-11-17）刷新按钮异步轮询态
- 「刷新信号」改为异步轮询：按钮「刷新中」转圈、并发 409 提示「已在刷新中，等待完成…」、跑完页面数据自动更新

## @9（2026-11-17）大盘行情区块
- 页面新增第 9 个数据区块「大盘行情」：A股/港股/美股 8 大指数三组卡片
- 数据层新建 fetch_indices.py（新浪轻量源一次请求拉齐 + BaoStock 备源），signals.json 新增 market 契约字段
- 涨跌色随各地习惯：A股/港股红涨绿跌，美股反色绿涨红跌

## @8（2026-11-17）右下工具栏图标 + 文字标签
- 6 按钮图标标准化（齿轮/银行卡/下载/上传箭头）+ 直接带文字标签（参数/持仓/换肤/刷新/导出/导入）
- 窄屏（≤640px）自动收成纯图标态

## @7（2026-11-17）网格阶梯卡片化
- 「网格阶梯」区块改造：ECharts 折线图 + 40 行平铺表格 → 每标的一张卡（名称+代码+现价金色高亮，5 档横排，卖红买绿，下限价小字提醒）
- 移除 ECharts 依赖（页面少一个脚本请求）

## @6（2026-11-17）弹框遮罩层级 + 头部固定
- 弹框遮罩 z-index 80→200：弹框打开时右下 dock 被盖住，关闭恢复
- 头部 hero 改 sticky 固定：滚动时 logo/slogan/4 状态徽章钉顶，内边距 24→16px

## @5（2026-11-17）hero 品牌升级
- 移植部署版青铜天盘 logo（双环+四方刻度+风波浪线+金色谋字）+ slogan「先胜而后求战 · Win before you fight.」——skill 版与部署版品牌统一

## @4（2026-11-17）三处硬伤修复
- quotes 涨跌%死列修复：refresh.py 落盘补 pct_change 字段（无此列时按前收自算）
- 涨跌颜色对齐 A 股习惯：默认夜空金主题对调涨跌色（红涨绿跌），美股等外盘维持反色

## @3（2026-11-17）方案匣四套预置策略
- 内置 default（兜底）+ 新手稳健/均衡成长/进取积极四套预置方案；reference.html 兜底内嵌同款种子（presets.json 缺失/损坏仍显示）
- 「补预置方案」入口（同名跳过、保留用户方案）；usage-guide 增「四套预置方案怎么选」选型表

## @2（2026-11-16）方案匣 + 第四份数据
- 配置弹框新增「方案」页签：多套参数快照另存/切换/删除（default 兜底不可删）
- 新增数据契约 data/presets.json（serve.py 白名单+校验、备份导出导入纳入）；hero 状态栏显示当前方案

## @1（2026-11-16）谋定初版（前身 calm 更名）
- 全套更名：目录/文件名/版本戳 mentor@1/内嵌 ID meta/localStorage 命名空间/console 前缀/备份文件名
- 品牌：青铜天盘 logo、「谋定 MENTOR」、slogan「先胜而后求战 · Win before you fight.」
