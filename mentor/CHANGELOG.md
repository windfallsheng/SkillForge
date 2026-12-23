# CHANGELOG · 谋定（mentor）

谋定个人投资罗盘技能与看板页面（mentor.html）的版本变更记录。版本戳 `mentor@N`  写在页面 `<meta name="sf-template">` 与 SKILL.md；本文件记录每个版本改了什么，每次升级时同步记一条。部署版工程（deploy/）独立记 `## deploy@X.Y.Z` 条目（版本戳见 deploy/VERSION）。

## deploy@1.69.0（2026-12-23）滑块多形状随机 + 验证通过自动进入 + 双响应修复
- 拼图滑块业内多形态（极验/阿里云盾风格）：7 种轮廓（round 圆角方块 / circle 圆 / triangle 三角 / pentagon 五边形 / hexagon 六边形 / star5 五角星 / diamond 菱形）每次随机 + 随机旋转角，缺口与拖动块同形状同角度，对齐时星形吻合；凹槽改为同形状 path 渲染（内阴影/高光/暗边随轮廓走）
- 验证通过自动进入：滑块通过且密码已填 → 420ms 自动提交登录表单跳转首页（业内体验）；密码未填则提示「输入密码后点击进入」不抢跳
- 修复双响应畸形：登录成功 _set_sid 后残留 _redirect 造成双 302 状态行污染 keep-alive 连接（验证通过却跳转失败）——删 3 处残留调用；_body_json 失败已发 400 后 5 个调用点（share/update_expiry/revoke_guest/update_guest_expiry/slider_check）继续发第二响应——统一提前 return
- 验证：raw socket 单 302/单 400 + Playwright Chrome 桌面拖拽自动跳转 /mentor.html + 390px 移动端真实触摸通过 + 云端 Pyxis 5 连采样 5 种形状/角度、登录单响应

## @108（2026-12-21）全页面主题同步（全局 key mentor-theme 跨页跟随）
- 问题：首页七套主题切换后，回测报告/登录/管理/分享快照等二级页主题不变——三处主题存储割裂（首页 NS+theme、回测页 mentor-bt-theme、登录/管理/分享页固定夜金单套）
- 方案：不每页放换肤坞——统一全局 key `mentor-theme`：首页/回测页切换时双写（原 key + 全局 key），二级页启动读全局 key + 监听 storage 事件跨页即时同步（同值跳过防回声），各页只跟随不新增切换入口
- 首页（reference.html）：applyTheme 双写 mentor-theme；启动读 mentor-theme 优先（旧 NS+theme 回退）；补 storage 监听
- 回测报告（deploy/core/backtest.py）：双写 mentor-theme + mentor-bt-theme（旧 key 兼容迁移）；启动读全局优先；补 storage 监听；terminal 主题强调色与首页对齐（#10b981→#ffb000）
- 登录/管理页（deploy/serve.py _page）：单套 :root 换七套主题变量（含 --thead-bg 表头背景补全），启动读全局 + storage 跟随；浅色 mint/paper 用深色 ok/warn/danger
- 分享快照/404/过期页：七套主题变量 + 氛围背景金色硬编码改 color-mix 变量化 + THEME_JS 注入（三页均读全局 key 跟随）
- 版本戳 @107→@108；四处回炉（reference 模板 / qoder-cn 副本 / MyWork / deploy/web）+ Pyxis 仓库 + 华为云（部署版 deploy@1.67.0→1.68.0）

## @107（2026-12-21）通行码完整码留档 + 打开目录入口 + 历史中心补强
- 访客通行码明文留档（auth.py）：issue_guest 额外存 code 字段、guest_status 返回明文——管理页列表从「•••• 后两位」改为显示完整码 + 每行「复制」按钮（旧码无字段回退脱敏显示），签发成功提示条同样带完整码 + 复制按钮；登录人随时可查看/转发（.auth/ 600 权限不落日志，哈希验证路径不变；明文只在 admin 管理页下发）
- 管理页「打开目录」：回测历史/数据备份两个分区标题行右侧各加「📂 打开目录」按钮（POST /api/admin/open_dir，白名单 bt→outputs/backtest-history、backup→backup/）——本机跑服务直接弹 Finder；Linux 无图形环境返回目录路径提示（h2 内按钮防冒泡不触发分区折叠）
- 单机版三接口（scripts/serve.py）：POST api/open-dir（白名单 root/backup/outputs，服务主机弹文件管理器）、GET api/backups（backup/ 文件名清单，内容仍不对 HTTP 暴露）、POST api/backtest-history/delete（文件名格式白名单 + 同步 backtest-history.json 清单）
- 单机版历史中心补强：新增「🗄 数据备份」分区（文件名列表 + 📂 打开备份目录）；回测历史每行加「删除」按钮（qdDialog 确认后删除留档并刷新）；底部加「📂 打开数据文件夹」；三处均仅单机版渲染（部署版主页面隐藏，管理在 /admin 页）
- 版本戳 @106→@107；四处回炉（reference 模板 / qoder-cn 副本 / MyWork / deploy/web）+ Pyxis 仓库 + 华为云（部署版 deploy@1.66.0→1.67.0）

## @106（2026-12-21）分享功能大升级（多消息 + 有效期 + 历史管理）
- 分享入口上移：从消息行操作按钮移到会话头部（会话名后第一位，与 ✎/🔍 同排）；标题栏图标放大——✎ 0.78rem→0.95rem、🔍 14px→16px、新增分享图标 16px（@78 消息行操作按钮改回复制/重新生成/重新发送/删除四件）
- 分享弹窗（aiShareMask）：列出会话全部消息勾选（默认全选可手动取消 + 全选切换 + 已选计数），有效期三档 radio——7 天（默认）/30 天/长期有效；生成链接后沿用 qdDialog 展示链接 + 复制兜底
- 服务端多消息快照（rec v2）：POST /api/share 收 {chat, indexes[1..50], ttl}，从服务端存档取消息落盘 {v:2, ttl, expires_at, messages[]}（空消息自动跳过）；旧 v1 单消息记录分享页兼容渲染
- 有效期与过期校验：GET /share/{id} 读 expires_at 超时返回 404 过期页（「这条分享已超过有效期」）；分享页 foot 显示「N 条消息只读快照 · 有效期至 YYYY-MM-DD HH:MM / 长期有效」，多消息虚线分隔
- 管理页分享表升级：列改 链接|会话|消息|有效期|创建时间|操作——消息数显示（N 条）、有效期显示到期时间（过期红标）、行内 select 三档 + 改期按钮（POST /api/share/update_expiry 从当前时刻重新起算）、删除按钮（撤销改为删除，删后链接立即 404）
- 修复：分享弹窗 CSS 显隐类与 openMask 体系不一致（.ai-share-mask.on → .open）导致弹窗不显示——本地 Playwright UI 验证 24 项全 PASS（含桌面/手机视口/管理页）后随 @106 发布
- 版本戳 @105→@106；五处回炉（reference 模板 / qoder-cn 副本 / MyWork / deploy/web / Pyxis web）+ 华为云（部署版 deploy@1.65.0→1.66.0）

## @105（2026-12-21）锚点导航高亮居中 + 管理页移动适配
- 问题①：小窗口下锚点导航单行横滑，scrollspy/跳转切换高亮时锚点栏不跟随——滚到 后面区块（如「数据健康」），高亮 tab 留在屏幕外看不见
- 修复①：setAnchorActive 切换高亮后，若高亮按钮溢出锚点栏视口，锚点栏自动横滚让 它尽量居中（首尾夹紧不越界，smooth 平滑、reduced-motion 直切）
- 问题②：管理页表格无高度限制（记录多时页面拉超长）、无筛选、无全局展开收起、顶 部品牌区不固定且占高（logo 76px + 标题 + slogan 竖排）
- 修复②（deploy@1.64.0）：品牌条粘性吸顶并压缩为横排（logo 42px + 标题/slogan 一 行 + 右侧「全部展开/收起」按钮，手机端再压缩并隐藏 slogan）；全部表格包滚动容器（纵向限高 340px + 吸顶表头 + 手机横向滚动）；安全态势/最近登录/分享链接/回测历史 注入筛选工具行（文本搜索；最近登录另加成功/失败状态筛选 + 无匹配提示）；≤760px 断点整体收紧适配手机
- 版本戳 @104→@105；四处回炉 + Pyxis 仓库 + 华为云（部署版 deploy@1.63.0→1.64.0）

## @104（2026-12-21）弹框遮挡修复 + 原生控件全面自定义化
- 问题①：手机端「🛡 管理」下拉被吸顶锚点导航遮挡截断——@102 给 admin-wrap 设 z-index:51 创建堆叠上下文，困住 adminPop 的 fixed z-index:300（对外仅 51），低于锚点导航 60
- 修复①：移动端 admin-wrap z-index 51→65（> 锚点导航 60、< 弹框 200/260）；adminPop 打开时按按钮 rect 定位（右对齐 + 下方 8px 夹紧视口），不再依赖 fixed 静态位置（此前会盖住按钮本身）
- 问题②：全部原生控件与主题不协调——select 弹原生 option 层（深色主题白底突兀、手机体验差）、清空会话弹原生 confirm、number 输入带原生增减箭头
- 修复②：全部 9 个原生 select 包壳 .sel-custom 自定义下拉组件（按钮 + fixed 选项浮层 z-index:500、选中同步 change 事件零改既有逻辑、点外部/再点关闭、视口夹紧定位、动态行由 MutationObserver 自动接管）；confirm 替换为 qdDialog 自定义确认框；number input 隐藏原生 spinner
- 修复③：MutationObserver 与 textContent 赋值互相触发导致主线程死循环（页面卡死）——syncTxt/syncCustomSel 相同值不再写 DOM
- 验证：playwright 375×812 实测——admin-pop 完整显示在锚点导航之上（elementFromPoint 命中下拉内容）、sel-custom 展开 3 选项点击后 select.value 同步（all→user）按钮文本刷新下拉关闭、动态行 select 自动包壳、qdDialog 标题/正文/danger 按钮/mask 全对、页面交互流畅无死循环
- 版本戳 @103→@104；四处回炉：reference.html 模板、本机实例、deploy/web、qoder-cn 副本 + Pyxis 仓库

## @103（2026-12-21）手机端方案段收进下拉（标题栏减负）+ 锚点导航确认单行横滑
- 问题：标题栏内容多（市场/信号/风控徽章 + 方案 4 胶囊 + 账户入口），手机窄屏方案胶囊轨道占掉大半横幅仍放不下
- 修复：≤768px 方案段收起为「方案 · 当前方案 ▾」单个胶囊按钮（轨道/⋯ 隐藏），点开 segPop 下拉列全部方案（内置 4 套 + 自建，当前选中标记 on），选中即切换并关闭；桌面端仍为轨道胶囊 + 溢出 ⋯ 收纳不变；segMore/segTrigger 共用 toggleSegPop（窄屏 renderSegPopAll 列全部、宽屏 renderSegPop 只列自建），关闭逻辑抽成 closeSegPop 统一处理
- 锚点导航：确认本来就是单行 + overflow-x 横滑（隐藏滚动条），手机可触摸左右滑动，无需改动
- 验证：CDP 375×812 实测——轨道/⋯ 收起、seg-trigger 显示、点击展开下拉列出 default*/新手稳健/均衡成长/进取积极（当前选中带标记）、点选后下拉关闭；1280 桌面 seg-trigger 隐藏轨道恢复；docSW=375 无横向溢出；node --check 内联 JS 语法全过
- 版本戳 @102→@103；四处回炉：reference.html 模板、本机实例、deploy/web、qoder-cn 副本

## @102（2026-12-21）手机端标题栏账户入口固定右上角（不再被挤出视口）
- 问题：主页面标题栏内容多（市场/信号/风控徽章 + 方案分段条 + 账户入口），手机窄屏下账户入口排在横滑区最右被挤出视口，「管理/退出」按钮手机上不可见
- 修复：≤768px 时账户入口（adminWrap）改为 absolute 固定标题区右上角（top:20px right:24px z-index:51，移出横滑区永不挤出），标题区 titles 加 padding-right:96px 防重叠；桌面端仍排标题栏最右不变
- 验证：CDP Emulation.setDeviceMetricsOverride 真实 375×812 模拟（Chrome headless 有 500px 最小视口限制，--window-size 无效）：按钮 x=283 y=138 视口内可见、docSW=375 无横向溢出、截图确认与标题无重叠
- 版本戳 @101→@102；四处回炉：reference.html 模板、本机实例、deploy/web、qoder-cn 副本

## @101（2026-12-21）回测链路根治：占位页自轮询 + 后台冻结兜底 + 失败可见
- 问题：部署版手机执行回测「一直没有任何结果」——点「回测」后预开占位 tab，手机浏览器把主页面切后台并冻结其 JS 定时器，主页面轮询停摆、占位页永远停在「回测进行中」；后台任务失败原因也无从显示（serve.log 证实 POST 202 后再无 status 轮询）
- 修复：占位 tab 改为自轮询（about:blank 继承 opener origin，占位页在前台自己 fetch backtest-status，完成后自己跳报告，失败显示原因 + 持续重试，不再依赖主页面存活）；主页面补 visibilitychange 恢复前台立即补轮询；status 查询失败时 toast 提示到「历史」中心查看；openBacktestReport 防重复导航（目标 URL 已打开则不动）
- 连带修复（分离式部署实例）：MyWork/mentor 缺 user-config.md（CORE_HOME 未配置，回测秒失败「计算核心仓库未配置」）+ 缺 scripts/refresh.py（信号刷新链同样缺失），已补齐并把 CORE_HOME 指向 Pyxis 计算核心仓库
- 验证：node --check 语法全过；file:// 场景实测占位页错误分支（显示「查询失败」+ 重试）；同源端到端实测 POST /api/backtest → 268 交易日重放 → 报告 200 可访问；分离式实例重启后回测真实跑通（+3.5% 区间收益报告落盘）
- 版本戳 @100→@101；四处回炉：reference.html 模板、本机实例、deploy/web、qoder-cn 副本

## @98（2026-12-21）会话 AI 头像图标白泡黑星统一（与主题协调）
- 问题：消息列表 bot 头像与抽屉头部头像的机器人图标是「深头白面」（#0a0d12 黑泡 + 白五官，@63 金盘深头设计）——浅 accent 主题（night-gold/tech-blue/warm-gold/terminal 金/青/橙金/琥珀底）下大面积黑色与主题不协调、显突兀；且与 fab 悬浮球/空态大图的「白泡黑星」不一致（同一机器人两种配色）
- 修复：头部 ava 与消息 bot ava 统一为白泡黑星（白泡 fill #ffffff + 细深描边 rgba(10,13,18,.3/.28)，五官深色 #0a0d12），与 fab/空态同源一致；删除 mint/paper 反转特例（@53 遗留，全局统一后不再需要）
- 验证：CDP 实测 7 主题（night-gold/tech-blue/warm-gold/mint/paper/bull-red/terminal）消息头像+头部头像 computed fill 全部白泡黑星；多主题截图确认
- 版本戳 @97→@98；四处回炉：reference.html 模板、本机实例、deploy/web、Pyxis 仓库、SkillForge 仓库、华为云

## @99（2026-12-21）拖拽触摸反馈 + SSE 滚动脱离 + 分享复制兜底 + 部署管理入口
- 问题①：拖拽手柄手机端「按住一会才能拖、按住不放大」——CSS 放大仅 :hover（手机无 hover 无反馈），且满宽态竖条贴屏缘 4px 与 iOS 左缘返回手势抢 touchstart
- 修复①：:hover/:active/.drag 三态同款放大（20×52 抓纹加长 accent 高亮光环保留，拖拽中 JS 挂 .drag 类按住即反馈）；手机满宽态竖条内移 4→12px 避开 iOS 边缘手势
- 问题②：SSE 流式输出时上滑消息列表「抖」——原逻辑 dist>240 才脱离跟随，手机 touch 滚动无 wheel 事件，上滑 240px 内流式输出把列表一次次拉回底部
- 修复②：scroll 监听加 aiLastTop 检测 scrollTop 减小（用户上滑）即脱离跟随（dist>60 防误判，程序贴底滚动只增不减不误判），滑回底部自动恢复跟随
- 问题③：部署版分享「复制链接」手机端静默失败——HTTP 环境无 navigator.clipboard，按钮点击无任何反应
- 修复③：clipboard → execCommand("copy") 双重兜底，全失败提示长按输入框手动复制；弹窗文案注明链接长期有效、管理页「分享链接」区可随时撤销
- 新增④：部署版管理入口——AI 会话头部新增盾牌按钮（仅部署版 admin 显示，新窗口打开 /admin 管理页：用户管理/登录日志/分享清单）
- 验证：CDP 实测把手按住/触摸放大 12→20px、滚动三态（贴底跟随→上滑脱离→回底恢复）、分享弹窗复制兜底、admin 按钮显示/隐藏
- 版本戳 @98→@99；四处回炉：reference.html 模板、deploy/web、Pyxis 仓库、SkillForge 仓库、华为云

## @100（2026-12-21）标题栏账户入口（部署版）+ 登录/管理页五层氛围对齐
- 新增：部署版主页面标题栏右侧（方案胶囊旁）账户入口——admin 显示「🛡 管理」下拉（管理页 /admin 新窗口 + 退出登录 /api/logout），guest 显示「退出」直接登出，本地版隐藏；下拉浮层同 seg-pop 风格，点外部自动收起
- 修复：登录页/管理页/分享快照页背景只有单层网格（32px），补全主页面同款五层科技氛围——60px 网格 + 8 星点 + 顶部光晕 + 扫描线 + 移动光带（reduced-motion 关闭动画）
- 版本戳 @99→@100；四处回炉：reference.html 模板、本机实例、deploy/web、CHANGELOG（Pyxis/华为云由部署升级同步）

## deploy@1.66.0
- 同 @106：会话头部分享按钮（图标放大 + 多选弹窗默认全选 + 有效期三档）+ 服务端多消息快照 v2（indexes/ttl/expires_at）+ 分享页多消息渲染与过期 404 页 + 管理页分享表消息数/有效期/改期/删除

## deploy@1.65.0
- 管理页与罗盘主页同宽：.wrap.wide 960px→1280px，桌面左右边距与首页一致；底部 padding 加大留白给悬浮操作栏
- 底部操作栏悬浮固定：← 回到罗盘 / 退出登录 移出卡片，横贯视口底部 fixed 不随内容滚动（毛玻璃渐变底 + 顶部描边，按钮区与 1280 内容区对齐）
- 内容区底部留白 116px（手机 112px）：滚动到底最后区块与悬浮栏保持 ~40px 间隙互不遮挡；手机断点悬浮栏收窄（12px 边距 + 安全区适配）

## deploy@1.64.0
- 同 @105：管理页粘性压缩品牌条（横排 + 全部展开收起按钮）+ 表格滚动容器（纵向限 高/吸顶表头/手机横滚）+ 筛选工具行（最近登录成功/失败状态筛选 + 文本搜索）+ ≤760px 手机适配

## deploy@1.63.0
- 管理页加宽：登录页保持 460px，管理页 .wrap.wide 960px——6 个折叠分区表格（安全态势/通行码/最近登录/活跃会话/分享/回测/备份）不再挤成窄条
- tab 图标统一：登录/管理/分享快照/分享 404 页 head 补 `/favicon.png`（谋字金圆，与主页面内嵌 SVG 同款图案）；回测报告页补内嵌 SVG favicon（file:// 本地打开同样显示，不依赖服务路由）
- 分享快照页背景对齐：补主页面同源氛围——4px 金色横纹 + 60px 网格 + 8 星点 + 顶部光晕（此前为纯色深底无条纹）

## deploy@1.62.0
- 同 @104：弹框遮挡修复（管理下拉层级提升 + 按钮定位）+ 原生控件全面自定义化（select 自定义下拉 / confirm 改 qdDialog / number 去原生箭头）+ MutationObserver 死循环修复

## deploy@1.61.0
- 同 @103：手机端方案段收进「方案 · 当前 ▾」下拉（列全部方案），标题栏不再拥挤

## deploy@1.60.0
- 同 @102：手机端标题栏账户入口（管理/退出）固定标题区右上角，窄屏不再被挤出视口

## deploy@1.59.0
- 同 @101：回测占位 tab 自轮询（手机后台冻结主页面不卡壳）+ visibilitychange 补轮询 + 失败原因可见 + 防重复导航

## deploy@1.58.0
- 同 @100：主页面标题栏账户入口（admin 管理下拉 / guest 退出）+ 登录/管理页五层氛围背景（网格/星点/光晕/扫描线/移动光带）

## deploy@1.57.0
- 同 @99：拖拽手柄触摸反馈（按住即放大）+ SSE 流式滚动脱离 + 分享「复制链接」execCommand 双重兜底 + 部署版管理入口（AI 会话头部盾牌按钮 → /admin 管理页：用户管理/登录日志/分享清单）

## deploy@1.56.0
- 同 @98：会话 AI 头像图标白泡黑星统一（消息/头部头像与 fab 悬浮球一致）

## @97（2026-12-18）加载期假死根治：fab 提前绑定前移 + 渲染分片 + 把手贴内缘
- 问题①回顾：@96 的 aiLoad 空闲延后没根治「刚打开拖不动，过一会自己动了」——真凶是事件绑定窗口：fab 球渲染可见（文档中部）到主 script 尾部才挂监听器，慢机慢网下窗口数秒；mermaid defer 还把 DOMContentLoaded 拖后，@96 及以前的 aiInit 绑定长期失效
- 修复①：fab 拖拽/点击全量改 document 捕获阶段委托（@97），再加固：绑定块前移到主 script 开头（§0.5，IIFE 内 NS 定义后）——script 一执行监听器即挂，窗口只剩 fab DOM 到 script 标签的几行 HTML 解析；回调依赖（NS/AI_TOUCH/aiOpenDrawer）均延迟求值零依赖
- 修复①b：signals.json 到达后 10 区块连渲改 setTimeout(0) 逐区块分片让位，渲染期间触摸/点击及时响应（longtask 从数百 ms 降到 2 段共 ~140ms）
- 问题②：满宽态拖宽把手不在弹框边缘、向里缩 30px——@96 贴边吸满的几何妥协：满宽态把手刻意内移 17px+热区半宽，手指先到屏缘时 dx 不够一次拖满
- 修复②：满宽态把手贴抽屉内缘（容器 left:0 热区 0~26 全屏内可抓 + 竖条 4~16px 贴边缘），resMove 贴边吸满加拖宽方向判定（widening）——拖窄起步手指仍在边缘 24px 内不会误吸满死区
- 回归：手机 14/14（把手贴边 F1、方向判定 E1b、阈值 E1c/d、贴边吸满双模式、加载期 T0 立即拖跟手 + tap 点开）+ 桌面 6/6；6x CPU 节流慢机模拟下窗口期拖拽事件 875ms 生效全程跟手、点开即开
- 版本戳 @96→@97；四处回炉：reference.html 模板、deploy/web、Pyxis 仓库、华为云

## deploy@1.55.0
- 同 @97：fab 提前绑定前移 + 渲染分片 + 满宽态把手贴内缘（把手在弹框边缘不再内缩）

## @96（2026-12-18）加载期假死 + 手柄拖不满宽：双修复
- 问题①：手机刚打开页面拖不动、点不开，过一会「自己动了」才正常——弱网弱 CPU 时 4 个同步 vendor + aiLoad 数据渲染抢占主线程，触摸事件排队，渲染完积压手势补执行才恢复
- 修复①：aiInit 末尾的 aiLoad() 改为主线程空闲再跑（requestIdleCallback 优先、timeout 800 兜底；Safari/iOS 无此 API 走 setTimeout 350），事件绑定早于渲染，首屏拖拽点按先响应
- 问题②：抽屉拖到最大到不了屏幕边缘——几何限制：满宽态手柄在屏内 ~30px，手指先到屏缘时 dx 最多约 30px，从窄宽一次拖不到 innerWidth、98% 吸附阈值也够不着
- 修复②：resMove 开头加贴边吸满——手指进入拖宽方向的屏幕边缘 24px 内直接满宽（left/right 双模式镜像），26px 不误吸（阈值精确）
- 回归：手机 13/13（含刚加载立即 tap、贴边吸满双模式、阈值对照）+ 桌面 6/6
- 版本戳 @95→@96；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web、Pyxis 仓库、华为云

## deploy@1.54.0
- 同 @96：手柄贴边吸满 + aiLoad 空闲延后

## @95（2026-12-18）AI 会话抽屉手机端满宽 + 拖拽手柄触摸链
- 手机（触摸 + ≤1024px，含横屏/iPad 竖屏）打开抽屉默认满宽（撑开手机宽度），手柄拖窄仅当次会话临时不落盘，关掉重开/横竖屏旋转自动恢复满宽
- 抽屉调宽手柄与 @94 同病（pointer 链真实手机不可用），重构为 touch 事件主链（手柄纯拖拽无 click 语义，touchstart 即 preventDefault 阻断页面滚动，move/end 挂 window），pointer 链仅服务鼠标
- 手柄触摸热区放大 10→26px（≤1024px 媒体查询，视觉竖条位置不变）；宽度下限钳到视口宽（320px 小屏不再溢出）；双击满宽↔480 仅桌面（手机双击易触发缩放）
- 桌面行为不变（默认 480/拖宽记忆/双击切换全过）；回归：手机 6/6 + 桌面 6/6 + 悬浮球核心 5/5
- 版本戳 @94→@95；四处回炉：reference.html 模板、deploy/web、Pyxis 仓库、华为云
- 收尾补漏：mentor.html 响应走 _html_bytes 而非 _serve_file，@94 的 no-cache 只覆盖静态资源——主页面长期无缓存头，手机浏览器复用旧页面导致「拖不动/点不开」时好时坏；全部 HTML 响应补 Cache-Control: no-store

## deploy@1.53.0
- 同 @95：抽屉手机满宽 + 手柄 touch 链；serve.py HTML 响应（mentor/login/admin/share）补 Cache-Control: no-store

## @94（2026-12-18）AI 悬浮球真实手机仍拖不动/点不开：touch 主链重构
- @93 的 pointer 链方案 Chromium 模拟下全绿、真实手机依旧失效（iOS Safari 无 setPointerCapture、微信 XWeb/鸿蒙 ArkWeb 旧内核行为异常，模拟器验证不出）
- 重构：触摸设备（ontouchstart/maxTouchPoints 检测）走 touch 事件主链——touchstart 不 preventDefault（passive:true，iOS 上 preventDefault 会阻断 click 合成导致点不开）；touchmove 总位移 <12px 不接管（tap 语义、click 可合成），越过 12px 才 preventDefault 接管手势阻滚动 + 球跟手；touchend/touchcancel 收尾；pointer 链仅收鼠标，touch/pointer 互斥不打架
- 桌面鼠标行为回归不变（点击/微动 7px/拖拽吸附吞 click/拖后点按/右键忽略全过）；触摸回归 10/10 + 桌面鼠标 6/6
- serve.py 静态响应补 Cache-Control: no-cache（手机 WebView 不再缓存旧页面）
- 版本戳 @93→@94；四处回炉：reference.html 模板、deploy/web、Pyxis 仓库、华为云

## deploy@1.52.0
- 同 @94：悬浮球 touch 主链重构；serve.py 静态响应补 Cache-Control: no-cache

## @93（2026-12-18）AI 悬浮球移动端拖不动/点不开：双阈值判定
- 点不开根因：跟手阈值 5px 过敏感，手机手指点按的自然微动（>5px）触发拖拽态 → fabJustDragged 吞掉 click，抽屉永远打不开；改双阈值——跟手 10px + 松手总位移 >=12px 才判定拖拽，微动视为点击
- 拖不动根因：iOS Safari 无 setPointerCapture，调用抛 TypeError 中断 preventDefault → 页面滚动接管手势；capture 包 try/catch + preventDefault 前置，pointermove/up/cancel 挂 window，pointerId 过滤多指
- 触摸真拖拽后浏览器不合成 click，fabJustDragged 残留会吞掉下一次点按——onDown 新交互开始时复位
- 无 PointerEvent 老浏览器（iOS 12-/旧 WebView）补 touch 回退（passive:false 阻滚动）；桌面鼠标行为不变
- 版本戳 @92→@93；四处回炉：reference.html 模板、deploy/web、Pyxis 仓库、华为云

## deploy@1.51.0
- 同 @93：悬浮球双阈值 + capture 容错 + touch 回退

## @92（2026-12-18）搜索按钮文字色跟随主题：修深色 accent 主题下文字背景不协调
- 问题：@90「搜索」按钮文字色写死 #0b1120 深色（按夜空金主题金底深字设计），paper 主题（accent 深蓝 #2563eb）下深字配深蓝底对比度极差，「文字和背景不协调」
- 修复：`.ai-search-go` 的 color 改 `var(--px-btn-fg, #101827)`，与 @84 主按钮 .btn 体系统一——深色 accent 主题（paper 蓝/mint 绿/bull-red 红）白字、亮色 accent 主题（夜空金/青/琥珀/橙）深字
- 版本戳 @91→@92；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.50.0
- 同 @92：搜索按钮文字色跟随主题按钮体系

## @91（2026-12-18）隔离区提示不再截断：折叠态 hint 改三行完整显示
- 问题：卡片折叠态 hint 走单行 nowrap + ellipsis，AI 隔离区的长提示被截成「点模型解读让已配…」，后半句关键信息（失败不阻塞、仅供参考）看不见
- 修复：`.card.folded .hint` 改 -webkit-line-clamp: 3（display:-webkit-box + -webkit-box-orient:vertical），折叠态最多显示三行——隔离区长提示全文可见，短提示卡片（持仓等）只占实际行数不受影响
- 页脚版本戳补升 @88→@91（此前 meta 升了 foot-ver 漏升）
- 版本戳 @90→@91；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.49.0
- 同 @91：隔离区提示不再截断（折叠态 hint 三行完整显示）

## @90（2026-12-18）搜索条交互重构：放大镜变显隐开关 + 滑出动画 + 独立搜索按钮
- 放大镜改为纯显隐切换（开→关、关→开），不再承担搜索职责；点击「搜索」按钮才执行搜索并定位第一条命中（scrollIntoView 居中）；Enter 保留：从第一条命中起逐条往下切换（原有上下翻页按钮不动）
- 显隐从 hidden 属性改为 `.open` 类 + max-height/padding/border-bottom-width 过渡动画（0.3s 缓出，向下弹出/向上收起）；收尾判断四处（关抽屉/开历史弹框/Esc/切会话）同步改 `.open` 类判断；@89 的 `[hidden]` 规则保留作兑底
- 搜索条最右新增金色「搜索」按钮（aiSearchGo，与 ▲▼ 同高 26px，hover 提亮）
- 版本戳 @89→@90；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.48.0
- 同 @90：搜索条交互重构（显隐开关 + 动画 + 搜索按钮）

## @89（2026-12-18）搜索条不再常驻：修 hidden 属性被 display:flex 覆盖
- 问题：搜索条从页面加载起就一直显示（「一打开会话消息，这个搜索操作就一直在那」）——`.ai-searchbar` 的 `display:flex` 作者样式压过浏览器默认 `[hidden]{display:none}`，`hidden` 属性彻底失效
- 修复：补 `.ai-searchbar[hidden]{display:none !important}` 显式规则；aiCloseSearch 关闭即复位（清空关键词/日期/角色残留输入），下次打开搜索条是干净的
- 版本戳 @88→@89；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.47.0
- 同 @89：搜索条 hidden 失效修复（display:flex 覆盖 + 关闭即复位）

## @88（2026-12-18）消息搜索打开不再空列表：搜索条与过滤态解耦
- 问题：点击标题旁放大镜后消息列表直接变「找到 0 条」——aiOpenSearch 打开时就把 aiState.search 设成空查询对象，渲染进入过滤分支、空 hits 跳过全部消息
- 修复：打开搜索条只展开工具栏、不进过滤态，当前会话消息列表保持全量可浏览；只有输入关键词/日期/角色筛选后（条件非空）才进入过滤态；条件清空（三者全空）自动恢复全量
- 收尾判断同步：关抽屉/开历史弹框/Esc 收起搜索条的判断从「搜索态存在」改为「搜索条开着（hidden=false）或搜索态存在」——搜索条开着但未过滤时也能被正确收起
- 版本戳 @87→@88；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.46.0
- 同 @88：消息搜索打开不空列表（搜索条与过滤态解耦）

## @87（2026-12-18）会话历史独立弹框 + 搜索条下拉箭头间距优化
- 会话历史弹框化：Header 时钟图标不再展开抽屉内下拉面板，改为弹出独立弹框（dialog 体系：左侧金边、✕ 按钮、点遮罩/Esc 关闭）——列表展示会话（标题/日期文案/消息数/当前高亮/悬停删除），支持按名字搜索（「搜索会话名字…」）+ 按时间搜索（日期框 12-16/昨天/今天，与关键词 AND 组合）；滚动到底自动加载更早会话、多批后可收起，无匹配时一键转入会话内消息搜索
- 搜索条吸顶：弹框内搜索条 position: sticky 置顶不随列表滚动；打开弹框自动聚焦名字输入框
- 互斥关系保留：开历史弹框收消息搜索条、开消息搜索条收历史弹框；关抽屉/切会话/新建会话同步关弹框
- 「全部」下拉箭头修复：原生 select 箭头在窄选项（两字）下贴死右边缘——改 appearance:none + 自绘 SVG 箭头（距右 9px）+ 右内边距 8→26px + min-width 78px 防挤压
- 版本戳 @86→@87；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.45.0
- 同 @87：会话历史独立弹框（名字+日期搜索）+ 搜索条下拉箭头间距优化

## @86（2026-12-18）机器人动画好玩化：眯眼成线段，不再忽闪忽现
- 问题：@85 的眨眼 scaleY(.3) 在小尺寸图标里实际效果是「圆点压成几乎看不见的细点」——用户看到的是眼睛忽闪忽现（一会儿消失一会儿出现），仍然吓人
- 眯眼成线段：aiEyeLine 闭眼帧改 `scale(1.5, .28)`——圆点横向拉宽 1.5 倍变成一条**可见横线段**（拉宽补偿高度压缩的可见性），不再是压扁消失；周期放缓 4.6s→8.4s，右眼独立 15.2s + 相位漂移 4.7s（挤眼时刻不断漂移，偶发 wink）
- 嘴加偶发咧嘴笑：aiSmile 12s 周期内 61.5%~66% 短暂 scale(1.25,1.12)——开心咧嘴一下，其余时间轻抿；不再是单调呼吸
- 新增双耳扇动：左右耳（相邻 bubble path）周期性小幅度扇动（左耳 5.6s/-14°、右耳 7.3s+delay 2.8s/+12°，transform-origin 在耳根）像小动物抖耳朵；选择器严格限定机器人容器内 svg，消息气泡 div 零误伤
- 保留 @85：歪头 7.5s、天线球脉冲、天线杆轻摆、火花闪烁、悬停加速；talking 态不变（嘴开合 .55s、眼睁圆 1.08）
- reduced-motion 补全：双耳扇动同步禁用
- 版本戳 @85→@86；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.44.0
- 同 @86：眯眼成线段 + 咧嘴笑 + 双耳扇动（机器人动画好玩化）

## @85（2026-12-17）机器人图标动画自然化：不吓人、不聒噪、有小表情
- 问题：@81 的组合动画太"机械"——眨眼 scaleY(.15) 眼睛几乎消失再弹出（吓人）、非说话态嘴 8s 持续张合像一直在说话（聒噪）、只有眼嘴动没有表情变化
- 眨眼自然化：aiBlink 幅度 .15→.3（只眯不消失）、周期放缓到 4.6s；右眼独立动画 10.5s + 相位错开 2.2s——两眼光闭不同步，偶发错峰 = 挤眼（wink）
- 嘴静音化：非说话态 aiSmile 8s→12s、幅度 .8→.92（极轻微抿动，不再像一直说话）
- 新增 aiHeadTilt 缓速歪头 7.5s（±2.5°）：只加悬浮球/抽屉头像/空态大图（三处错开相位，各自一个不重复）；消息头像不歪（同屏多个同频会怪异）；悬浮球悬停歪头加速（2.6s 俏皮）
- 说话态（流式输出）自然化：嘴开合 .38s→.55s 幅度 .5、眼睛睁圆不停眨（transform 1.08）、天线球 .7s
- reduced-motion 补全：歪头/眨眼/嘴抿动全部禁用
- 版本戳 @84→@85；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.43.0
- 同 @85：机器人动画自然化（眨眼不消失/错峰挤眼/嘴几乎不动/缓速歪头/说话态放缓）

## @84（2026-12-17）按钮配色主题化修复 + 弹框底部按钮体系统一
- 问题：.btn 文字色写死 #101827 只适配金色系主题，paper（深蓝）/bull-red（红）/mint（绿）主题下深底深字糊成一团（历史中心/试算/各弹框主操作全中招）；按钮阴影也写死金色光晕，深色主题下不搭
- 修复：七套主题各配 --px-btn-fg（亮色 accent 深字 / 深色 accent 白字）与 --px-btn-shadow（阴影随主题色）两个变量，.btn/.btn:hover 改用变量——全站实底按钮七主题对比度自动正确（paper 蓝底白字、night-gold 金底深字等）
- 弹框底部按钮体系统一：.dlg-btns 内主/次按钮统一 min-width 92px + padding 8px 22px（取消/确定等宽整齐）；ghost 按钮 hover 加主题浅色底（--px-metric-bg）替代黑影，反馈更明确
- 语义修正：试算弹框「知道了」、风控中心「知道了」由实底改 ghost——收尾性按钮不再与主操作抢视觉焦点（与历史中心「关闭」一致）
- 版本戳 @82→@84（@83 纯服务端无页面版本）；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.42.0
- 同 @84：按钮前景色/阴影主题化 + 弹框底部按钮统一尺寸 + ghost hover 浅底 + 试算/风控「知道了」改 ghost

## @83（2026-12-17）模型解读「数据喂全」：喂行情/估值/档位/风控，审查不再说空话
- 背景：@82 的解读 prompt 只喂规则信号/持仓/组合快照/数据健康，system 却要求「结合近期单边走势」审查——走势数据根本没喂，模型只能空谈
- serve.py _build_review_prompt 补喂四段（数据全部现成于 signals.json，零新增拉取）：【行情快照】quotes 现价+涨跌（名称从 factors/levels 映射，无名标的兑底）、【因子估值】factors.items 等级/评分/PE·PB 及其自身历史分位/股息率、【网格档位】levels 现价/第几档/买价卖价、【风控闸门】risk_gate 市场状态与 blocked/observe 计数；各段无数据时兑底占位不崩溃
- system 措辞对齐：第二件事「结合近期单边走势」改为「结合行情快照的现价涨跌、因子估值分位、网格档位与持仓集中度」——prompt 里说的与喂的数据一一对应
- 纯服务端增强：页面 HTML 无改动、版本戳保持 @82、无四处回炉；已同步 ~/MyWork/mentor 实例脚本并重启两侧服务

## deploy@1.41.0
- 同 @83：ai_review.py 同步数据喂全（行情快照/网格档位/风控闸门三段，从 signal_file 同目录 signals.json 自动读入，有数据才拼段；读不到时老路径兑底）；部署版无因子卡故不喂估值段，system 措辞同步对齐

## @82（2026-12-17）隔离区「模型解读」：不用 Agent 也能让大模型生成解读
- 本地版打通大模型解读通道：serve.py 新增 POST /api/ai-review——读 signals.json/holdings.json 落盘数据拼审查附注输入（规则信号/持仓/组合快照/数据健康），复用 AI 会话配置的模型（auto 逐个降级），生成后只写 signals.json 的 ai_review 隔离字段（四道防线与部署版 ai_review.py 同源：只输出自然语言、不碰规则数据、失败不阻塞、带时间戳）
- 隔离区卡片加「✨ 模型解读」按钮：一键生成写入隔离区，生成中/失败均有态提示；部署版（CLOUD）自动隐藏（走 ai_review.py）
- 配置弹框「资金」页加「刷新信号后自动生成」拨动开关（config.ai_review_auto，默认关）：开启后每次刷新链跑完，服务端在刷新线程内自动生成解读（页面重载前已就绪），失败只附在刷新结果提示里不阻塞
- 版本戳 @81→@82；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.40.0
- 同 @82：部署版同步隔离区卡片按钮 UI（按钮自动隐藏，解读仍走 ai_review.py 四道防线）

## @81（2026-12-17）机器人图标组合动画：天线/眼睛/嘴一起动起来
- 四处机器人图标（悬浮球/抽屉头像/消息头像/空态大图）同步加部件动画：天线球信号脉冲、天线杆轻摆、眼睛周期眨眼、嘴微笑呼吸、火花旋转闪烁（transform-box: fill-box 以 SVG 自身坐标缩放，17px~46px 各尺寸自适应）
- 流式输出中 body 切 ai-talking「说话」态：嘴快速开合 + 眼睛睁圆 + 天线球加速（aiSetTalking 在流式开始/复位两处挂接）
- 悬浮球悬停时天线球更活泼；prefers-reduced-motion 全禁用
- 版本戳 @80→@81；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.39.0
- 同 @81：机器人图标组合动画（天线/眼睛/嘴/火花 + 说话态）

## @80（2026-12-17）会话历史面板可扩展性 + 关键词/日期双框搜索（类似消息搜索）
- 可扩展性：历史面板滚动到底自动加载下一批（不再反复点按钮）；展开多批后顶部出现「↑ 收起会话（只显示最近 20 条）」一键复位；「加载更早」按钮保留兑底；列表改为按 createdAt 倒序渲染（不依赖数据插入顺序，会话多时顺序更稳）
- 搜索升级：搜索条改双框（关键词 + 日期），与消息搜索条同风格（卡片底+描边+同高 26px）；日期框复用 aiParseDate 支持 今天/昨天/N天前/MM-DD/YYYY-MM-DD/M月D日，与关键词 AND 组合精确匹配会话创建日（忽略年份）；关键词框保留旧行为（标题+日期文案+消息内容）
- 清除按钮一键清两框；空态「🔍 在会话内消息中查找」引导保留
- 顺手修：页脚 foot-ver 版本号长期停留 @67 未随版本戳递增，本次同步为 @80（meta 与页脚两处一致）
- 版本戳 @79→@80；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.38.0
- 同 @80：历史面板滚动自动加载/可收起 + 关键词+日期双框搜索

## @79（2026-12-17）搜索条控件视觉统一：下拉/翻页/关闭同风格
- 问题：角色下拉有卡片底+描边而 ▲▼✕ 完全扁平、高度不齐（下拉略高）、间距挤、下拉 focus 时系统蓝 outline 与主题金色割裂
- 优化：下拉与 ▲▼✕ 统一「卡片底 + 1px 描边 + 同高 26px + 8px 圆角」，下拉去掉系统蓝 focus 框改金色描边；▲▼ 成组（.ai-search-nav 紧凑 3px 间距）与关闭按钮拉开 6px 容器间距，翻页/关闭悬停金色高亮
- 版本戳 @78→@79；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.37.0
- 同 @79：搜索条下拉/翻页/关闭控件视觉统一（同底同高同描边）

## @78（2026-12-17）消息操作按钮图标化：能用图标就不用文字
- 消息 meta 行操作按钮（复制/重新生成/重新发送/分享/删除）文字全部换 16px 内联 SVG 图标（stroke currentColor 随主题色），悬停 title 提示（复制/重新生成/重新发送/分享/删除）
- 按钮功能不变（data-* 属性 + 事件委托照旧），统一尺寸 22×20px 图标钮，窄屏 meta 行 flex-wrap 自动换行不受影响
- 顺手补：复制失败不再静默（剪贴板未授权时 toast「复制失败」提示，原静默无反馈）
- 代码块头部复制按钮保留文字（不属于消息操作栏）
- 版本戳 @77→@78；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.36.0
- 同 @78：消息操作按钮图标化（复制/重新生成/重新发送/分享/删除）

## @77（2026-12-17）消息搜索支持日期筛选 + 微信式日期分隔线（一处数据补齐三处受益）
- 数据层：消息补 `d`（MM-DD）字段——新消息发送时自带；旧消息按「会话 createdAt 日期起步 + 时分倒退 = 跨午夜日期+1」推断补齐（aiEnsureMsgDates，仿 aiEnsureMsgIds 兼容模式，不迁移旧数据文件）
- 渲染层：消息列表微信式日期分隔线（今天/昨天/MM-DD/跨年标注年份），正常态与搜索态都渲染
- 搜索层：搜索条加日期输入框（支持 今天/昨天/N天前/MM-DD/YYYY-MM-DD/M月D日），与关键词、角色筛选 AND 组合；计数行显示解析后日期（如「找到 3 条 · 12-16」）
- 关键词高亮：排除日期分隔线文字（不误标「今天」等标签）
- 版本戳 @76→@77；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.35.0
- 同 @77：消息日期补齐 + 日期分隔线 + 搜索条日期筛选

## @76（2026-12-17）会话搜索体验修复：两个搜索框互斥 + 历史空态引导（修复「搜索没反应」）
- 现象：会话历史面板搜索框与消息搜索条可同时打开，输入落进历史框（如 333 无匹配 → 仅历史列表空态）而消息列表纹丝不动，用户误以为消息搜索坏了
- 修复：两个搜索框互斥——打开消息搜索条自动收起历史面板，展开历史面板自动收起消息搜索条，输入永远不会落错框
- 历史搜索无匹配空态加引导按钮「🔍 在会话内消息中查找」：点击关闭历史面板、打开消息搜索条并带原关键词直接搜索（顺带演示两个搜索的层级）
- 关抽屉自动退出消息搜索态（防下次打开残留搜索条）
- 版本戳 @75→@76；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.34.0
- 同 @76：两个搜索框互斥 + 历史空态引导按钮 + 关抽屉退搜索态

## @75（2026-12-17）dock「历史」升级为历史中心：聚合回测/信号/试算三类历史（修复 404）
- 修复：dock「历史」原直跳 outputs/backtest_report.html?hist=1，从未跑过回测的实例（如发射台副本）文件不存在直接 404 → 改为打开页面内「历史中心」聚合弹窗（不依赖报告文件存在）
- 历史中心三分区：回测历史（时间/区间/收益，点击直达对应报告，空态「去跑一次回测」）；信号历史（留档清单，点击开信号复盘，空态「去刷新信号」）；试算快照（时间/标的/买入价，点击开试算器，空态「去试算」）；底部「AI 会话历史在抽屉内管理」跳转指引
- 数据源缺失静默降级为空态；三类数据并行拉取（outputs/backtest-history.json、outputs/history.json、data/simulations.json）
- 版本戳 @74→@75；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.33.0
- 同 @75：dock「历史」改历史中心聚合弹窗（回测/信号/试算三分区 + 空态引导）

## @74（2026-12-17）AI 机器人头图标五官重排 + 放大（修复小尺寸糊团）
- 眼嘴间距拉开：眼睛上移外移缩小（r1.4→1.3）、嘴下移缩窄变浅（宽 7.1→5.3、深 4.1→2.9），眼嘴间隙 0.4→1.9（近 5 倍），小尺寸下不再糊成一团黑块
- 悬浮球图标放大：桌面 26→30px、移动端 22→24px；四处同款同步（悬浮球/抽屉头像/消息头像 AI_AVA_BOT/空态大图）
- 版本戳 @73→@74；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.32.0
- 同 @74：AI 机器人头五官重排（眼嘴间隙 0.4→1.9）+ 悬浮球图标放大

## @73（2026-12-17）方案分段条宽度自适应：完整展示不截断，自建方案不常驻
- 分段条只展示四套内置方案 + 当前生效的自建方案（自建不常驻：其余自建方案收纳进头部「⋯」下拉、方案匣管理）；下拉只列未在条上的自建方案，空态提示「内置方案已完整展示在分段条上」
- 宽度自适应放宽：桌面 max-width min(46vw,340px) → min(52vw,520px)、移动端 min(66vw,300px) → min(78vw,400px)，内置方案胶囊完整显示不再截断（原 340px 裁掉「进取积极」尾部）
- fitPresetSeg has-more 条件扩展：轨道溢出或存在未在条上的自建方案时「⋯」出现
- 版本戳 @72→@73；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor（旧结构漂移，从模板整体重建并保留原 mentor-id）、deploy/web

## deploy@1.31.0
- 同 @73：分段条宽度自适应 + 自建方案不常驻（内置 + 当前生效自建在条上，其余收纳「⋯」下拉）

## @72（2026-12-17）系统预置方案参数锁定：不可修改不可删除，自建方案不受限
- 四套内置方案（default/新手稳健/均衡成长/进取积极）锁定：选中时「编辑选中方案」「删除选中方案」按钮置灰 + 悬停提示；openPresetDlg edit 与 presetDel 双重拦截（toast 提示「可另存当前为方案建副本后再改」）；切换/另存副本不受限
- 另存时新名与内置方案同名阻止（防自建方案冒名覆盖内置）；原「仅 default 不可删」扩为四套内置全锁
- 版本戳 @71→@72；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.30.0
- 同 @72：系统预置方案参数锁定（编辑/删除双重拦截 + 按钮置灰 + 另存防同名覆盖）

## @71（2026-12-17）AI 会话抽屉打开时锁主页面滚动（修复滚动穿透）
- 修复「抽屉打开时滚轮还在滚主页面内容」：aiOpenDrawer 锁 body 滚动（overflow hidden，与三区弹框 openMask 同模式），aiCloseDrawer 恢复；鼠标在抽屉消息区滚轮只滚动消息
- .ai-msgs 加 overscroll-behavior: contain：消息区滚到顶/底不再把滚动链传导给主页面
- 版本戳 @70→@71；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.29.0
- 同 @71：抽屉打开锁主页面滚动 + 消息区 overscroll-behavior: contain

## @70（2026-12-17）会话内消息搜索 + 下拉分页（IM 式查找）
- 会话内搜索（标题栏 🔍 按钮开出搜索条）：按关键词过滤消息（命中词 <mark> 高亮，含代码块内文本）、角色筛选（全部/仅我/仅 AI）、▲▼ 循环跳转（Enter=下一条、Esc 关闭搜索），顶部计数「找到 N 条 · 第 x/N」；发送消息/切换会话自动退出搜索态
- 消息分页加载：默认只渲染最近 50 条，顶部「↑ 加载更早消息（还有 N 条）」按钮或上滚到顶自动加载下一批（渲染后滚动位置不跳动）；消息仅存时分无日期，按日期查找走会话列表搜索
- 版本戳 @69→@70；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.28.0
- 同 @70：会话内消息搜索（关键词高亮 + 角色筛选 + 跳转）+ 消息分页加载（每批 50 条上滚自动加载）

## @69（2026-12-17）AI 图标两处小瑕疵修复
- 浅色主题（mint/paper）下 AI 空态大图描边 0.6px → 1px：白泡压白卡底轮廓更稳
- terminal 换肤坞色板 #10b981（绿）对齐实际 accent #ffb000（金黄）：色板标注与实际主题色一致
- 版本戳 @68→@69；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.27.0
- 同 @69：浅色空态描边加粗 + terminal 色板对齐实际色值

## @68（2026-12-17）dock 新增「历史」按钮：一键直达回测历史
- 回答「看历史还得先点回测吗」：dock 栏「回测」旁新增独立「📜 历史」按钮——点击直开 outputs/backtest_report.html?hist=1（不触发回测）；报告页支持 ?hist=1 自动展开右上角历史下拉（不传参行为不变，徽章仍可手动点开；file:// 双击无服务时自动隐藏）
- 报告模板历史下拉重构 openBtHist()：deploy/core/backtest.py 与 Pyxis 计算核心 pyxis/backtest.py 同步；本机现有报告 outputs/backtest_report.html 已 patch（下次回测自然覆盖新模板）
- 版本戳 @67→@68；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## deploy@1.26.0
- 同 @68：dock「历史」按钮 + backtest.py 报告模板 ?hist=1 自动展开历史下拉

## @67（2026-12-17）方案匣：另存列出完整参数清单 + 编辑存量方案
- 回答「另存时详细列出这些参数吗」：新方案编辑弹窗——「另存当前为方案」不再只输名字，弹窗内完整列出当前参数的 21 项参数清单（资金/网格 8 项/风控 3 项/转债 10 项）+ 标的池（每行 代码|名称|类型|单档金额），可先微调再保存；保存只写方案匣（data/presets.json），不影响当前生效参数
- 回答「怎么修改存量方案里的参数」：方案匣新增「编辑选中方案」按钮——同一弹窗预填选中方案参数，改完写回该方案；改名保存 = 另存为新方案（旧键删除）；保存同样不碰 config.json
- 版本戳 @66→@67；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## @66（2026-12-17）AI 会话：新会话按钮入头部图标行 + 空会话欢迎语精简
- 「+ 新会话」从历史面板顶部大按钮改为头部图标行常驻「+」按钮（排在历史图标左侧）：不再需要先展开历史才能新建，一行五图标（+ 新会话/历史/模型管理/清空/关闭）；历史面板内原有大按钮移除（搜索框保留），「＋ 添加模型」大按钮不受影响
- 空会话欢迎语精简：删除「回复内容支持代码、公式、表格、图表等专业排版」一句，保留「你好，我是谋定助手 / 可以问我持仓风险、信号解读、情景试算、网格策略等问题」
- 版本戳 @65→@66；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## @65（2026-12-17）部署版安全防御增强：登录攻击检测 / 防御 / 审计可见化
- 攻击检测：24h 失败登录聚合（来源 IP 排行）+ 保护模式（全站 24h 失败 ≥30 次 → 登录页强警示 + 管理页徽章，只警示不锁人）；防爆破锁改 per-IP 分桶（单 IP 连续 5 次失败锁该 IP，指数退避 10 分钟起倍增、24 小时封顶，谁撞锁谁、不误伤主人；30 分钟无新失败自动清零）
- 防御：主密码正确优先放行并清锁（锁定期主人照常进）；拼图验证码失败单独记审计、不计防爆破次数；管理页「安全态势」区块可一键解锁任意 IP
- 记录与可见：登录历史保留 50→200 条并带失败原因（密码错/拼图未过）；admin 登录后顶部 sec-banner 横幅提醒「24h 有 N 次失败登录」可关闭；被锁 IP 在管理页必现（含无失败记录者）
- 版本戳 @64→@65；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## @64（2026-12-17）手机端标题栏恢复吸顶 + 下滑滑出/上滑呼出
- 修复「窄屏下标题栏跟着页面滚走」：@media 640px 内旧规则 .hero { position: static } + hd-hide 免疫系早期决策（压缩留白给内容），现恢复 sticky 吸顶，与锦囊/星港发射台手机端行为对齐
- 留白隐患修复：hero 手机端三行较高，原固定 80px 隐藏阈值下 sticky+transform 移走时文档流未滚完会留空白 → hide 阈值动态化（Math.max(80, hero 高度+24)，仅当 hero 完全滚出视口才允许滑出）
- 版本戳 @63→@64；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## @63（2026-12-17）AI 会话图标重绘为机器人头（全场景替换）
- 旧「气泡星」图标不够贴切 AI 机器人主题，重绘为几何风机器人头：圆角头部 + 双耳（白泡底）、天线杆 + 顶端圆点、双眼 + 微笑嘴（深色面），右上天线旁保留白 spark 智能感装饰
- 四处全量替换：右下角悬浮球（ai-fab）、会话抽屉头部头像（ai-hd-avatar）、bot 消息头像（AI_AVA_BOT）、空态大图（ai-empty）；双色反转机制与 CSS 类名不变，浅色主题（mint/paper）反转配色照旧生效
- 版本戳 @62→@63；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## @62（2026-12-17）信号卡边距加大 + hover 阴影不再被邻卡遮挡
- 修复「卡片内上下边距太小、hover 上浮时被遮挡」：① 信号卡内边距 12px 14px → 14px 16px，内容与上下边距留白更多不再贴边；② hover 上浮时阴影被相邻卡片背景盖住（同层叠上下方卡片后绘制）——hover 态加 z-index:2，阴影完整浮于邻卡之上
- 版本戳 @61→@62；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## @61（2026-12-17）换肤色板点页面其它区域自动关闭
- 修复「点开换肤色板后点页面其它区域不关闭」：旧逻辑只收起坞（按钮缩回图标），色板是独立 fixed 层不受影响，残留悬浮在页面上直到再点换肤按钮
- 双路径修复：① closeDock 收起坞时一并关色板（光标移出坞+色板区域 350ms 后整体收起，不再残留）；② 新增 document click 兜底——色板打开时点击页面其它区域立即关闭（点在色板内连续换肤、点在坞按钮上由 skinBtn 自己 toggle 均不误关）
- 版本戳 @59→@61（用户活跃实例 @58 同步升级）；四处回炉：reference.html 模板、本机 ~/mentor、发射台实例 ~/MyWork/mentor、deploy/web

## @60（2026-12-17）回测报告历史归档 + 报告页 UI 对齐主看板（历史下拉/锚点导航/徽章行）
- 回答「回测报告有历史吗」：之前没有——每次回测覆盖 outputs/backtest_report.html，旧报告不保留。本次新增：回测成功后自动把报告快照滚动存档 outputs/backtest-history/（留 20 份）+ outputs/backtest-history.json 清单（条目 file/at/range/ret，区间与总收益从回测 stdout 解析，解析不到留空）；报告页右上角「📜 历史」徽章下拉列出全部历史（时间/区间/收益，点击打开对应快照），拉不到清单（如 file:// 双击）自动隐藏；管理页（部署版）新增「回测历史」区块可打开/删除单份快照（文件名白名单校验防穿越，仅 admin）
- 回答「其它数据操作需要历史吗」：已有机制——PUT 写回前旧档自动滚动备份到 backup/（每文件留 3 份，不对 HTTP 暴露）+ 刷新成功后信号归档 outputs/history/（20 份）；本次在管理页新增「数据备份」区块让备份可见（此前只能去文件系统翻 backup/ 目录）
- 报告页 UI 对齐主看板视觉语言：hero 下加徽章行（生成时间「生成 MM-DD HH:MM」+「展开全部 ▸/收起全部 ▾」+「📜 历史」）+ 锚点导航（① 最大回撤…⑥ 周期统计 6 胶囊按钮，点击平滑滚动 + 高亮当前）；卡片入场 stagger（animationend 后交还 hover）+ 表格隔行斑马纹
- 修复 echarts canvas 撑宽 grid 列导致移动端横向溢出：.grid > .card 加 min-width:0，视口收缩后卡片正常回缩（Playwright 验证 1280→375 切换后无溢出）
- 引擎模板 meta 新增 generated_at 时间戳（双真相源：本机 Pyxis/pyxis/backtest.py 与部署版 deploy/core/backtest.py 同步；本地版 serve.py 与部署版 serve.py 同步归档逻辑）；Playwright 自证：本机报告 12 项全过（生成时间/锚点 6 钮+滚动高亮/展开收起全部/斑马纹/入场 stagger/历史下拉弹出+条目+点外关闭/快照可访问/375px 无溢出/零 pageerror）+ 部署模板渲染 9 项全过（历史按钮无清单时隐藏）

## @59（2026-12-17）方案分段条放宽 + 多方案溢出收纳（⋯ 下拉）
- 轨道放宽 min(56vw,260px)→min(46vw,340px)：4 内置方案（default/新手稳健/均衡成长/进取积极）完整显示，不再裁掉「进取积极」尾部（原 286px 内容挤在 260px 轨道里，最后一个方案被截断且无滚动提示）
- 多方案溢出收纳：方案多出轨道时右端出现 ⋯ 按钮 + 渐隐遮罩（提示后面还有）——点开 fixed 下拉列出全部方案（当前项高亮、超长名 ellipsis、多方案可滚动），点击切换；点外部/Esc/滚动关闭；打开后 250ms 内忽略迟到的滚动事件（scroll 派发晚于 click 一帧，防刚打开就被关）
- 切换后选中按钮自动滚入可视区（fitPresetSeg 在渲染/resize 时校正）；轨道横向滚动时滑动指示器实时同步（原滚动后指示器定在原地错位）
- 版本戳 @58→@59；Playwright 自证 23 项全过（4 方案完整/7 方案 ⋯ 出现/下拉列出全部+高亮/点当前项关闭/Esc+外部点击关闭/选中滚回/指示器同步/375px 移动端下拉屏内/零 pageerror）+ 截图确认；部署回炉（deploy/web + 本机实例）

## @58（2026-12-17）AI 图标重设计 + 拖拽手柄放大 + 标题栏窄屏收紧
- AI 图标（气泡星）重设计：旧版带尾巴小星在淡金/淡青主题白气泡内几乎不可见（星依赖 accent-2 色）→ 无尾居中气泡 + 曲线大星 + 左上小星（fab/空态另有小 spark），星固定深色 #0a0d12 不再随主题变淡；气泡加细描边（fab 深描边/头像白描边），浅 accent 底上轮廓依然清晰；头像/bot 消息头像黑泡白星，mint/paper 浅色主题反转白泡黑星（小星一并反转）
- ai-send 发送箭头色修正：@53 反转过宽，mint 深绿底黑箭头对比 6.5 vs 白 3.2 改回黑，仅 paper 深蓝底保留白箭头
- 拖拽手柄精致化：默认 12×34 小把手（三竖线细抓纹、半透明低调不抢内容），hover 放大 20×52（抓纹加长、accent 高亮 + 光环保留），尺寸/抓纹平滑过渡，拖拽中 accent 底
- 标题栏手机端收紧（@media 640）：logo+标题强制同行（titles flex-basis 0 解除 nowrap 副标题撑宽的 min-content）、状态徽章+方案条整行横滑不换行、锚点导航整行横滑 + 生成时间/展开全部另起行右对齐；320px 下标题栏 251→201px，375/480/640 均 ≤201
- 版本戳 @57→@58；Playwright 自证 48 项全过（fab 白泡深星 7 主题/ai-send 7 主题色/头像反转/手柄 12→20px hover 52px/真实拖拽改宽/640-320 无横向溢出+标题栏高≤220+状态栏横滑/锚点跳转/dock/配置弹框/分段切换/7 主题零 pageerror）+ 悬浮球 7 主题、头像、手柄 hover、窄屏标题栏截图确认；部署四处回炉

## @57（2026-12-17）换肤坞悬停区改整坞矩形判定：框内必展开、出框才收起
- 修复光标停在按钮间隙/坞边缘时坞偶发收起：旧判定绑定在每个按钮的 mouseenter/mouseleave，按钮间 8px 缝隙与坞边缘空白不触发事件，光标停在缝隙超过 350ms 即收起
- 按用户建议改为整坞矩形判定：document mousemove 坐标检测（坞容器仍 pointer-events:none 不遮底层内容）——光标只要在坞外层小方框内（含缝隙/边缘）就展开并保持，出框 350ms 才收起；入框停留 180ms 才展开（扫过零闪动保留）
- 色板打开时并入判定区（+16px 容差）：光标从换肤按钮移向色板不会把坞收起；触屏 tap 展开兜底保留
- 版本戳 @56→@57；Playwright 自证 16 项全过（缝隙停留 1.3s 不收起/边缘停留不收起/框内上下扫全程保持/快速扫过不展开/出框收起/展开态标签区保持/色板场景不误收/换主题/零 pageerror）；部署四处回炉

## @56（2026-12-17）部署版消息分享：选中会话消息生成匿名只读链接
- 新功能（仅部署版）：AI 会话中每条消息操作栏加「分享」按钮（仅 admin 可见，访客只读不显示）——点击后服务端从会话存档取该条消息生成快照，弹框展示链接供复制；任何人（无需登录）打开 `/share/{id}` 只能看这一条消息的只读快照，无任何交互
- 分享页为独立完整 HTML：夜主题深色卡片（同谋定视觉）+ 轻量 Markdown 渲染（全转义防 XSS → ``` 围栏代码块进 pre/code → 行内 `code` → 段落换行），无外部资源依赖、robots noindex；链接不存在或已撤销显示 404 页
- 管理页新增「分享链接」区块：列出全部分享（链接/会话标题/角色/创建时间）+ 一键撤销（撤销即删快照文件，链接立即 404）；分享快照存 outputs/share/{id}.json（运行时产物，不随包分发，打包纪律无冲突）
- 安全设计：正文以服务端存档为准（不信任前端提交内容）；id 白名单正则防路径穿越；内容/标题/模型名均截断上限；创建与撤销仅 admin（guest 403）
- 版本戳 @55→@56；Playwright 自证 26 项全过（滑块登录/创建分享/匿名可看/代码块与行内 code 渲染/XSS 转义/坏 id 404/匿名创建被拒/撤销后 404/管理页清单/UI 分享按钮与弹框/零 pageerror）+ 分享页与弹框截图确认；部署四处回炉

## @55（2026-12-17）AI 会话头部模型状态文字不再截断
- 修复「1 个模型排队，自动降级」被省略号掐断：三层原因——①状态文字硬限 max-width 110px（文案约 124px 必截断）；②标题+模型行容器（div）未设 flex 占位，抽屉内 60px+ 富余空间闲置；③窄抽屉下 select 固定宽把状态文字挤成零宽
- 修复：标题+模型行容器加 .ai-hd-body（flex:1 占满剩余空间）；状态文字改弹性占满 + white-space normal 换行不截断（信息完整优先，弃 ellipsis）；模型行 flex-wrap——窄抽屉（340px）下状态文字换到第二行占满整行，不被 select 挤压
- 效果：480 宽抽屉单行完整显示；340 窄抽屉两行完整显示；版本戳 @54→@55；Playwright 自证 6 项全过（版本戳/480 完整无截断/文案含「自动降级」尾部/容器占满剩余/340 换行完整/零 pageerror）+ 抽屉截图确认；部署四处回炉

## @54（2026-12-17）标题栏 logo 贴最左（同锦囊）+ 方案选中态配色 + 本地回测修复
- 标题栏布局：hero-in 去居中改通栏——logo+品牌+副标题贴标题栏最左（同锦囊 hd-row），状态徽章（市场/信号/风控）+ 方案分段条靠右（margin-left:auto）；第二行锚点导航居中（max-width 1240=1280-两侧 20）与下方卡片左缘对齐，生成时间/展开全部徽章靠右不变
- 方案分段条选中态：深渐变滑块 + 硬编码深字 #0b1120 改为浅 accent 底（16%）+ 细描边（45%）+ accent-2 深字（同 .anchor-btn.on 语言），任意主题下文字与背景协调（night 金字浅金底 / tech-blue 青字浅青底）；hover 不抢 on 态文字色
- 本地回测修复（三处）：① 本机 ~/mentor/user-config.md 缺失 → serve.py 读不到 CORE_HOME，回测/刷新一律 501，已按技能包模板落盘（CORE_HOME 指向 Pyxis 计算核心仓库）；② serve.py 用服务自身解释器跑引擎缺 pandas → 加 _CORE_PY 探测：CORE_HOME/.venv/bin/python3 优先（引擎依赖装在核心仓库 venv 内），回测与刷新链均改用；③ ~/mentor/scripts/refresh.py 缺失（刷新链报「scripts/refresh.py 缺失」）→ 从技能包同步拷贝；修复后 POST api/backtest 实测 202 → 后台跑完 ok:true，报告落 outputs/backtest_report.html
- 版本戳 @53→@54；Playwright 自证 10 项全过（版本戳/logo 贴最左 x≈24/品牌紧随 logo/徽章贴右/锚点导航与卡片左缘零偏差/选中文字非硬编码黑/指示器浅底+描边/tech-blue 选中态深字/零 pageerror）+ night/tech-blue 双主题整屏截图确认；部署四处回炉（deploy/web 与 Pyxis 保持占位 ID，MyWork 85f4ed0f 与 ~/mentor b979281f 各自注入实例 ID）

## @53（2026-12-17）浅色主题深底图标反转 + 用户消息复制
- 修复浅色主题（mint/paper）深 accent 底上深色图标看不清：标题栏头像与 bot 消息头像的「黑泡白星」在深蓝/深绿底上糊成一团 → 反转白泡黑星（白泡在深底清晰、黑星在白泡上清晰）；发送按钮纸飞机箭头同步改白（深蓝底黑箭头不可见）
- 暗主题（night-gold 等）保持黑泡白星 + 黑箭头原设计不变
- 用户发送的消息操作栏加「复制」（复制/重新发送/删除），复用 AI 回复的 data-copymd 剪贴板逻辑，点击 toast「已复制」
- 版本戳 @52→@53；Playwright 自证 9 项全过（paper 标题/bot 头像白泡黑星/发送按钮白箭头/用户消息三按钮/复制写入剪贴板与原文一致/night-gold 黑泡白星与黑箭头回归/零 pageerror）+ paper 主题整屏截图确认；部署四处回炉（deploy/web 与 Pyxis 保持占位 ID，MyWork 85f4ed0f 与 ~/mentor b979281f 各自注入实例 ID）

## @52（2026-12-17）AI 抽屉拖拽手柄可视化：上下居中抓手按钮
- 拖拽手柄由透明条（hover 才显 2px 竖线）升级为一眼可辨的抓手按钮：16×44 圆角胶囊把手（三竖线抓手纹）贴抽屉内侧上下居中，白/卡片底色 + 边框 + 阴影常显；hover 把手边框/抓手纹变主题 accent 色 + 光环，拖拽中把手 accent 底；抽屉贴屏缘的 hover 竖线保留作拖拽引导线
- 左右两侧镜像：左侧态抽屉把手镜像到抽屉右缘内侧；满宽态把手随手柄内置保持屏内可拖回；拖拽/双击满宽↔480 交互不变；title 更新「拖动调整宽度（340–满宽）· 双击满宽↔480」
- 版本戳 @51→@52；Playwright 自证 15 项全过（把手渲染/上下居中零偏差/右侧态屏内可见/hover accent 高亮+三竖线/把手处拖拽 480→640/拖拽中 accent 底/左侧镜像屏内可见/双击满宽+满宽把手屏内/再双击恢复 480/零 pageerror）+ night/paper 双主题把手局部截图确认；部署四处回炉（deploy/web 与 Pyxis 保持占位 ID，MyWork 85f4ed0f 与 ~/mentor b979281f 各自注入实例 ID）

## @51（2026-12-17）换肤坞 hover-intent 防闪动：扫过不展开、停留才展开
- 修复鼠标在换肤坞上下来回扫过时反复展开/收起的闪动：原展开由容器级 `.dock:hover` 驱动——指针扫过即触发全坞展开、离开即收起，加上按钮逐个上浮（translateY）与 gap 缝隙 hover 断点，扫过时产生持续振荡与闪动
- 展开改由 JS hover-intent 驱动（.open 类）：mouseenter 停留 180ms 才展开、mouseleave 350ms 才收起——快速扫过全程不展开（零闪动），停留即展开，经按钮间缝隙（<350ms）不断开保持展开，离开即平滑收起
- 上浮/标签着色/边框高亮全部只在 .open 态触发：收起态完全静止（hover 不再 translateY 跳动）；手机端（≤640）tap 触发的 mouseenter 也不撑宽（span 本就不显示）
- 版本戳 @50→@51；Playwright 自证 15 项全过（快速扫过全程不展开/停留 100ms 阈值前不展开/停留 300ms 展开+标签滑出/展开态 hover 上浮/经 gap 移动保持展开/离开 450ms 收起/收起态扫过不上浮/展开态点击换肤按钮色板开合正常/零 pageerror）；部署四处回炉（deploy/web 与 Pyxis 保持占位 ID，MyWork 85f4ed0f 与 ~/mentor b979281f 各自注入实例 ID）

## @50（2026-12-17）AI 对话不回答修复（serve.py 被静态服务器顶替）+ 用户气泡配色优化 + 图标/底色浅色主题适配
- 排查修复：8933 端口被 `python -m http.server` 静态服务占用（serve.py 未运行），页面所有 API（/api/chat、refresh、PUT 写回）全部 404 —— AI 会话不回答、数据写回失败；已停静态服务换回 serve.py（后台常驻），/api/chat 实测流式回复正常
- 用户消息气泡重设计：背景由纯 accent 色改 accent→accent-2 135° 渐变（与方案分段指示器/bot 头像同源）+ 主题柔光投影；文字弃纯黑 #0a0d12，改 color-mix(accent 20%, 深黑)——深色主题下是带主题色调的柔和深色（金黑/青黑/红黑，与气泡同色系），浅色主题（mint/paper 深底）改白字保对比；用户头像线框 sub 灰 → accent-2 主题亮色
- 图标/底色浅色主题适配（全面检查）：ai-empty 欢迎白泡/白星在 mint/paper 浅背景不可见 → 改主题深字色；模型管理开关滑块白点 → var(--px-text)（暗主题白点/浅主题深点均可见）；半透明白底 rgba(255,255,255,x) 全仓换 color-mix(in srgb, var(--px-text) x%, transparent)（m-tag/消息操作 hover/抽屉头部按钮 hover/引用块/行内代码/表格头/斑马纹/mm-tip/会话改名/历史项/模型操作/单选 hover），浅色主题下不再"白上叠白"失效
- 版本戳 @49→@50；Playwright 自证 13 项全过（版本戳/页脚/页面可达 serve.py API/用户气泡渐变底/文字非纯黑/头像 accent-2/六主题文字色抽查（mint、paper 白字）/ai-empty 浅色适配/零 pageerror）；部署四处回炉（deploy/web 与 Pyxis 保持占位 ID，MyWork 85f4ed0f 与 ~/mentor b979281f 各自注入实例 ID）

## @49（2026-12-17）标题栏全宽（仿锦囊）+ AI 会话抽屉可拖满全宽
- 标题栏全宽化：hero 从 .wrap（1280 居中容器）内移至 body 顶层，成为横贯视口的吸顶背景条（顶部主题色 5% 极淡渐变到底色 55% + border-bottom，同锦囊全宽 header）；内容包进 .hero-in（max-width 1280 + margin auto + padding 16px 20px 12px）与下方内容网格严格对齐——两行布局不变（第一行左 logo+品牌右状态徽章+方案分段，第二行左锚点导航右生成时间/展开全部），宽屏下左右不再露空
- 响应式适配：≤768 hero-in 侧距 20→12px 对齐 wrap；≤640 头部不吸顶（position:static）+ 收紧上下留白（12px 12px 10px），窄屏无横向溢出
- AI 会话抽屉可拖满全宽：拖拽上限 860px → 视口宽度（innerWidth），近满宽（≥98%）自动吸附满宽；满宽态加 .full class，拖拽手柄从贴屏缘 -5px 移入抽屉内侧 12px（否则手柄落在视口外无法拖回变窄），左右两侧抽屉均镜像适配
- 双击手柄快捷切换：满宽 ↔ 480px 一键往返（拖满全宽后不必费力拖回），宽度经 localStorage 记忆（刷新/重开后维持满宽）
- 版本戳 @48→@49（页脚版本戳一并同步，修正 @45-@48 漏同步）；Playwright 自证 27 项全过（hero 横贯全宽/body 顶层/hero-in 与 wrap 对齐/两行布局/吸顶/抽屉拖满宽/满宽手柄内置可拖回/localStorage 记忆/拖回变窄/双击切换/左右两侧镜像/375px 窄屏全宽不溢出/零 pageerror）；部署四处回炉（deploy/web 与 Pyxis 保持占位 ID，MyWork 85f4ed0f 与 ~/mentor b979281f 各自注入实例 ID）

## @48（2026-12-17）sparkline 气泡防遮挡 + 全页面浮层排查 + 图表美化 + 换肤坞图标化
- sparkline tooltip 重设计：气泡跟随鼠标（原固定贴折线上方 8px，挤在标题与折线之间且下缘紧贴折线），恒置鼠标上方 36px 不遮标题/价格，中心 x 按气泡半宽 clamp 在卡片内防 .card-body overflow:auto 裁边，底边加箭头指向数据点；hover 高亮点从黑实心圆改为同色 dot（r2.4）+ 同色 halo 光晕（r5，.spk-halo 28% 透明）
- 图表美化：折线下加渐变面积填充（同色 26%→0 垂直渐变 linearGradient）、开盘价基准虚线（.spk-base，供「较开盘」涨跌对照）、svg overflow:visible 让 halo 画到框外不裁、全屏态图表 20→36px 加高更清晰
- 换肤坞图标化防遮挡：闲时收成 36px 纯图标列（right 22→14px，给行情卡 sparkline 右端留净空，实测 dock 左缘 1230 > spark 右缘 1226），悬停滑出文字标签（max-width 0→140px 生长动画）；dock 容器 pointer-events:none（缝隙不再拦截底层 hover，按钮自身恢复捕获）
- 腾讯分时接口失败重试一次（1.2s 后，WAF/网络瞬时抖动兑底），仍失败才静默降级
- 全页面浮层遮挡排查：sig-pop（z400）/dialog-mask（200）/toast（300）/skin-panel（95）/AI 抽屉（95）/ai-fab（91）/全屏卡（180）均为 body 顶层 fixed，层级阶梯正确，唯一裁剪风险点 .mkt-tip 已由 clamp 消除
- Playwright 自证 22 项全过（版本戳/dock 指针穿透+闲时 36px+悬停展开/SVG 渐变面积+基准线+halo/左端 clamp/右端 clamp/气泡不遮标题价格/高亮点同色填充/dock 垂直区间内右端 hover 不拦截/全屏 36px/mobile 不溢出/双端零 pageerror）；部署四处回炉（deploy/web 与 Pyxis 保持占位 ID，MyWork 85f4ed0f 与 ~/mentor b979281f 各自注入实例 ID）

## @47（2026-12-17）标题栏仿锦囊布局：左品牌右状态 + tab 第二行
- 第一行仿锦囊 hd-row：左 logo +「谋定 MENTOR」+ slogan，右状态徽章（市场/信号/风控）+ 方案分段条（statusbar margin-left:auto 推右，min/max-width 保窄屏换行不溢出）；preset-seg-track 上限 420→260px 收敛宽度
- tab（锚点导航）与工具徽章归入第二行 .hero-sub：左 anchor-nav（flex:1 横向可滚），右「生成时间 + 展开全部」两枚徽章（hero-sub-ops）；st-gen/st-fold 从第一行迁出，生成时间截短显示（2026-12-10 14:32 → 12-10 14:32）省横向空间
- 修窄屏溢出：statusbar/hero-sub 补 min-width:0 + max-width:100%（原 flex 项 min-width:auto 被 577px 方案分段撑爆 375px 视口）
- Playwright 自证 17 项全过（版本戳/桌面第一行 logo 与状态徽章同行/statusbar 贴右缘/logo 最左/tab 第二行左对齐/工具徽章第二行右侧/10+ tab/点 tab 跳转/桌面零溢出/375px 页面与 hero 均不溢出/tab 横向可滚/零 pageerror）；部署四处回炉（deploy/web 与 Pyxis 保持占位 ID，MyWork 85f4ed0f 与 ~/mentor b979281f 各自注入实例 ID）

## @46（2026-12-17）AI 会话抽屉跟随悬浮球所在侧弹出
- 抽屉弹出方向跟随悬浮球：球在左半屏则从左滑入（.ai-drawer.left：left:0、translateX(-104%) 滑入、右边框/右阴影镜像），球在右半屏从右滑入（原行为）；判断时机在每次打开抽屉时（fab 中心位置），fab 换边后下次打开即换边
- 拖拽调宽方向镜像：左侧态手柄在抽屉右缘（right:-5px，::after 同步镜像），向右拖变宽（dx 取反）；右侧态维持向左拖变宽；宽度记忆与方向无关共用 localStorage
- Playwright 自证 14 项全过（默认右滑入贴右缘/fab 拖左缘吸附/左滑入贴左缘留右白/左边框镜像/左侧手柄在右缘/向左拖与向右拖各自变宽/刷新后 fab 侧记忆/零 pageerror）

## @45（2026-12-17）AI 会话排版修复 + 消息操作栏 + 抽屉拖拽修复 + 回到底部按钮重设计
- 修复消息排版失效：`.ai-md` 排版钩子从未挂到消息气泡（渲染管线漏了 class），导致代码块深色背景/横向滚动/表格容器/公式滚动等全部 CSS 不生效——长代码与公式直接撑破气泡；现 aiRenderMarkdown 入口统一挂类，pre 深色底+边框、code overflow-x auto、长行滚动不溢出
- 代码语法高亮：页面只引了 hljs.min.js 却无主题 CSS（token 有色无样式）；新增内联 github-dark 配色主题（keyword/string/title/built_in/comment 等全 token 覆盖，零 CDN）
- 消息操作栏：AI 回复带「复制 / 重新生成 / 删除」，用户消息带「重新发送 / 删除」——重新生成仅末条 AI 回复可见，点击截断该回复及其后消息并取上一条用户原问重发（带上上下文勾选）；重新发送把原文放回输入框供修改后发送
- 抽屉宽度拖拽修复：aiResizerInit 原在主脚本区（drawer DOM 之前）调用，aiEl 取空直接 return——拖拽从未生效；现移入 aiInit（DOMContentLoaded 后），并统一拖拽上限 860px（与初始化一致）、补 pointercancel 解除监听兑底
- 回到底部按钮重设计：从「composer 上方中央绿色胶囊（遮挡快捷建议栏）」改为消息区右下角 34px 圆形浮钮（↓ SVG + 半透明底 + 边框 + 阴影），只出现在用户向上滚出跟随时，不遮输入区与快捷建议
- 公式 holder 规范化：display 公式用 div、行内公式用 span（原先 span 里塞 katex-display block 元素，标记非法）
- 部署包补资产：deploy/web 与 Pyxis/web 缺 assets/vendor（hljs/katex/marked/mermaid/purify + 字体），代码高亮与公式渲染在这两个副本上完全不可用；已从 ~/mentor/assets 补齐
- Playwright 自证 26 项全过（版本戳/气泡挂 ai-md/代码块深色底+边框+滚动不溢出/三圆点头+复制/hljs token 配色 29 处/两个块级公式 KaTeX 渲染+滚动不溢出/行内公式/表格 tbl-scroll/末条 AI 回复复制+重新生成+删除/用户消息重新发送/回到底部按钮贴右下不遮输入区/抽屉拖拽 480→604px 且写入 localStorage/重新生成截断+重发链路/重新发送放回输入框/零 pageerror）

## @44（2026-12-17）卡片按钮右对齐 + 全屏保留条纹 + 二级页面折叠 + 市场状态识别 + 数据源最近成功时间
- 卡片按钮右对齐：全屏按钮 .fs-btn 从「常驻 hover 显隐」改为「默认零宽隐藏」——箭头（.fold-arw）永远贴标题最右缘；hover 卡片时全屏按钮从右滑出（0→26px，.22s 回弹曲线），把箭头向左顶过去；无统计徽章的卡片（AI 隔离区/转债双低）注入 .h-spacer 弹性占位（有徽章的卡由 .h-stats auto margin 负责）；箭头↔按钮间隙收紧 4px（h2 flex gap 8px 叠加负 margin -4px 拉回）
- 全屏态保留背景条纹：.card.fs 只换 background-color（原 background 简写会抹掉 .card 的条纹 background-image），卡片放大后细纹依然存在
- 管理页分区折叠（deploy/serve.py）：管理页三大分区（访客通行码/最近登录/活跃会话）h2 加折叠箭头（.fold-arw），默认展开、点击收起相邻分区（互不影响），reduced-motion 禁动画
- 回测报告页卡片折叠（Pyxis backtest.py）：六张报告卡片（最大回撤/净值曲线/分年收益/风险事件/参数假设/周期统计）同款折叠交互——h2 可点、箭头随状态旋转、默认展开；折叠恢复时对卡内 echarts 实例 resize（容器 display:none 期间宽高为 0，恢复需重建布局）
- 市场状态识别：状态栏新增「市场 · 交易中/午间休市/已收盘/休市 · 周末」徽章——A股交易时段纯本地计算（9:30-11:30/13:00-15:00，午休 11:30-13:00，周末休市），交易中绿、午休黄、其余灰；每分钟对时自动更新，节假日以官方公告为准（title 注明）
- 数据源健康「最近成功时间」：health 契约新增 last_success 字段（HH:MM:SS，成功拉取时由 fetch 层输出，本地缓存兑底不写）——fetch_market/fetch_cb（Pyxis 与 deploy 双份）输出、scripts/refresh.py 透传、页面数据健康 chip 内小字展示「源 · 15:42 ✓」；旧数据无字段自动省略不报错
- Playwright 自证 24 项全过（默认态箭头贴右缘/fs-btn 零宽/无徽章卡 spacer/hover 滑出 26px 间距 4px/全屏态条纹保留/ESC 退出/有徽章卡箭头在徽章后/市场徽章文案与计算函数一致/mock 数据渲染 last_success/375px 窄屏不溢出/管理页三分区折叠互不影响/回测页六卡片折叠 + echarts 恢复 resize/三页零 pageerror）；部署回炉四处（deploy/web 与 Pyxis 保持占位 ID，MyWork 85f4ed0f 与 ~/mentor b979281f 各自注入实例 ID）

## @43（2026-12-17）密度徽章文案自解释 + AI 球拖拽贴边丝滑动画 + 二级页面一致性
- 密度徽章改文案：「密度 ▾/▸」→「展开全部 ▸ / 收起全部 ▾」（title 同步说明），新增 refreshFoldBadge() 状态同步——setFoldAll、h2 单卡切换、jumpToSec 锚点跳转三处调用，徽章永远反映真实展开状态（任一卡展开即显「收起全部」）
- AI 球拖拽贴边动画：left/top 过渡升级 .42s cubic-bezier(.22,1,.36,1) 回弹曲线（松手后滑入边缘不再瞬移）；拖拽中 .dragging 放大 scale(1.06) + 禁过渡，hover 选择器改 :not(.dragging)（修复同特异性覆盖拖拽态 transform）；新增 .no-anim + 双 rAF——初始化恢复记忆位置零闪烁（不从默认位滑到记忆位）
- 部署版密码可见性切换：登录/设置页三处密码框嵌眼睛按钮（.pwd-eye，SVG 眼/斜杠眼随显隐切换 + aria-label），点击切换 type 并回焦输入框
- 部署版登录/管理页 emoji 清零：登录按钮 🔓 → SVG 锁；管理页 h2 🔑🕐📡 → SVG 钥匙/时钟/信号波图标；登录历史 ✅/❌ → 色值 ✓/✗ 文本（与主看板 SVG 图标语言一致）
- 管理页表格字段映射修复：通行码行 expires/code 旧键 → expires_at/suffix（此前每行都显示「已过期 · 01-01 08:00」epoch 假数据），通行码脱敏显示 •••• 后两位；活跃会话行 ts → created_at + 固定「访客」角色
- 版本戳 @42→@43；Playwright 自证：密度徽章状态机 4 项（初始/全展开/单卡折叠同步/全收起）+ AI 球拖拽（scale 1.06、松手贴边中间帧采样 128→59→38→26→23→22 非瞬移）+ 部署版登录页 eye 切换 + 管理页三表真实数据渲染（含修复后字段断言）+ 全程零 pageerror；部署四处回炉（deploy/web 与 Pyxis 保持占位 ID，MyWork 85f4ed0f 与 ~/mentor b979281f 各自注入实例 ID）

## @42（2026-12-17）sparkline hover 数据提示 + 部署版登录页滑动验证升级
- 行情卡 sparkline hover 提示：悬停/触摸显示「时间 · 价格 · ±x.xx%（较开盘）」浮层（.mkt-tip 毛玻璃卡片），SVG 同步画垂直线（虚线 spk-vl）+ 高亮圆点定位；loadSparks 保留时间数组（腾讯分时数据拆 HHMM），缓存格式升级 {p:价格[], t:时间[]}（旧版纯价格数组 sessionStorage 向后兼容），事件绑定 host._spkBound 防重复；cursor: crosshair 暗示可交互
- 部署版登录页滑动验证升级：①轨道填充层 .sl-fill——拖动实时金色渐变填充到滑块中心、验证成功变绿；②滑块图标 ➔ 字符 → SVG 箭头（stroke=currentColor，主题适配），成功态拼图块淡出放大 + 拼图区边框变绿 + 背景降透明；③键盘可访问——knob tabindex/role=slider/aria，Tab 聚焦后 ←→ 方向键 ±4px 微调（同步 knob/piece/fill）、Enter/Space 提交、focus-visible 内嵌金环；④加载态——换图时拼图区扫描光动画（slScan）兜底网络慢；⑤提示区状态化——拖动/微调中 hint 变色，失败 shake 后 650ms 自动换新不变；⑥键盘轨迹合成——真实按键时刻逐点记录，提交时不足 4 点以 20ms 间隔补足、总时长不足 300ms 补末点（后端 _trace_sane 启发式不变，仅拦截机器瞬移）
- reduced-motion 全禁用新增动效；页脚版本戳 @41→@42；Playwright 自证：谋定页 tooltip（港股/美股两张卡片悬停文本格式断言 + 截图）+ 部署版 setup 页（初始态/键盘微调 fill 增长 + hint 文案/拖动 piece-fill 同步/失败自动换新）+ 两页零 pageerror；部署四处回炉（deploy/web 与 Pyxis 保持占位 ID，MyWork 85f4ed0f 与 ~/mentor b979281f 各自注入实例 ID）

## @41（2026-12-17）页脚 + 卡片全屏 + 弹框分级 + AI 抽屉拖拽 + 行情卡排序 + 方案预览
- 页脚：页面底部新增 site-foot（数据来源新浪/BaoStock/乐咕乐股/腾讯 + 免责声明「仅供个人记录与决策参考，不构成投资建议」+ 版本戳），状态栏数据源徽章 st-src 同步到页脚
- 卡片全屏：每张卡片标题右侧 ⛶ 按钮（.fs-btn，hover 浮现），点击卡片全屏（position:fixed 覆盖视口，内部滚动），ESC 退出恢复
- 弹框分级：.dialog 宽度分级（md 常规 / sm 紧凑），小体量弹框用 sm 不再过宽
- AI 抽屉拖拽：会话抽屉宽度 340–860px 可拖拽调整（aiResizer 边缘拖柄），localStorage 记忆
- 行情卡拖拽排序：组内 HTML5 DnD（dragstart/drop 半程判断插入位置），组内换位不跨组，顺序存 localStorage（NS+mktOrder）重渲染生效
- 方案预览：方案匣切换前显示选中方案参数摘要（presetPreview：资本/网格参数/风控参数快照），先看清再应用
- AI 提示区样式：AI 隔离区有内容时虚线空态 → 实线引导条（左侧紫色条 + 浅色底），无内容保持虚线；AI 抽屉 bot 头像黑泡加细白描边；发送按钮改图标态（纸飞机 → 停止方块，不再改文字）

## @40（2026-12-17）八项体验优化：卡片折叠 / sparkline / 持仓环形图 / 主题过渡 / 信号 FLIP / 骨架屏
- 卡片折叠：卡片默认收起为「标题+摘要」（hint 单行省略号），h2 点击展开/收起（.card-body 收进 h2 与 hint 之外全部子节点，末尾箭头随状态旋转）；localStorage 记忆折叠偏好（NS+fold 全量键）；顶部状态栏新增「密度 ▾/▸」徽章一键全局切换；锚点导航与信号徽章跳转自动展开目标卡
- 信号徽章跳转：顶部状态栏「信号 · 买 N 卖 N」徽章可点，点击跳转信号区块并展开卡片（st-sig 同步 renderStatus 更新买卖计数与 title）
- 行情卡 sparkline：每张行情卡加 20px 迷你走势（腾讯分时接口，~48 点抽样 polyline），A股/港股/美股指数 + 贵金属分时；sessionStorage 缓存（NS+sparks），接口失败静默降级不显示
- 持仓环形图：堆叠条 → SVG donut（r=48 弧段按占比，容器 rotate(-90deg) + 中心文字反旋摆正），>10 段合并「其他」防碎，弧段 stroke-dasharray 双 rAF 生长动画（.8s），图例行移入环形图下方
- 主题全局过渡：主题切换时 html 挂 .theme-anim（颜色族 transition 400ms !important）450ms 后摘除，全页颜色平滑渐变；首调 applyTheme 用 instant 模式（.theme-instant 零过渡 + 强制回流）——修复「涨跌幅数字先滚动后上色」根因（:root 45 色 450ms 变量过渡与 count-up 叠加）
- 信号卡 FLIP：renderSignals 按 key（标的|动作）diff——key 集不变直接重建不播动画（history 补渲染不乱飞）；有增删时被删卡先 .sig-out 退出（220ms）再 FLIP 重建（旧 rect 反向 transform → rAF 清除归位 .35s），新卡 .sig-in 阶梯入场（45ms/个）；reduced-motion 直接重建
- 刷新骨架屏：刷新时 body.pending + 150ms 延迟注入骨架（skel-line 渐变扫光动画，覆盖行情/快照/因子/信号/持仓/阶梯/转债/AI 十容器），signals 渲染完成或失败即清除；失败恢复空态文案，body.pending 下 .empty 隐藏兜底
- Playwright 自证 35 项全过（折叠态/密度切换/锚点展开联动/信号徽章跳转/donut 弧段与生长/骨架注入与清除/FLIP sig-out 与 sig-in/主题切换过渡类/首调零过渡染色/零报错）+ 4 张截图自查（状态栏徽章/sparkline/donut/折叠态）；部署回炉四处（deploy/web 与 Pyxis 保持占位 ID，MyWork 85f4ed0f 与 ~/mentor b979281f 各自注入实例 ID）

## @39（2026-12-17）模型管理按钮换齿轮图标 + 用户在用旧副本回炉 @29→@39
- 图标修复：模型管理按钮「太阳放射线」样式（中心圆+8 短线，易误认亮度调节）→ Lucide settings 标准齿轮（带齿 path + 中心圆），与空状态文案「点右上角 ⚙ 打开模型管理」语义一致
- 回炉发现：全盘扫描共 6 份 mentor.html 副本，其中两份停留在 @29——~/mentor/mentor.html（实例 ID b979281f，用户实际在用的看板）与 AI/Pyxis/web/mentor.html（占位 ID 模板副本）；此前部署只覆盖 ~/MyWork/mentor/ 实例，导致用户页面图标未更新；本次统一回炉 @39（各自 ID 沿用，localStorage 数据不受影响）
- Playwright 自证 7 项全过（齿轮 1 path+1 圆/无旧放射线/气泡星无机器人 rect/✦ 选择器/版本戳/mint 主题零报错）+ 标题栏放大截图确认

## @38（2026-12-17）AI 会话标题栏头像回归气泡星 + 🤖 emoji 清零
- 修复：抽屉标题栏 .ai-hd-avatar 旧机器人头 SVG（天线+方脸+眼睛）→ @36 气泡星 SVG（金盘黑泡白星，气泡 path 与 AI_AVA_BOT 同源）；补两条 fill 规则（.ai-hd-avatar svg .ai-bubble 深色 #0a0d12 / .ai-star 白色），与消息气泡 bot 头像视觉一致
- emoji 清零：模型选择器「🤖 自动（N 个可用）」与模型管理弹框「🤖 自动（按顺序逐个尝试）」的 🤖 → ✦ 四角星（呼应气泡星内四角星符号语言）
- Playwright 自证 12 项全过（气泡星结构/无机器人 rect 与天线 circle/fill 计算样式/金盘渐变/选择器首项 ✦/全页零 🤖/气泡 path 与空状态气泡星一致/零报错）+ 4 倍放大截图确认构图；reference.html + deploy/web/mentor.html + 用户看板回炉（实例 ID 沿用、数据未动）

## @37（2026-12-17）语义四色卡片体系 + 全套动效（入场 stagger/数字滚动/空态引导/锚点闪烁）
- 语义四色：卡片左侧色条不再统一主题色，按功能语义分四组——信息流青蓝（大盘行情/行情快照/数据健康）、决策核心琥珀金（今日信号/因子打分卡）、资产翠绿（持仓组合/网格阶梯）、特色工具紫（转债双低/AI 隔离区）；色条/卡片标题/标题图标三联动同色；色值分暗/亮两套自动适配（暗主题五套用亮色相 #38bdf8/#fbbf24/#34d399/#a78bfa，亮主题 mint/paper 用深色相 #0284c7/#d97706/#059669/#7c3aed），CSS 变量 --px-acc-info/core/asset/tool 实现，.card 用 var(--acc, var(--px-accent)) 兑底，组选择器只挂四个 id
- hover lift：卡片 hover 上浮 translateY(-2px) + 语义色柔光阴影（color-mix 17% 透明度）
- 入场 stagger：每张卡片 60ms 阶梯 animationDelay + card-in 动画（0.55s cubic-bezier(.22,1,.36,1) both），animationend 一次性回调移除 ci-run 并清 inline delay（交还 hover transform，避免 fill 态压制 hover）
- 数字滚动 count-up：渲染函数对核心数字包 [data-cu] 标（总资产/六指标/指数价/涨跌/因子分），animNums 用 parseFloat 去千分位 + easeOutCubic 650ms rAF 滚动，格式按 data-cu-fmt 千分位
- 空状态引导：全部 .empty 空态文案加 dotted 光点类（前置圆点 + empty-pulse 2.2s 呼吸脉冲，静态写死避免数据加载时序竞争）；无信号时刷新按钮 pulse 脉冲引导用户先刷新
- 锚点闪烁：锚点导航跳转后目标卡 sec-flash 高亮闪烁（1.1s×2，remove→reflow→add 重启动画，2.3s 后自动清除）
- 可访问性：prefers-reduced-motion: reduce 下入场动画/锚点闪烁/数字滚动全部跳过
- 修复：renderQuotes 删除 dead code `var pct`；入场回调原 `style.animation='none'` 赋值在清 animationDelay 后使简写不可序列化（读回空串），改为仅移除 ci-run 类（.card 基础态无动画）
- Playwright 自证 20 项全过（入场触发与清零/动画交还/不透明/空态光点全覆盖/脉冲引导与解除/语义四色组内一致四组互异/图标同色/暗亮主题色值/hover 上浮/锚点闪烁加与清/count-up 三处滚动到目标/reduced-motion 跳过/零报错）；文档同步：SKILL.md 版本戳 @36→@37、description 补语义四色与动效体系；reference.html + deploy/web/mentor.html + 用户看板回炉（实例 ID 沿用、数据未动）

## @36（2026-12-17）图标主题统一（谋字金盘 favicon/气泡星头像/空状态）+ AI 会话 滚动跟随与日期搜索
- 图标统一：favicon 黄色罗盘 data URI → 谋字金盘 SVG（渐变谋字 + 金环，与页面 logo 同源）；AI 会话抽屉 bot 头像 🧭 罗盘 emoji → 气泡星 SVG（金盘黑泡白星，复用 @34 悬浮球设计语言）、user 头像 → 线框人形 SVG、空状态 → 大号气泡星 SVG；🧭/🧑 emoji 全站清零
- 滚动交互（对标业内专业）：aiScrollToBottom 双参数（force/smooth）；消息列表滞回跟随——距底 <80px 贴底自动跟随流式、>240px 视为用户脱离、中间保持原状态；滚轮上滚立即脱离；回底按钮 smooth 回底；onStart/onDone 不强制贴底（尊重用户滚动位置）
- 会话搜索增强：历史面板日期显示（今天/昨天 HH:mm、N 天前、MM-DD、跨年 YYYY-MM-DD）+ 搜索范围 = 标题 + 日期文案 + 消息内容 + 清除按钮（✕）
- 修复：bot 头像 SVG 的 class="ai-bubble" 与消息气泡选择器同名冲突——querySelector(".ai-bubble") 误匹配头像 path，消息内容渲染进 SVG path 导致 bot 气泡视觉为空、消息区高度塌陷（不可滚动）；选择器精确化为 .ai-msg-main .ai-bubble（aiRenderMsgs 与 aiSend 两处）
- Playwright 自证 31 项全过（版本戳/favicon/头像/空状态/日期显示/内容与日期搜索/清除/SSE 流式增长/贴底跟随/上滚脱离/滚轮脱离/回底/零报错）；文档同步：SKILL.md 版本戳 @35→@36、description 补滚动跟随与日期搜索；reference.html + deploy/web/mentor.html + 用户看板回炉（实例 ID 沿用、数据未动）

## @35（2026-12-17）风控中心（模板库一键切换）+ 关注工作台（数据卡/试算/复盘快捷关联）
- 风控中心：顶部状态栏「风控 · XX」徽章可点开弹框——内置保守/稳健/均衡/进取四套风控模板（reserve_liquidity/max_total_position/single_side_down_days 三参数渐次放松）+ 当前参数「另存为模板」+ 点模板即应用 + 自定义模板可删；应用=深拷贝后只覆盖 config.risk 段（网格/转债/标的池一概不动），与任一模板不符时徽章显示「自定义风控」；模板库 data/risk-presets.json（契约 4.10），文件缺失时内置种子内存兜底不落盘
- 关注工作台：关注池每行下方数据卡自动关联五徽章（现价+涨跌/因子等级+分数/阶梯档位/最近信号+优先级/历史买点命中率），读 signals.json 与 outputs/history/ 共享缓存；「🧮 试算」一键开情景试算器并预填该标的、「📜 复盘」一键开信号复盘并按该标的过滤
- 信号复盘弹窗加标的筛选下拉（全部/各买点标的），无买点标的空态提示并可切回全部
- 修复：qdMask 确认弹框 z-index 260——从风控中心弹框内唤起另存/删除确认时不再被 dialog-mask 遮挡（方案匣等旧流程不受影响）
- serve.py 双变体（scripts 本地版/deploy 部署版）PUT 白名单与 _validate 校验新增 data/risk-presets.json；导出备份新增 risk_presets 段（七段 JSON）
- 文档同步：SKILL.md 版本戳 @34→@35、描述/关注池节/试算节/规则速览；data-contract.md 新增 4.10 契约

## @34（2026-12-17）AI 入口图标升级：气泡内星爆群（一眼即 AI 会话入口）
- 符号升级：白气泡内单星 → 星爆群（中央四角星 + 左上/右下两颗小星错落簇拥，大小递减不对称放射）+ 右上圆点改为外溢白色小四角星——ChatGPT（气泡+星）× Gemini（星爆群）范式，一眼即「AI 会话入口」
- 新增 class：.ai-star-sm（主题深色小星 ×2）+ .ai-spark（白色外溢星），原 .ai-dot 圆点移除；球体质感与渐变（@32）不动
- Playwright 自证（SVG 5 path 结构/颜色分层/几何不出界/球体尺寸/零报错/4 倍放大截图确认构图）
- 文档同步：SKILL.md 产物升级节版本戳 @33→@34、AI 会话节图标描述；reference.html + deploy/web/mentor.html + 用户看板回炉（实例 ID 沿用、数据未动）

## @33（2026-12-17）换肤色板弹出/收起生长动画
- 弹出动画：以换肤按钮左缘为锚点（transform-origin right），scaleX 0→1 从右到左生长展开 + 淡入（cubic-bezier 回弹曲线 280ms）；收起反向缩回按钮（visibility 延迟 280ms 切换，动画期不可交互）
- 色块依次弹入：7 色块从右到左阶梯延迟（.01s→.19s，最靠按钮的先出现），scale .35→1 回弹——展开有「生长感」而非整体硬切
- Playwright 自证（动画中间态宽度 < 终态、收起中间态、色块阶梯延迟、终态几何不回归、零报错）
- 文档同步：SKILL.md 产物升级节版本戳 @32→@33；reference.html + deploy/web/mentor.html + 用户看板回炉（实例 ID 沿用、数据未动）

## @32（2026-12-17）AI 球图标质感升级：球面渐变 + 白色实体气泡（对标业内标杆）
- 球体：线性渐变 → 径向渐变（30% 26% 受光，color-mix 随主题变浅的高光位 → accent → accent-2 深色），加顶部内高光 + 底部内暗部 + 主题色外微光 + 描边提亮——ChatGPT 式球体质感
- 符号：黑线描边 → 白色实体填充气泡（圆润后折尾巴）+ 气泡内主题深色四角星 + 右上白色小星点——白色/主题色/白三层节奏（Copilot/Gemini 式白符号彩底范式），主题色随七套主题自动切换
- hover 发光增强（外光 18→26px 半透明 + 阴影加深），pulse 光环保留
- 桌面 + 手机 Playwright 自证（白色气泡/深色星/小星点结构、渐变背景、内高光内阴影、发光阴影、拖拽吸附、纯点击开抽屉、零报错）
- 文档同步：SKILL.md 产物升级节版本戳 @31→@32、AI 会话节与规则速览图标描述；reference.html + deploy/web/mentor.html + 用户看板回炉（实例 ID 沿用、数据未动）

## @31（2026-12-17）换肤色板从按钮左侧横向弹出
- 换肤色板改为紧贴「换肤」按钮左侧横向弹出：面板从 dock 流内（按钮列上方纵向小框）改为 fixed 定位，JS 打开时计算位置（右缘距按钮左缘 12px、垂直居中于按钮）、窗口 resize 实时跟随；色块纵排 → 横排胶囊条（border-radius 999px）
- 手机端（≤640px）色块 24→20px 缩小，面板宽约 208px，320px 窄屏也能完整展开不越界
- 桌面 + 手机 Playwright 自证（面板位于按钮左侧横排/垂直居中/紧贴 12px/7 色块齐全/再点收起/手机端不出屏/零报错）
- 文档同步：SKILL.md 产物升级节版本戳 @30→@31；CHANGELOG 记本条目；reference.html + deploy/web/mentor.html + 用户看板回炉（实例 ID 沿用、数据未动）

## @30（2026-12-17）AI 球图标重绘为「聊天气泡星」 + 边距再加大
- 图标重绘：罗盘星 → 聊天气泡星（圆角气泡体 + 中心四角星 + 右上小星点）——AI 会话主题（气泡 = 会话符号、星 = AI），右上小星点呼应夜空主题；不再用罗盘元素（与页面 logo 区分，球 = AI 会话入口语义更清晰）
- 边距再加大：默认右下 28→38px；拖拽吸附边距 16→22px；桌面坞栏 bottom 92→102、手机 82→92 同步上提避让（球上移后间隙仍保留不重叠）
- 桌面 + 手机 Playwright 自证 12 项全部 PASS（默认右下 38px/图标气泡+星结构无罗盘 圆/dock 102 不重叠/中间松手吸右 22px/纯点击开抽屉/手机 44px 右下 38px/dock 92/零报错）
- 文档同步：SKILL.md 产物升级节版本戳 @29→@30、AI 会话节图标与边距说明、规则速览同步；reference.html + deploy/web/mentor.html + 用户看板回炉（实例 ID 沿用、数据未动）

## @29（2026-12-17）AI 球罗盘星图标 + 默认边距加大
- 图标重绘：机器人 → 罗盘星（外圈 + 内圈 + 四方位点 + 中心四角星），呼应「个人投资罗盘」品牌（页面 logo 同源罗盘元素）+ 星形 AI 符号，比机器人更贴切
- 边距加大：默认右下 22→28px（更离页面边角，观感更从容）；拖拽吸附边距 12→16px（贴边不贴死）；手机端坞栏 bottom 76→82 同步上提避让（球上移后间隙仍保留，不与坞栏重叠）
- 桌面 + 手机 Playwright 自证 9 项全部 PASS（默认右下 28px/桌面 dock 92 不重叠/罗盘星图标结构/左吸 16px + y 保留 + 抽屉不开/中间松手必吸边/右吸 16px/刷新记忆/纯点击开抽屉/手机 44px 右下 28px + dock 82 不重叠 + 零报错）
- 文档同步：SKILL.md 产物升级节版本戳 @28→@29、AI 会话节图标说明、规则速览同步；reference.html + deploy/web/mentor.html + Pyxis web/mentor.html + 两份用户看板回炉（实例 ID 沿用、数据未动）

## @28（2026-12-17）AI 悬浮球可拖拽吸附 + 坞栏上提避让
- AI 入口球独立出坞栏（fixed 右下角默认，坞栏 bottom 22→92 / 窄屏 76 上提避让不遮挡）；可按住拖拽到任意位置（不能停页面中间），松手自动吸附左右边缘（12px 边距、带过渡动画），纵向位置保留；位置按实例 localStorage 记忆（NS 命名空间，刷新/重开保持），窗口 resize 贴边自动重钳位不漂离；拖拽收尾不误开抽屉（位移 ≥5px 判定，纯点击照常开抽屉）；手机端（≤640px）球 44px 同套交互（修复：媒体查询被主规则覆盖问题，44px 后置覆盖生效）
- 桌面 Playwright 自证 7 项 + 手机视口 4 项全部 PASS（初始布局不重叠/左吸/中间松手必吸边/右吸/刷新记忆/纯点击开抽屉/resize 钳位/零报错）
- 文档同步：SKILL.md 产物升级节版本戳 @27→@28、AI 会话节拖拽说明、规则速览同步；reference.html + deploy/web/mentor.html + Pyxis web/mentor.html + 两份用户看板回炉（实例 ID 沿用、数据未动）

## @27（2026-12-16）会话管理增强（分页/搜索/行内改名/消息 ID）+ 图标打磨 + 去 Pyxis
- AI 会话历史分页加载（默认 20 条，「加载更早的会话」按钮逐批展开）；历史面板顶部搜索框（标题+消息内容过滤）；会话改名从浏览器 prompt 弹窗改行内编辑（头部 ✎ / 历史项双击，回车保存、Esc 取消）；消息补标准 UUID v4 id（会话/消息 ID 统一 crypto.randomUUID 生成，旧数据读取时自动补齐，为消息级操作留地基）
- 图标打磨：AI 机器人头像重绘（天线+圆眼+微笑）；抽屉头部 emoji 按钮换线性 SVG（历史/模型/清空/关闭）；转债双低区块图标圆弧重绘
- 去 Pyxis：deploy 包内部更名（pyxis/→core/、PYXIS_ADMIN_PASSWORD→MENTOR_ADMIN_PASSWORD）；skill 配置字段 PYXIS_HOME→CORE_HOME（CONFIG_VERSION 1→2，值不变）；SKILL.md/CHANGELOG 全部改中性表述
- 文档同步：SKILL.md 产物升级节版本戳 @26→@27、AI 会话节 @27 增强说明、配置版本变更记录 v1→v2

## deploy@1.25.0（2026-12-17）web/mentor.html 回炉 @67：方案编辑弹窗（另存参数清单 + 编辑存量方案）

## deploy@1.24.0（2026-12-17）web/mentor.html 回炉 @66：新会话按钮入头部图标行 + 欢迎语精简
- 「+ 新会话」头部图标行常驻（历史图标左侧）；历史面板大按钮移除；空会话欢迎语删「回复内容支持代码、公式、表格、图表等专业排版」一句

## deploy@1.23.0（2026-12-17）登录安全：攻击检测 + per-IP 防爆破 + 审计可见化
- core/auth.py：lock.json v2 per-IP 分桶（旧全站锁自动迁移丢弃）；record_failure/锁参数（MAX_FAILS=5、指数退避 600s 起 24h 封顶、IP_FAIL_WINDOW 30 分钟惰性清零）；HISTORY_MAX 50→200；record_login 加 reason（bad-password/bad-slider）；新增 attack_summary（24h 失败聚合 Top8）/security_mode/locked_ips/ip_fails
- serve.py：_post_login 重排（拼图失败单独记不计防爆破 → 主密码正确优先放行并清锁 → per-IP 锁拦剩余尝试）；GET api/security-summary 与 POST api/admin/unlock_ip（均仅 admin）；登录页保护模式警示（24h 失败 ≥30）；管理页安全态势区块（24h 失败数/保护模式徽章/IP 排行含被锁无记录者/每行解锁按钮）；最近登录表加「原因」列
- web/mentor.html 回炉 @65（sec-banner 攻击提醒横幅：admin 登录后 24h 内有失败即顶部提示，可关闭）

## deploy@1.22.0（2026-12-17）回测历史归档 + 管理页历史/备份区块 + 报告页 UI 对齐主看板
- serve.py：回测成功后自动归档报告快照 outputs/backtest-history/（BT_HISTORY_KEEP=20 滚动）+ 清单 outputs/backtest-history.json（区间/总收益从 stdout 解析）；管理页新增「回测历史」区块（打开/删除，POST api/backtest-history/delete 仅 admin）+「数据备份」区块（backup/ 清单可见）；GET 白名单放开 outputs/backtest-history.json（报告页历史下拉 fetch 需要）
- core/backtest.py 模板同步 @60：生成时间徽章/展开收起全部/📜 历史下拉（fetch 失败自动隐藏）/锚点导航 6 胶囊/卡片入场 stagger/表格斑马纹/meta.generated_at/.grid > .card min-width:0 移动端溢出修复

## deploy@1.21.0（2026-12-17）方案分段条放宽 + 多方案溢出收纳同步
- web/mentor.html 回炉 @59（轨道 340px 完整显示 4 内置方案 + 溢出 ⋯ 收纳下拉 + 选中自动滚入可视 + 指示器滚动同步）

## deploy@1.20.0（2026-12-17）回测报告页对齐主看板：全屏按钮 + 箭头贴右 + 五层背景
- core/backtest.py 回测报告模板对齐主看板视觉：h2 加 .h-spacer 弹性占位把折叠箭头顶到标题最右（原紧跟文字）；hover 滑出 ⛶ 全屏按钮（点击全屏 ⤡、Esc 退出、全屏图表加高 420/480px、echarts 自适应 resize）；body 五层科技背景（星点×8 + 顶部光晕 + 网格×2 + 细条纹 + 移动光带，reduced-motion 关闭）；卡片 box-shadow 常显 + hover 上浮 2px 语义色光晕；语义四色分组（最大回撤/风险账本=核心金、净值曲线=资产绿、分年收益/周期统计=信息青蓝、参数假设=工具紫，暗/亮主题两套色值）
- Pyxis 本机引擎 pyxis/backtest.py 同步同一模板（本机回测重跑验证 19 项全过：箭头贴右缘/全屏进出/背景层数/光带/语义色/阴影常显/零 pageerror）

## deploy@1.19.0（2026-12-17）AI 图标重设计 + 手柄放大 + 标题栏窄屏收紧同步
- web/mentor.html 回炉 @58（气泡星重设计四类图标配色 + mint 发送箭头改黑 + 拖拽手柄 12→20px hover 放大 + 手机端标题栏收紧）

## deploy@1.18.0（2026-12-17）换肤坞整坞矩形悬停判定同步
- web/mentor.html 回炉 @57（悬停区改整坞矩形坐标判定：缝隙/边缘停留不收起，色板并入判定区）

## deploy@1.17.0（2026-12-17）消息分享：选中会话消息生成匿名只读链接
- serve.py 新增分享链：SHARE_DIR=outputs/share/（运行时产物）+ do_GET 匿名路由 /share/{id}（登录前处理）+ POST api/share（admin 创建，服务端会话存档取消息）+ POST api/share/revoke（admin 撤销，JSON/表单均可）+ 模块级渲染 _share_body/_share_page/_share_missing（独立夜主题 HTML、轻 md 渲染、noindex、404 页）+ 管理页「分享链接」区块（清单+撤销表单）
- web/mentor.html 回炉 @56（消息操作栏分享按钮仅 CLOUD+admin、aiShareMsg 弹框复制链接）

## deploy@1.16.0（2026-12-17）AI 会话头部模型状态文字截断修复同步
- web/mentor.html 回炉 @55（.ai-hd-body 占位 + 状态文字弹性换行 + 模型行 flex-wrap）

## deploy@1.15.0（2026-12-17）标题栏贴左 + 方案选中态配色同步
- web/mentor.html 回炉 @54（hero-in 通栏 logo 贴最左 + 第二行锚点导航与卡片左缘对齐 + 方案分段条选中态浅底深字）；部署版 serve.py 自包含 core 包不涉及本次本地 venv 修复

## deploy@1.14.0（2026-12-17）浅色主题深底图标反转 + 用户消息复制同步
- web/mentor.html 回炉 @53（浅色主题头像白泡黑星、发送按钮白箭头；用户消息操作栏加复制）

## deploy@1.13.0（2026-12-17）AI 抽屉拖拽手柄可视化同步
- web/mentor.html 回炉 @52（拖拽手柄升级上下居中抓手按钮：三竖线把手常显、hover 主题色高亮，左右镜像/满宽内置不变）

## deploy@1.12.0（2026-12-17）换肤坞 hover-intent 防闪动同步
- 页面换肤坞悬停展开改停留式：扫过不展开、停留 180ms 展开、离开 350ms 收起，消除扫过闪动（页面版本 mentor@51）

## deploy@1.11.0（2026-12-17）用户气泡配色优化 + 图标浅色适配同步
- web/mentor.html 回炉 @50（用户气泡渐变底随主题文字色/头像 accent-2/ai-empty 白泡与开关滑块浅色适配/半透明白底 color-mix 全仓替换）

## deploy@1.10.0（2026-12-17）标题栏全宽 + AI 会话抽屉满宽拖拽同步
- web/mentor.html 回炉 @49（hero 全宽吸顶背景条 + hero-in 居中两行布局 + 抽屉可拖满全宽/近满宽吸附/双击手柄切换/满宽手柄内置 + 窄屏适配）

## deploy@1.9.0（2026-12-17）sparkline 气泡防遮挡与图表美化同步
- 页面回炉 @48：tooltip 跟随鼠标防遮挡 + 渐变面积/开盘基准线/halo 美化 + 换肤坞闲时图标化悬停展开 + 分时接口失败重试一次

## deploy@1.8.0（2026-12-17）标题栏两行布局同步
- web/mentor.html 回炉 @47（左品牌右状态徽章第一行 + tab/工具徽章第二行 + 生成时间截短显示 + 窄屏溢出修复）

## deploy@1.7.0（2026-12-17）AI 会话抽屉双侧弹出同步
- web/mentor.html 回炉 @46（抽屉跟随悬浮球侧弹出 + 拖拽方向镜像）

## deploy@1.6.0（2026-12-17）AI 会话排版修复同步 + 补 assets/vendor 资产
- web/mentor.html 回炉 @45（AI 会话排版钩子/代码高亮主题/消息操作栏/抽屉拖拽修复/回到底部按钮）
- 补 web/assets/vendor/（hljs/katex/marked/mermaid/purify + KaTeX 字体）：此前部署版页面代码高亮与公式渲染完全不可用

## deploy@1.5.0（2026-12-17）管理页分区折叠 + 数据健康最近成功时间
- 管理页分区折叠（serve.py `_admin_page` + `_page`）：三大分区 h2 加 .fold-arw 折叠箭头，分区默认展开、点击收起相邻分区（互不影响），reduced-motion 禁动画；`_page` 底部注入通用折叠脚本
- 数据健康 last_success（core/fetch_market.py + core/fetch_cb.py）：成功拉取时输出 HH:MM:SS，本地缓存兑底不写；部署版 signals.json health 段与本地同构
- Playwright 自证：管理页三分区默认展开/单区收起互不影响/再点恢复 + 零 pageerror；文档同步：VERSION 1.4.0→1.5.0

## deploy@1.4.0（2026-12-17）密码可见性切换 + 登录/管理页 emoji 清零 + 管理页表格字段修复
- 密码可见性切换（serve.py `_PWD_EYE`/`_PWD_EYE_SCRIPT` + `_page` 样式）：登录页与设置页三处密码框嵌眼睛按钮（.pwd-eye，SVG 眼/斜杠眼随显隐切换，aria-label 无阻），点击切换 input type 并回焦；样式覆盖全局 button 规则不抢按钮外观
- emoji 清零：登录按钮 🔓 → SVG 锁（rect 锁体 + 锁梁 path + 锁芯圆点）；管理页 h2 🔑🕐📡 → SVG 钥匙/时钟/信号波纹；登录历史 ✅/❌ → 色值 ✓/✗ 文本（与主看板 SVG 图标语言一致）
- 管理页表格字段映射修复：通行码行旧键 expires/code → guest_status 实际返回的 expires_at/suffix（修复每行显示「已过期 · 01-01 08:00」epoch 假数据），通行码脱敏显示 •••• 后两位；活跃会话行 ts → created_at + 固定「访客」角色
- Playwright 自证：登录页 eye 切换 type 往返 + 管理页三表真实数据渲染（脱敏码/生效状态/✓✗ 结果/会话时间）+ 全程零 pageerror；文档同步：VERSION 1.3.0→1.4.0

## deploy@1.3.0（2026-12-17）登录页滑动验证升级 + 上游 HTTPS 证书链修复
- 滑动验证升级（serve.py `_SLIDER_BLOCK` + `_page` 样式）：①轨道填充层 .sl-fill——拖动实时金色渐变填充到滑块中心、验证成功变绿；②滑块图标 ➔ 字符 → SVG 箭头，成功态拼图块淡出放大 + 拼图区边框变绿 + 背景降透明；③键盘可访问——knob tabindex/role=slider/aria，Tab 聚焦后 ←→ 方向键 ±4px 微调（同步 knob/piece/fill）、Enter/Space 提交、focus-visible 内嵌金环；④加载态——换图时拼图区扫描光动画（slScan）兜底网络慢；⑤提示区状态化——拖动/微调中 hint 变色；⑥键盘轨迹合成——真实按键时刻逐点记录，提交时不足 4 点以 20ms 间隔补足、总时长不足 300ms 补末点（后端 _trace_sane 启发式不变）；reduced-motion 全禁用新增动效
- 上游 HTTPS 证书链修复（serve.py）：macOS framework Python 默认 CA 链常缺中间证书导致调用 AI 模型 API 报 CERTIFICATE_VERIFY_FAILED（curl 正常）；新增 _ssl_context() 探测系统证书捆绑（/etc/ssl/cert.pem 与 /etc/ssl/certs/ca-certificates.crt），urlopen 显式传入 context——保持证书验证开启，仅补齐信任链
- Playwright 自证：setup 页初始态/键盘微调 fill 增长 + hint 文案/拖动 piece-fill 同步/失败自动换新 + 零 pageerror；文档同步：VERSION 1.2.0→1.3.0

## deploy@1.2.0（2026-12-17）二级页面风格统一：登录/管理页 + 回测报告页对齐 @37 设计语言
- 登录/管理页（serve.py `_page` 壳）：卡片加 3px 决策核心金左色条；品牌区 fade-in + 卡片 slide-up 入场（cardIn .5s 回弹曲线）；按钮 hover 上浮提亮（ghost/danger 变体独立 hover 态）；输入框 focus 金色柔光圈（0 0 0 3px 半透明）；msg 提示淡入；h2 标题金色联动；reduced-motion 全部禁用
- 回测报告页（core/backtest.py）：引入语义四色变量（--px-acc-info/core/asset/tool，暗/亮主题两套色值与主看板 @37 同源，7 套主题全兼容）；6 张卡片按语义分组——①最大回撤/④风险事件账本=决策核心琥珀金、②净值曲线=资产翠绿、③分年收益/⑥周期统计=信息流青蓝、⑤参数与假设=特色工具紫；色条/标题/图标三联动；卡片 hover 上浮 + 语义色柔光阴影
- 回测报告动效：6 卡入场 stagger（60ms 阶梯 card-in，animationend 后交还 hover）；KPI 总览条 8 数字 count-up 滚动（data-cu 标记 + 前缀 +/− 后缀 %/天/万 保留，easeOutCubic 650ms）；reduced-motion 全禁用
- Playwright 自证 19 项全过（登录/管理页色条与入场与按钮 hover/回测 6 卡语义色与 h2 联动/KPI 滚动到目标值/入场清零/hover 上浮/paper 深色相/reduced-motion/零报错）；文档同步：VERSION 1.1.1→1.2.0

## deploy@1.1.1（2026-12-17）隐私硬门禁 + 改密机制
- **隐私清理**：config.yaml/presets 四套方案（含 _builtin）标的池清为示例标的（510300/000300），移除个人持仓名单与「已持个股」注释；删除 web/.mentor-id（实例 ID 改由服务器首跑自动生成，每部署独立）；全包复核无个人持仓/云信息残留
- **打包纪律**：README 与 SKILL.md 增加「隐私硬门禁」——排除清单（.auth/运行时 data/logs/outputs/.venv/*.parquet/web/.mentor-id/.env）+ 打包前 grep 复核 + 打包后 tar 清单双重复核；维护者规则同步
- **部署目标纪律**：SKILL.md 任务⑤明确部署目标 = 当前使用本 skill 的用户自己的服务器，连接信息逐项向用户索要（附「怎么获取」引导：公网 IP/登录用户/安全组放行/sudo）
- **密码轮换**：systemd 改 EnvironmentFile 方案（.env chmod 600，改密不碰 unit）；升级永不覆盖清单加 .env；新增任务⑦「改部署密码」；部署档案加 password_set_at 字段，密码自检 ≥90 天轻提示轮换
- 文档同步：VERSION 1.1.0→1.1.1；SKILL.md 任务表加「改部署密码」行 + 规则速览云部署条目更新

## deploy@1.1.0（2026-12-16）内部更名去 Pyxis + 打包清理
- pyxis/ 包更名 core/（serve.py import、refresh.py 挂载、回测命令同步）；主密码环境变量 PYXIS_ADMIN_PASSWORD→MENTOR_ADMIN_PASSWORD（已部署用户升级后需同步改 systemd 单元 Environment 行）
- 打包误入的 core/ai_review.py.bak-* 备份文件清理；presets/README/docstring 等文案统一去 Pyxis
- 文档同步：deploy/README.md 环境变量与目录结构更新；VERSION 1.0.0→1.1.0（升级提示机制会在已部署档案上自动提示）

## @26（2026-12-16）手机端适配修复：hero 滚动隐藏位移免疫
- 修复：手机断点（≤640px）hero 为 position static（不吸顶随内容滚动），但 @25 滚动隐藏 JS 仍会加 hd-hide 类 → translateY(-100%) 把标题顶出视野留空白；新增 `.hero.hd-hide { transform: none; }` 断点免疫（手机端标题随内容自然滚走，桌面端交互不变）
- 手机视口自证（375×667 + 390×844 Playwright）：零报错、无横向溢出、锚点导航横滑、网格单列、坞栏不越界、AI 抽屉/参数弹框全屏不超宽、bg-band 正常
- 文档同步：SKILL.md 产物升级节版本戳 @25→@26；CHANGELOG 本条目

## deploy@1.0.0（2026-12-16）云部署工程包 + 一键上云 + 升级提示
- 新增 `deploy/` 部署版完整工程（快照自云部署版私有仓库）：认证外壳 serve.py（主密码 PBKDF2 + 访客通行码 + 滑动拼图 + 防爆破 + 会话管理）+ core 计算链（auth/refresh/ai_review/geoip 等）+ web/mentor.html（与本地版单文件同源，CLOUD 分支）+ assets/vendor 渲染五件套 + scripts/refresh.py + presets 四套方案 + data/holdings.example.csv + ip2region 离线库；运行时数据（.venv/.auth/parquet/logs）不打包
- SKILL.md 新增「云部署」分支：任务⑤首次部署（SSH 直传 + systemd 常驻 + 健康检查验证 + 部署档案落盘）、任务⑥升级部署（代码覆盖，服务器 data/.auth/config.yaml 永不覆盖）；部署档案 `~/.qoder-cn/skills/mentor/deployments.json`
- 升级提示机制：deploy/VERSION 与部署档案静默比对（全时机前置自检），发现已部署版本落后 → 轻提示「说『升级部署』即可」，拒绝本次会话不再提
- 安全约定：主密码与 API Key 只经服务器环境变量、不落明文文件；临时 tar 用完即删；升级不动数据
- 文档同步：SKILL.md 四大任务表加部署/升级部署两行 + 规则速览补云部署条目 + frontmatter 触发词；产物升级节版本戳 @24→@25 修正

## @25（2026-12-16）AI 球入坞栏 + 标题栏滚动隐藏 + 背景移动光带
- 遮挡修复：AI 会话悬浮球从独立 fixed 定位（right/bottom 22px）并入右下坞栏容器末尾（position relative + align-self flex-end + flex none），随按钮列堆叠排列，不再压住导出/导入按钮；手机端 44px 与图标化按钮协调
- 标题栏交互（对齐锦囊）：hero 吸顶栏下滑过阈值（滚动 >80px 且增量 >6px）translateY(-100%) 滑出、上滑（增量 <-6px）立即呼出、回顶（≤16px）强制显示；rAF 节流 + passive 滚动监听；prefers-reduced-motion 关闭过渡动画
- 背景氛围（对齐锦囊）：新增 bg-band 移动光带层（150px 渐变光带 11s 自上而下循环缓扫，color-mix 取主题色），与既有网格/星点/光晕/扫描线合成五层科技氛围；reduced-motion 关闭动画
- 云部署兼容分支（页面单文件同源，本地版行为不变）：页面新增 CLOUD 检测（部署版 serve.py 注入 mentor-role meta 触发）——AI 会话走服务端（GET api/ai/models 模型清单来自 config.yaml ai.models、GET/POST api/ai/chats 会话历史按登录主体存 data/ai_chats/、POST api/chat SSE 转发+多模型降级），模型管理入口隐藏；本地版无此 meta 走 data/ai.json 原逻辑
- 文档同步：SKILL.md AI 会话节升 @25 + 规则速览补标题栏/背景条目；CHANGELOG 本条目

## @24（2026-12-16）AI 会话：多模型配置 + 自动降级 + SSE 流式 + 富内容渲染
- AI 会话抽屉：右下角悬浮球（脉冲光环）→ 右侧 480px 抽屉（头部模型下拉+状态提示 / 会话历史下拉 / 消息区 / 输入区）；多会话管理（历史切换/新建/删除/清空/改名，首条消息前 24 字自动命名）；消息操作（复制 Markdown 原文/删除单条）；Esc 停止、生成中按钮变「停止」、贴底跟随滚动（用户上滚不打扰 + 「回到底部」按钮）
- 多模型配置：新 data/ai.json（契约 4.9，PUT 白名单第七文件）；模型管理弹框支持多模型增删改、启用/停用开关、拖拽（或 ↑↓ 按钮）调整顺序 = 自动降级顺序、七套常用预设一键填充（OpenAI/DeepSeek/Kimi/通义千问/智谱/Ollama 本地/硅基流动）、「保存并测试连通」；默认使用可选「自动（逐个尝试自动降级）」或指定固定模型
- 服务端自动降级：serve.py 新增 POST /api/chat——OpenAI 兼容上游 SSE 流式转发（零依赖 urllib），enabled 模型按序尝试（连接失败/HTTP 错误/超时自动切下一个，已试清单随 error 事件回报），输出 2MB 截断保护，请求体 1MB 限制；页面展示降级提示条（⚠ 首选模型不可用，已自动切换「XX」，随消息持久化）
- SSE 流式专业输出：start/delta/done/error 四事件；流中节流实时渲染（80ms）+ 流式光标闪烁，流结束完整重渲染（公式/图表此时补齐）；模型名标注在消息 meta
- 富内容渲染五件套本地化（零 CDN，assets/vendor/ 5.1MB 含 5 份 LICENSE）：marked（Markdown GFM）+ DOMPurify（XSS 消毒，script/onerror 清除）+ highlight.js（esbuild 打包 core+18 语言，自写暗色主题配色 + 代码块 macOS 三圆点头 + 语言标签 + 一键复制）+ KaTeX（行内 $…$ 与块 $$…$$，含 fonts）+ Mermaid（```mermaid 图，白底容器适配暗色主题，defer 加载用时检测）；嵌套列表/有序无序/表格（横向滚动容器+斑马纹）/任务列表/引用/图片全支持
- 输入交互：Enter 发送/Shift+Enter 换行/Esc 停止/中文输入法 isComposing 防误发/输入框自动增高（上限 5 行）/四个快捷提问胶囊；「带上持仓/信号/行情上下文」勾选 → 前端拼装 system 消息（数据只在本机）；免责声明常驻输入区
- 文档同步：data-contract.md 补 4.9 ai.json 契约（含 /api/chat SSE 协议）；SKILL.md 加「AI 会话」任务分支 + 规则速览 + 触发词；usage-guide 补 AI 会话节；CHANGELOG 本条目

## @23（2026-12-16）情景试算器 v2：情景预设三档 + 七款分析工具 + 试算快照
- 情景预设：试算弹框新增三档胶囊（🐻保守间距×1.5 / ⚖️中性配置值 / 🐂乐观×0.75），一键改间距即时重算（simBaseStep = config.grid.grid_step，预设为倍率），选中态高亮
- 七款分析工具（sim-tools 胶囊区，主输入变化实时联动重算，select 走 change 其余走 input）：📦分批建仓（总资金/批次数/等额或等量打法 → 批次表+平均成本+回到锚点收益）/ 📉回撤测算（-5%/-10%/-20% 三档：价格/浮亏/触发补仓档数/摊薄成本+止损线提示）/ 📈止盈规划（持有股数+三档卖出比例校验合计 100% → 分批 vs 持有到 +30% 对比）/ ➕加仓摊薄（现有成本/数量/现价/目标成本 → 需补股数+分档补仓点资金表）/ 🗓年化折算（持有天数 → 各情景年化）/ 🌡敏感度热力（3×3 矩阵：间距×0.8/1.0/1.2 × 档位±1 往返收益均值，「当前」格标记）/ 🖼快照对比
- 试算快照：新 data/simulations.json（PUT 白名单第六文件，serve.py 校验 version+list 数组+symbol 六位数字，写前自动备份）；弹框底部「💾 存为快照」留档本次试算（时间/标的/买入价/金额/间距/档位/止损价/往返均值），快照对比工具横向看历史试算、可删除；导出导入备份加 simulations 段（旧备份缺段跳过）；页面加载缺失/损坏时用空清单兜底（无种子文件）
- 页面基建：state 加 sims 与 loadAll 并行加载 simulations.json；openSim 重置情景预设/活动工具/工具输出区；@23 JS 块自带 $$ 快捷函数（querySelectorAll 数组化，不依赖外部定义）
- 文档同步：data-contract.md 补 4.8 simulations 契约；SKILL.md 情景试算节升 @23（触发词加「情景试算器」）+ 规则速览同步；usage-guide 补新功能条目；serve.py 白名单/校验/错误提示加 simulations.json；CHANGELOG 本条目

## @22（2026-12-16）因子打分卡 + 关注池 + 情景试算器 + 信号复盘助手
- 因子打分卡：新数据区块 0.6（10 区块起）；refresh.py 新增 _factor_for/_load_factors（akshare 乐咕乐股 stock_a_indicator_lg 拉 PE/PB/股息率历史序列，免费源免登录、JSL_COOKIE 未配不阻断），打分口径 = PE/PB 自身历史分位越低分越高、双因子平均（score + S/A/B/C/D 五级），标的池+关注池的 stock 参评（ETF/指数不参评），拉取受阻进 factors.warnings 降级展示；页面 fa-grid 卡片（等级徽章/分数/PE/PB/股息率/分位/现价涨跌）+ 统计徽章
- 关注池：新 data/watchlist.json（PUT 白名单第五文件）+ 页面「关注」按钮弹框 CRUD；三级标的体系「持仓 ⊂ 关注池 ⊂ 标的池」；refresh.py fetch_list = targets ∪ watch 去重，关注池并入行情/因子/阶梯预览但不产生买入信号；行情快照表格对关注池标的打「👁 关注」徽章；导出导入备份加 watchlist 段（旧备份缺段跳过）
- 情景试算器：页面「试算」按钮弹窗（纯本地计算零行情依赖，不落盘）；选标的（标的池+关注池+持仓并集，换标的自动带最新收盘）→ 买入价/每档金额/间距/档位 → 三块实时输出：档位成交表（下买价/上卖价/往返收益，公式与引擎同源）+ 区间收益矩阵（±20% 情景价 → 市值/盈亏额）+ 风控红线（止损价/网格最下档）
- 信号复盘助手：信号卡「历史 N 份」徽章升级为可点击按钮 → 「信号复盘」弹窗（KPI：买点总数/跟了会赚/跟了会亏/命中率 + 按标的命中率表 + 历史快照清单）；命中率口径 = 快照 buy 信号参考价 vs 当前现价（> 赚、< 亏、= 平不计分母）；新增 resources/review.md 对话复盘模板（同口径三节输出 + 口径红线：不预测未来/不展开投资建议/禁止编造数字）
- 文档同步：data-contract.md 补 4.6 watchlist 契约 + 4.7 历史与复盘口径 + 4.3 factors 字段；SKILL.md 加复盘/试算任务分支与规则速览；usage-guide 补新功能条目；CHANGELOG 本条目

## @21（2026-12-16）信号新鲜度警示 + 持仓空闭环 + 信号历史积累 + JSL_COOKIE 通道 + 信号解读模板
- 新鲜度警示：状态栏「生成 xx」按天数变色（>3 天黄、>7 天红并附天数徽章与悬停提示），旧信号不再当「正常」看；`freshDays` 解析失败静默不误报
- 持仓空提示闭环：标的池已配但持仓为空时，组合总览空态附「标的池已配 N 个——回填持仓后组合/风控才生效」
- 信号历史积累：serve.py 刷新成功后把 signals.json 快照滚动留档 outputs/history/（留 20 份，同 generated_at 去重）+ 维护 outputs/history.json 清单；刷新失败不归档；页面信号卡徽章显示「历史 N 份」
- JSL_COOKIE 通道：user-config.md 加 `JSL_COOKIE` 字段；serve.py 页面刷新通道读配置透传子进程、refresh.py 助手代跑通道读配置入 os.environ，计算核心 fetch_cb 双通道都能拿到集思录 cookie（转债全量双低数据前置条件）；cookie 只存本地不出网
- 信号解读模板：新增 resources/signal-interpreter.md（四段结构：是什么/为什么/风险提示/落地建议 + 新鲜度自检 + 只解释不替代纪律，与云版 ai_review 同构）；SKILL.md 加「信号解读」任务分支，usage-guide 提示词速查补「分析一下 XX / 解读下今天的信号」
- 文档同步：usage-guide「8 区块」→「9 区块」（补大盘行情）并补转债 cookie 说明；refresh-guide 补 JSL_COOKIE 节与信号历史留档步骤；SKILL.md 配置字段清单补 JSL_COOKIE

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
