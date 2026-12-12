# 用户配置（升级技能时本文件不会被覆盖）

> 你的个人配置全放在这里。skill-forge 升级技能时官方只更新 SKILL.md 与 resources/，
> 本文件始终保留你的版本——落盘目录、格式、角色画像、自定义模板放心改。
> 官方升级若带来新配置点，会另存 `user-config.upstream.md` 对照文件到同目录，
> 你按需查看并手动合并新配置点到本文件。


## ⚙️ 默认配置（用户可手动修改；临时口头要求永远优先）

```yaml
DISK: true                     # 是否落盘写文件；false = 默认只在对话输出，不写文件不开浏览器
CONFIG_VERSION: 7              # 配置结构版本：skill 升级时若配置结构变化会递增；AI 每次执行前对比 SKILL.md「配置版本机制」节声明的当前版本，不一致时按 SKILL.md 的迁移规则处理（先备份本文件为带时间戳 .bak，再迁移，最后对话告知用户）
FORMATS: [md, txt, html, content-png] # 落盘哪些格式（数组，可删减/增，如 [md, html] / [md, txt, html]（不截图）；content-png = 整页内容区截图（头部标题卡片 + 本周概览卡片与本周任务进度/下周计划/风险阻塞点分节卡片整体截出，头部卡片必须带上），删除该项即不截图；不影响对话中的 md 正文输出）
LAUNCH: artifact        # skill / artifact / none
OUTPUT_TYPE: weekly     # 产物类型

DIR: ~/reports                  # 落盘根目录：macOS/Linux 写 ~/xxx（$HOME 亦可），Windows 写 %USERPROFILE%\xxx（~ 亦可）；绝对路径均可；AI 执行时按当前系统展开 ~；自动按当周最后一天建子目录；目录不存在时回退用户主目录下 reports
OPEN_HTML: true                # 落盘后是否自动用浏览器打开 html（FORMATS 不含 html 时忽略）
THEME: tech                    # html 页面主题：tech 深蓝科技（默认）/ biz 浅色商务 / mono IDEA 黑亮 / light IDEA 白亮 / warm 温暖渐变；生成时写 <html data-theme="THEME值"> 定默认，页面右下角换肤坞五色点随点随换（浏览器本地记忆（键按页内嵌唯一 ID 隔离、多份产物互不串台、改名/移动目录记忆不丢；生成时头部写 `<meta name="weekly-id" content="<UUID>">`，每次新 UUID），?shot 截图模式自动隐藏，打印隐藏）
TEMPLATE: default              # 报告模板（模板名）：default = 内置四段式（本周结论 + 本周任务进度/下周计划/风险阻塞点）；写 user-templates/ 或 templates/ 下的其他模板名即用该模板（查模板顺序 user-templates/{名}.md → templates/{名}.md → default 兜底）；口头临时指定模板仅当次生效
ROLE: 全栈开发工程师            # 岗位（职业方向）：工作单元/量化指标/节奏条/风险话术按岗位词条走；说「以 XX 的身份写」当次临时；说「以后默认用 XX 角色 / 我的职业是 XX / 我的主要工作是 XX」永久更新
POSITION: 工程师                # 职位（职级）：工程师/组长/主管/经理/总监/高管——报告视角与颗粒度按职位词条走（执行细节→团队管理→战略绩效）；说「我是 XX 经理 / 我是 XX 总监」永久更新
INDUSTRY: 互联网                # 所在行业：业务术语/指标口径/里程碑主题/风险话术按行业词条走；说「我在 XX 行业 / 我们做 XX 的」永久更新；说「以 XX 行业的视角写」当次临时
COMPANY_TYPE: 民企              # 企业性质：国企/民企/外企/事业单位/政府机关——话术风格与风险表述按性质词条走；说「我们是国企 / 我们是事业单位」永久更新
COMPANY_SIZE: 中型             # 公司总体规模：小型（≤50人）/中型（50-500人）/大型（500人+）——组织语境按公司规模词条走（一人多岗快速决策→跨部门制度流程）；说「我们公司 XX 人」永久更新
COMPANY_NAME: ''               # 公司名称（可选，默认空）：用于收集台标题/报告署名等个性化场景；说「我们公司叫 XX」永久更新；不填不影响生成
TEAM_SIZE: 小型                 # 团队规模：小型（≤10人）/中型（10-50人）/大型（50人+）——管理动作与协作术语按规模词条走；说「我管 XX 人 / 我团队 XX 人」永久更新
WEEK_END: friday               # 周结束日（当周最后一天）：friday = 每周五（默认）；可改 sunday = 每周日、saturday 等；周范围、落盘子目录名均按该天日期
CONFIRM: never                 # 落盘前确认：never = 直接生成落盘不确认（默认）；text = 纯文字整理模式先出效果确认后再落盘；always = 任何方式生成都先确认；临时说「先看看效果」当次先确认、说「不用确认」当次跳过
DATA_SOURCES: []               # 数据源清单（升级不覆盖；AI 每次生成前 Read 本文件按此清单收集；空清单 = 只按会话/文字内容生成）。本清单是数据源唯一配置落点：resources/data-collection.md 只是收集机制说明（随升级覆盖），别把数据源写在那里。每项：name 唯一名称 + type 类型 + 路径。三种类型示例（把下方 # 注释示例改成你的真实数据源后填入上方数组；未知 type（拼写错误）忽略该项并在生成时一句话提示，不中断）：
  # - name: 主项目仓库          # 名称：唯一 key（重名视为同一数据源；口述「只聚合 xxx」按 name 匹配）
  #   type: git                # git = 代码仓库（git log 聚合提交；路径不存在/非代码仓库时静默跳过）
  #   mac: ~/Projects/main-app  # macOS 路径（绝对路径或 ~ 开头）
  #   win: D:\Projects\main-app # Windows 路径；「-」= 该系统不存在，自动跳过
  # - name: 周例会纪要
  #   type: file               # file = 普通文件/目录（文件 Read 全文、目录逐个 Read 文本文件，二进制跳过；路径无效静默跳过）
  #   mac: ~/Documents/meeting-notes.md
  #   win: -
  # - name: 数据接口
  #   type: remote             # remote = 远程网络源（只需 url 字段忽略 mac/win；AI 联网拉取内容提取要点；失败静默跳过不阻塞；仅收集时联网，HTML 产物仍零外链）
  #   url: https://example.com/data.json
```

> 临时口头要求（仅对当次生效，不修改上方配置）：说「不落盘/别写文件」→ 当次 DISK=false；说「写到桌面/存到 ~/report（macOS）或 D:\report（Windows）」→ 当次改用该 DIR；说「只要 md / 只出 html / 只要内容区截图」→ 当次只落指定格式；说「这次不截图」→ 当次不生成内容区截图；说「只要截图/重新截个图」→ 当次只对现有 html 执行内容区截图（不重新收集数据、不重写 md/txt/html 内容文件）；说「别开浏览器」→ 当次 OPEN_HTML=false；说「这周按周日收尾/这周算到周日」→ 当次 WEEK_END=sunday（当次周范围与目录名跟随）；说「这次按 XX 模板来」→ 当次临时换模板（不改配置；XX 为模板名，先查 user-templates/XX.md 再查 templates/XX.md，都找不到则按口述结构当次生成）；说「把这段结构存成 XX 模板」→ 写入 user-templates/XX.md（不改 TEMPLATE）；说「以后都用这个模板」→ 写入 user-templates/（文件名取口述模板名，未给则 custom.md）并把 TEMPLATE 改为对应名（永久生效）；说「有哪些模板/模板列表」→ 列出 templates/ 与 user-templates/ 下的模板名清单；说「先看看效果/先出效果再落盘」→ 当次先出效果确认后再落盘；说「不用确认/直接落盘」→ 当次跳过确认直接落盘。说「页面用浅色商务主题/浅色主题」→ 当次 THEME=biz；说「以后默认用暖色主题」→ 永久改 THEME=warm。

## 📝 用户模板（user-templates/ 目录，升级永不覆盖，用户可自由增删改）

自己的模板放同目录 `user-templates/`：一个模板一个 .md 文件，**文件名即模板名**（如 custom.md → TEMPLATE: custom）；模板文件只写段结构与条目格式，未写明的细节（中文顿号序号、生成时间行、落盘行为、HTML 样式）沿用默认规范。写法与示例见 `user-templates/README.md`；旧版「📝 自定义模板」节的内容在 v4→v5 升级迁移时自动写入 user-templates/custom.md（见 SKILL.md「配置版本机制」节）。

---
> 更多用法见 SKILL.md 的「生成流程」与 resources/ 分册。
