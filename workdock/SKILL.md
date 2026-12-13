---
name: workdock
description: 船坞（workdock）个人 AI 工作台技能：生成并维护本地单文件工作台壳页面（dock.html），一个薄壳 + 顶部/侧边可切换标签栏 + 右侧内容标题栏（当前模块名 + 新建/市场/主题/布局/数据，手机端收成「汉堡 + 标题 + 图标按钮」的 app bar；「数据」含导出当前台/导出全部/导入 zip/备份与恢复）+ 单 iframe 主区 + 模块市场，把用户装过的技能、自托管的工具、常看的网页挂成可切换的标签页。壳 skill-agnostic 只认「挂哪个 URL / 归哪一类 / 装没装」，不绑定自有技能；数据契约 data/dock.json（主配置）+ data/registry.json（全局模块目录，url 四类来源：本地相对路径 / 本机端口 / 自托管服务 / 公网只读外链）+ data/templates/*.json（内置职业模板 default/dev/product/writing/invest/ops/marketing/sales/hr/finance/design）+ data/user-templates/*.json（用户自定义，升级永不覆盖）+ data/workbenches/*.json（每个工作台实例一份 installed 选装清单）。多工作台实例 + 职业模板冷启动 + 按需装卸，一人可开多个工作台互不干扰；模块间数据打通走数据契约 + postMessage，不把业务数据耦合进壳。当用户说「工作台 / 船坞 / 个人工作台 / 建工作台 / 打开工作台 / 加个模块 / 卸个模块 / 新建工作台 / 切换工作台」，或询问船坞用法（船坞怎么用）时使用。
artifact-template: resources/reference.html
artifact-stamp-prefix: dock
allowed-tools: Read, Write, Bash, Grep, Glob
---

# 船坞（workdock）· 个人 AI 工作台

本地单文件工作台技能：**薄壳 + registry + 装卸 + 多工作台模板**。壳页面纯 HTML、数据多份 JSON 本地读写，页面与数据严格分离，页面永远可从 resources/reference.html 重建。壳只认 `{key, title, url, category}`，不绑定自有技能。

## 四大任务（先辨场景，选对分支）

| 用户意图 | 常见说法 | 走哪支 |
|:---|:---|:---|
| 初始化 | 建工作台 / 生成船坞 / 装个个人工作台 | 任务① |
| 维护 | 加模块 / 卸模块 / 加个工具 / 备份 / 这个字段什么意思 | 任务② |
| 打开 | 打开工作台 / 打开船坞 | 任务③ |
| 问用法 | 使用说明 / 怎么用 / 能干什么 | usage-guide.md 原样输出 |

## 执行流程

**第 0 步（固定）**：读用户配置 → 先 Read 同目录 `user-config.md`（DIR/PORT/THEME/LOGO/CONFIG_VERSION）。

**版本自检（静默前置，全时机）**：每次调用本 skill 先静默比对——读目标页面 `dock.html` 版本戳（`<meta name="sf-template" content="dock@N">`）、`modules/*.html` 的版本戳（壳与模块共用同一 `dock@N`）与 reference.html 当前版（读 resources/reference.html 的 sf-template meta 值），三者任一低于当前版即视为旧版；零网络、不碰数据；结果只影响提示不影响执行，版本旧也绝不拒绝本次任务。提示分场景：打开场景主动问（起服务前 AskUserQuestion：A 升级后打开（推荐）——走回炉流程、沿用原页 dock-id meta 值、数据文件一概不动；B 直接打开旧版——本次会话不再询问；附更新点 2-5 条；问题文案末尾附一句：选「直接打开旧版」也没关系，之后想升级随时复制「升级船坞页面」发给 AI 即可（页面换新、数据不动；想升所有旧版就说「升级所有旧版船坞页面」，指定目录就说「升级 <目录> 的船坞页面」））；维护/取用场景照常执行、收尾轻提示——标准文案：「📦 船坞页面还是旧版（@N，当前 @M）。想换新的话，复制下面这句话发给 AI 即可（页面换新、数据不动）：」，随后用代码块输出 `升级船坞页面` 供一键复制（想升本地所有旧版就说「升级所有旧版船坞页面」，只升某目录就说「升级 <目录> 的船坞页面」）；用户拒绝过升级则本次会话静默。用户只说「升级船坞」未指明对象 → 一句话确认：升级本地页面还是技能包（技能包升级走 skill-forge 安装器）。

### 任务① 初始化（建工作台）

1. **问清部署模式（3 选 1）**：AskUserQuestion 问「你想怎么组织工作台目录？」——① **聚合模式**（推荐个人使用）：一个 DIR，壳共享，多工作台数据隔离（现状）；② **子目录模式**：每个工作台一个子目录，壳共享但数据独立；③ **独立目录模式**：每个工作台完全独立目录（壳+数据全独立），适合给不同人用/跨电脑迁移。用户已明说「建在同目录」则跳过本步。
2. **问清目录位置**：按部署模式分别引导——
   - **聚合模式**：默认用 user-config.md 的 DIR（如 `~/MyWork/workbench`），问用户「建在这里可以吗？还是你想换个目录？」（用户口头指定目录永远优先；默认目录不存在时才问）
   - **子目录模式**：问用户「根目录放哪？」（默认 `~/MyWork/workbench`），再问「第一个工作台的子目录名叫什么？」（如「研发台」「健身台」）
   - **独立目录模式**：问用户「第一个工作台放哪？」（给完整路径，如 `~/MyWork/workbench/研发台`），再问「第二个工作台放哪？」
   - **必要时给示例**：用户不确定时给 2-3 个常见路径示例（如 `~/MyWork/workbench/`、`~/Documents/dock/`、`/Volumes/外置盘/工作台/`），说明「带空格的路径要加引号，如 `~/My Work/工作台/`」
3. 生成壳页面与内置模块（**按实例做，不是按全局做**：聚合模式做一次；子目录/独立模式对**每个工作台目录各做一次**——每个实例一份壳 + 一个端口，壳多份不影响数据，因为数据单元只看 `<key>`）：拷 `resources/reference.html` → `<DIR>/dock.html`、`resources/modules/` → `<DIR>/modules/`、`resources/assets/` → `<DIR>/assets/`；用 Bash 在 dock.html `<head>` 内注入全局唯一内嵌 ID `<meta name="dock-id" content="<UUID>">`（UUID 用 `python3 -c "import uuid;print(uuid.uuid4())"` 生成标准 v4，禁止手写；落盘前顺扫 `<DIR>/` 下 dock 命名的 html 读 id meta 查重，撞号重掷；多实例各自独立 ID，互不影响）。
4. 建数据：`<DIR>/data/dock.json`（主配置，含 `active_workbench` + `workbenches` 索引）、`<DIR>/data/registry.json`（全局模块目录，内置 todo/notes/daily/collector/links/habits/invest/budget/crm/design + 可选集成 mentor/pouch）、拷 `resources/templates/` → `<DIR>/data/templates/`（内置职业模板 11 份）、`<DIR>/data/user-templates/`（空目录）、`<DIR>/data/workbenches/default.json`（默认工作台实例）。字段与默认值见 resources/registry-spec.md、resources/template-spec.md。
   - **聚合模式**：一个实例（ROOT=`<DIR>`），多台数据都在 `<DIR>/data/workbenches/`，壳一份
   - **子目录模式**：每个子目录是**独立实例**（ROOT=`<DIR>/<workbench-name>`），各自一份壳与 `data/`；同一实例内仍可多台
   - **独立目录模式**：每台一个实例（ROOT=`<DIR>/<workbench-name>`，含 dock.html + modules/ + data/），完全隔离，适合给不同人/跨机迁移
   - **硬规则：数据单元与部署模式无关**——不管哪种模式，一个工作台永远是两件套：`data/workbenches/<key>.json`（元信息）+ `data/workbenches/<key>/`（该台业务数据）。模式只决定「有几个实例、壳放在哪」，不改变单元内部结构。因此备份、导出、导入一律以 `<key>` 为单位，多个目录并存也不串数据（key 是 UUID v4，不同实例各自生成，天然不撞）
4. 起服务并打开：`python3 scripts/serve.py <DIR> <PORT>`（默认 8777，占用则顺延；默认 127.0.0.1 仅本机，用户要手机/局域网多设备直连时传 `0.0.0.0` 并设 `DOCK_TOKEN=<令牌>` 环境变量开鉴权）→ 按平台打开浏览器访问 `http://localhost:<PORT>/dock.html`。
5. 收尾告知：告诉用户「点右上角『新建』走向导一步步搭工作台（向导内置职业模板一键预选，或说『新建工作台 / 帮我搭个工作台』由我引导搭建）；每个工作台的数据独立存放（data/workbenches/<key>/），多台互不混淆」；并说明 file:// 直开会被浏览器拦 JSON 读取，务必走 HTTP 服务。

### 任务② 维护（加模块 / 卸模块 / 新建工作台 / 备份 / 答疑）

- **装卸优先走页面**：模块市场（新标签页打开）列 registry，装/卸经 postMessage 联动写回当前台的元信息 `data/workbenches/<active>.json`（该台的业务数据在同名目录 `data/workbenches/<active>/` 下），用户刷新即见。助手不代劳页面能做的。
- **新建工作台**：两条路——① 用户点右上角「新建」打开向导 `modules/wizard.html`（三步：选模块（内置职业模板一键预选）/ 命名与外观 / 生成），自动写 `data/workbenches/<key>.json` 并在 `data/dock.json` 的 `workbenches` 数组追加 `{key,name}`（写回后经 postMessage 通知主壳刷新，助手不代劳）；② 用户说「新建工作台 / 帮我搭个工作台 / 开个 XX 台」时，助手在 AI 对话框按下面 runbook 引导（不再默默代笔）：
  1. **问清画像（尽可能全面）**：AskUserQuestion 一次问四点——① **职业/身份**（研发 / 产品 / 运营 / 市场 / 销售 / 人事 / 财务 / 设计 / 投资 / 写作 / 其他）；② **主要工作内容**（让用户一句话描述，或给常见项 multiSelect：写代码、写文档、管项目、管客户、管钱、做数据、做设计、内容创作）；③ **个人兴趣/生活场景**（multiSelect：健身运动 / 阅读学习 / 投资理财 / 旅行记录 / 美食烹饪 / 摄影 / 手账日记 / 副业创作 / 育儿 / 其他——这决定工作台是「工作台」还是「生活台」或「混合台」）；④ **最想解决的功能**（multiSelect 列 registry 模块：待办 / 便签 / 日报 / 采集 / 书签 / 习惯 / 持仓 / 记账 / 客户 / 交付 / 市场）。用户已明说用途（如「开个投资台」「开个健身台」）则跳过本步直接定位。
  2. **评估并推荐（专业维度，不只是套模板）**：
     - **模块推荐**：据画像匹配内置模板（见 `resources/template-spec.md` 的职业→模板映射，11 个：default/dev/product/writing/invest/ops/marketing/sales/hr/finance/design），或自由组合；回显评估结论（「你像是 X 角色、日常 Y、兴趣 Z，建议装这些模块…」）让用户确认或增删。**个人兴趣场景推荐**（按业内习惯）：① **健身运动台** → 推荐习惯（训练打卡）+ 待办（课程安排）+ 便签（饮食记录）+ 采集（灵感动作）；② **阅读学习台** → 推荐便签（读书笔记）+ 书签（藏书清单）+ 习惯（每日阅读）+ 采集（灵感摘录）；③ **投资理财台** → 推荐持仓 + 记账 + 日报（每日复盘）+ 采集（财经资讯）；④ **旅行记录台** → 推荐采集（行程素材）+ 便签（旅行攻略）+ 待办（签证/预订）+ 书签（目的地收藏）；⑤ **美食烹饪台** → 推荐便签（菜谱收藏）+ 采集（餐厅灵感）+ 待办（食材采购）+ 习惯（每周下厨）。
     - **布局推荐（layout）**：不只 top/side 二选一，按场景推荐——① **top 顶栏**：模块 ≤4 个、快速切换、信息密度低（默认推荐）；② **side 侧栏**：模块 ≥5 个、长时间停留、需要分类导航（如投资台、设计台、生活台）；③ **混合布局**：上 top + 左 side（主区放核心模块，顶栏快速切常用，侧栏分类导航）——适合模块 ≥6 个的复杂场景（如「工作+生活混合台」）。专业判断：研发台/投资台推荐 side（多模块），写作台/运营台推荐 top（少模块快切），健身台/阅读台推荐 top（少模块专注），混合台推荐混合布局。
     - **主题推荐（theme）**：19 套内置主题按「场景情绪」分组推荐——① **专注编码**（tech 深蓝科技 / ink 墨黑 / midnight 午夜）：低饱和、高对比、减少视觉干扰；② **创意写作**（paper 暖纸 / rose 玫瑰金 / violet 霓虹紫）：柔和、有情绪、不刺眼；③ **数据报表**（classicblue 经典蓝 / ocean 海蓝 / biz 商务）：冷静、专业、长时间看不累；④ **轻松日常**（mint 薄荷 / nordic 北欧原木 / coral 珊瑚橙）：明亮、温暖、低压力；⑤ **运动活力**（coral 珊瑚橙 / violet 霓虹紫 / mint 薄荷）：高饱和、有活力、适合健身/运动场景；⑥ **阅读沉浸**（paper 暖纸 / ink 墨黑 / nordic 北欧原木）：低刺激、模拟纸质、适合长时间阅读。回显时给 2-3 套最接近的主题让用户选，不只套模板默认值。
     - **交互风格推荐**：① **快捷键优先**（Ctrl+1/2/3 切模块、Ctrl+K 命令面板）：研发/产品推荐；② **拖拽优先**（模块卡片拖拽排序）：设计/运营推荐；③ **点击优先**（大按钮、少快捷键）：销售/人事/健身推荐（运动场景键盘手冷）；④ **滑动优先**（手机端手势滑动切模块）：旅行/生活台推荐（手机用得多）。回显时说明哪种交互最适合用户场景。
     - **整体风格预设（style）**：不只配主题色，还要推荐「整体视觉风格」——① **玻璃拟态**（半透明 + backdrop-filter blur + 光晕）：创意/设计推荐，好看但性能稍弱；② **极简扁平**（纯色块 + 无阴影 + 高对比）：研发/数据推荐，性能最好；③ **卡片化**（圆角 + 阴影 + 悬浮）：通用，平衡好看和性能；④ **数据仪表盘**（图表为主 + 紧凑布局 + 小字号）：投资/财务推荐，信息密度高。回显时给 2-3 套风格让用户选。
     - **模块视图选项**：常用模块提供多种视图让用户选——① **todo 待办**：列表视图（紧凑快速）/ 看板视图（拖拽排序）；② **notes 便签**：卡片视图（默认）/ 分栏视图（左右分屏）；③ **collector 采集**：列表视图 / 瀑布流视图（适合图片素材）。回显时问用户「这个模块要列表还是看板？」
     - **默认仪表盘页（必装）**：每个工作台默认带一个仪表盘首页——包含 4 个数据卡（今日待办数 / 已完成数 / 连续打卡天数 / 采集素材数）+ 今日待办列表 + 最近便签 3 张。仪表盘不是独立模块，是壳页面的 landing 区，用 dock.html 内嵌渲染（不走 iframe）。数据从 `data/workbenches/<key>/todo.json`、`notes.json`、`habits.json` 实时读取。
     - **主题切换器（默认带）**：顶栏右侧必带主题切换按钮（🌙/☀️/🖥️ 三态：dark / light / auto 跟随系统），切换时写 `data/dock.json` 的 `theme` 字段，壳页面读这个字段切 CSS 变量。19 套内置主题通过 `?theme=xxx` 参数或顶栏下拉选择。
     - **精选 5 套默认主题（首屏可见）**：不把 19 套全列在首屏，而是精选 5 套「好看且风格各异」的作为首屏默认主题色板——① **科技蓝**（classicblue）：冷静专业，研发/数据默认；② **暖纸金**（paper）：柔和护眼，写作/阅读默认；③ **薄荷绿**（mint）：清新活力，健身/生活默认；④ **墨黑**（ink）：高对比，长时间编码默认；⑤ **珊瑚橙**（coral）：温暖活泼，创意/设计默认。其他 14 套通过「更多主题」按钮展开。
     - **亮暗模式双套适配（必做）**：每套主题必须提供 dark + light 两套色值，不是只靠 CSS 变量反色——比如科技蓝 dark 用 #1f6feb 主色 + #0d1117 背景，light 用 #1f6feb 主色 + #f6f8fa 背景；暖纸金 dark 用 #d4a574 主色 + #2b1810 背景，light 用 #d4a574 主色 + #fdf6e3 背景。顶栏 🌙/☀️/🖥️ 三态切换时整套色值切换（背景/卡片/边框/文字/阴影全部联动），不是只改背景明暗。用户自定义主题同样必须提供 dark/light 两套色值。
     - **图标规范（必做）**：① **禁用 emoji 当图标**（⚠️/📦/🗑️ 这些）——全部用 SVG 图标；② **免费图标库**：Lucide（推荐，2000+ 免费 SVG）或 Heroicons（免费）；③ **风格统一**：全部用 1.5px 描边（线性图标），不要填充式；④ **颜色联动**：图标色用 currentColor 跟随 CSS 变量，切主题时图标自动变色；⑤ **弹框/按钮/下拉箭头**：不用原生（select 原生箭头/按钮原生边框/弹框原生灰色），全部自定义 SVG 替换。
     - **标题栏右侧五个按钮（真实 UI，别描述成「设置下拉」）**：「＋ 新建」打开工作台向导；「▦ 市场」新标签页打开模块市场；「◐ 主题」打开主题面板（19 套，按使用场景命名，末尾附自定义主题）；「▤ 布局」在顶栏/侧栏两种布局间切换；「◫ 数据」打开数据菜单——导出当前工作台（`/export?workbench=<key>`）、导出全部数据（`/export-all`）、导入数据包（`/import?conflict=replace|new`）、备份与恢复（`/backups` 列表 + `/restore` 单文件回滚）。主题面板点遮罩关闭（**不支持 Esc**）。
     - **跳转与返回交互**：① **外链新窗口打开**——links/collector 模块里的外链（http/https 开头）必须 `target="_blank"` 新窗口打开，不能 iframe 内嵌；② **新窗口打开的模块**（模块市场/新建向导）保持 `window.open(..., "_blank")`，用户在新窗口完成后自动关掉回主壳；③ **返回仪表盘按钮**——每个模块页（todo/notes/daily 等）顶栏左侧必带「← 返回仪表盘」按钮，点击切回 iframe 的 landing 区；④ **顶栏 tab 高亮**——当前在哪个模块，顶栏对应 tab 必高亮（`.tab.on`），用户一眼知道自己在哪。
  3. **回显确认**：回显「名称 / 类型（工作台/生活台/混合台）/ 主题（2-3 套备选）/ 布局（推荐理由）/ 模块清单 / 交互风格」给用户最终确认；重名提示——`name` 与已有工作台同名时提醒「同名工作台将创建为数据独立的新台，建议换名以便区分」，用户坚持同名也允许（key 独立、数据不串）。
  4. **落盘**：key 用 UUID v4（`python3 -c "import uuid;print(uuid.uuid4())"` 生成标准 v4，禁止手写；key 只作唯一标识、删除不复用，`name` 才是显示名）。**落盘前值域校验**（任一不过则停写并告知）：theme 须在内置 19 套主题或 `data/custom-themes.json` 的 key 中；layout 仅 `top`/`side`；installed 的 key 须都在 `data/registry.json`，不存在的 key 剔除并明示剔除项。写 `data/workbenches/<key>.json`（`{name, theme, layout, installed}`）+ 在 `dock.json` 的 `workbenches` 追加 `{key,name}`、`active_workbench` 切到新台；写前备份 `*.json.bak-<时间戳>`（滚动留 3 份）。**写后读回验证**：重读两份 JSON，核对 key 已入索引、字段与落盘值一致。**失败回滚**：dock.json 写失败时回写原值，告知用户重试（半成品 workbenches 文件不入索引、不影响现有工作台）。完成告知「顶栏下拉切换即可见，主题/布局可再改；该台数据独立存放于 data/workbenches/<key>/，与其他工作台互不混淆」。
- **口述代笔**：用户口述「把 X 加进研发工作台」时，助手读 registry-spec.md / template-spec.md 契约写 JSON（UTF-8、2 空格缩进）；**写回前备份** `*.json.bak-<时间戳>`（滚动上限：同目录 `.bak-*` 按时间戳排序只留最近 3 份、超出删旧）。
- **备份 / 导出导入（按工作台单元，不按模式）**：① 日常写回自动备份——serve.py PUT 写前备份到 `backup/<key>/<文件名>.<毫秒时间戳>`（每台每文件滚动留 3 份；实例级文件仍落 `backup/`），口述代笔写回前 `*.json.bak-<时间戳>`（滚动上限：同目录 `.bak-*` 按时间戳排序只留最近 3 份、超出删旧）；② **单台导出**（推荐跨机搬一台）`curl 'http://127.0.0.1:PORT/export?workbench=<key>' -o dock-<key>.zip`——包内是该台的 `meta` + 数据目录 + 「用到的自定义主题」（`_theme.json`），与其它台无关；不带参数仍导出整个 `data/`（整实例还原）；③ 导出整目录 `curl http://127.0.0.1:PORT/export-all -o workdock.zip`（壳页面 + modules/ + assets/ + data/ + `scripts/serve.py` 整套，排除 backup/ 与 `.bak-*`，**跨设备迁移用**——服务脚本在导出时从技能包读入、不落在 `<DIR>` 里，避免升级后两份代码漂移；发手机/换电脑解压后 `python3 scripts/serve.py <目录> 8777` 即原样跑起来编辑）。导入还原 `curl -X POST --data-binary @xxx.zip http://127.0.0.1:PORT/import`：单台包只替换该 key、**同 key 已存在时返回 409**，必须带 `?conflict=replace`（覆盖，覆盖前自动整单元备份到 `backup/<key>/preimport.*`）或 `?conflict=new`（作为新台导入，重掷 UUID）才继续；导入后只更新 `dock.json` 里该 key 一行（不改 `active_workbench`）、按需并入缺失的自定义主题、并返回 `missing` 列出目标实例未安装的模块。整包（zip 内含 `data/`）仍走原「覆盖式还原」且还原前整目录备份到 `backup/data.<时间戳>`（滚动留 3 份）。**跨设备往返流程**：电脑 export-all → 手机解压起服务编辑 → 手机 `export?workbench=<key>` 单台发回 → 电脑 import 并选冲突策略；每个工作台 key 跨导出导入不冲突。
- **备份 / 恢复（页面「◫ 数据 → 备份与恢复」或 curl 均可）**：① **立即备份**——单台用 `curl 'http://127.0.0.1:PORT/export?workbench=<key>' -o dock-<key>.zip`，整实例用 `curl http://127.0.0.1:PORT/export -o dock-data.zip`；② **查看已有备份**——列 `<DIR>/backup/`（按台分目录：`backup/<key>/`；每台每文件滚动 3 份）与 `backup/data.<时间戳>/`（整包还原前的整目录快照）；③ **恢复**——单台走 `POST /import?conflict=replace`（覆盖）或 `?conflict=new`（另存新台），整包走 `POST /import`（覆盖式）；④ 恢复前服务端会自动把目标整台挪进 `backup/<key>/preimport.*`，所以恢复本身也可回退。页面「◫ 数据」菜单已提供导出/导入/备份恢复入口，优先引导用户点按钮；仅当页面不可用（无服务/鉴权）时才改用 curl 并回报结果。
- **自定义主题（加主题）**：用户说「想要个 XX 感觉的主题 / 加个主题：XX」时按三分支——① 用户明确指定色值（如「墨绿+金」）→ 先给专业判断（对比度 / 明暗是否适合长时办公），修正后落地；② 用户只描述感觉（如「海边度假」）→ 从内置 19 套 + 业内成熟色板推荐 2-3 个最接近的让用户选；③ 业内无匹配 → 把描述整理成「色相 / 明暗 / 情绪 / 行业」四关键词，生成 2-3 套专业方案（每套 9 色值 + 名称）让用户选。选定后写 `data/custom-themes.json`（key 用可读英文 slug、name 显示名、9 色值字段见 registry-spec），写前备份，完成告知「刷新后主题框即出现新主题」。
- **字段答疑**：读 `resources/registry-spec.md` / `resources/template-spec.md` 解释字段含义与取值边界。

### 任务③ 打开

**启动分流（星港优先）**：① 读 `~/forge-pages/.lp-running.json` → 存在且 `curl -s -m 1 http://127.0.0.1:<port>/api/services` 返回 200 → 星港在运行：从返回 JSON 的 delegates 数组取 `key == "dock"`——status running → 直接 open 其 url；status stopped → `curl -X POST http://127.0.0.1:<port>/api/start/dock` → 从返回 url open（星港自动探测端口拉起本技能 serve.py，写回/导出能力不变）；② 状态文件失效但已装星港（SkillForge 或用户技能目录存在 `launchpad/SKILL.md`）→ 起星港 `python3 <星港>/scripts/launchpad.py --open` → 再按①流程拉起 dock 并 open；③ 未装星港 → 降级路径：`python3 scripts/serve.py <DIR> <PORT>` 起服务（端口占用顺延；默认 127.0.0.1 仅本机）→ 按平台打开浏览器（macOS `open`，Windows `start`）访问 `http://localhost:<PORT>/dock.html` → 收尾轻提示一次「说『装星港』以后双击桌面图标就能自己开」（同一会话内最多提示一次，用户说「不用/别提醒」后静默）。

> ⚠️ **局域网共享需求（用户说「手机也能打开」）跳过星港分流**：星港委派子进程绑定 127.0.0.1，手机无法访问；局域网共享一律走下方「局域网共享模式」段（0.0.0.0 + DOCK_TOKEN）。

**局域网共享模式（多设备直连同一工作台）**：用户说「手机也能打开 / 局域网共享 / 多个设备一起用」时：① 起服务传 `0.0.0.0`：`python3 scripts/serve.py <DIR> <PORT> 0.0.0.0`；② 建议设令牌 `DOCK_TOKEN=<令牌> python3 scripts/serve.py <DIR> <PORT> 0.0.0.0`（启动打印局域网地址）；③ 手机浏览器访问 `http://<电脑局域网IP>:<PORT>/login?token=<令牌>` 一次后自动跳工作台，后续页面读写自动带 cookie；④ 提醒用户：此模式是多端实时读写同一份数据，单人跨设备顺次使用没问题，**多人同时编辑会最后写入胜出**（不是协作存储）；可信内网可省略 DOCK_TOKEN 但任何人可读写。

## ⚙️ 配置与自定义

**执行本 skill 前必须先 Read 同目录 `user-config.md`**：`DIR`（工作台落盘根目录）、`PORT`（服务端口）、`THEME`（默认主题）、`LOGO`（顶栏 Logo 方案，默认 `default` 小船靠岸动画）都在该文件中，以它为准。升级技能时 user-config.md 不会被覆盖，你的修改永久保留。

## 配置版本机制（升级保护）

本 skill 当前配置版本为 `2`（对应 user-config.md 中的 `CONFIG_VERSION`）。执行时若发现 user-config.md 的 CONFIG_VERSION 与本节声明不一致，走以下闭环（不要默默改写）：

### 升级闭环（检测 → 确认 → 应用 → 对比 → 清理）

**1. 检测**：发现 `CONFIG_VERSION` 不一致（本地旧、官方新），先读取本地 user-config.md 与官方模板，列出差异清单。

**2. 列差异清单给用户确认**：按字段分类列出，让用户逐项过目：
```
📋 配置差异（本地 v1 → 官方 v2）
✅ 新增字段：LOGO（默认值 default，你可后续手动改）
🗑️ 删除字段：xxx（upstream 已废弃）
📝 形式变化：PORT（旧值 8080 → 新值 8765）
⚠️ 冲突项（请确认）：THEME = 你的 light / 官方 dark
```
用 AskUserQuestion 问「按此方案应用？」（全部应用 / 只应用部分 / 取消）。

**3. 应用**：确认后才动手——先把本地旧 user-config.md 备份为 `user-config.bak-<时间戳>.md`，再按确认后的清单改写；保留用户自定义字段（DIR/PORT/THEME/LOGO 等），用官方值更新 CONFIG_VERSION。

**4. 前后对比给用户看**：改写完成后，把「改前备份 vs 改后新文件」的 diff 展示给用户（按字段分组，标注哪些字段被保留/更新/新增/删除），让用户确认没问题。

**5. 清理备份**：用户确认对比无误后，问一句「旧配置备份 <路径> 可以删了吗？」——用户说删才删；用户没说就保留，不主动删。

### 配套规则

- **保护自定义字段**：DIR/PORT/PAGES_DIR/SERVER_DIR/HTML_DIR/HOST/AUTO_OPEN/THEME/LOGO/LAUNCH 等，必须保留本地值
- **CONFIG_VERSION 用官方值**：这是版本钥匙，不能保留旧版
- **不动「📝 自定义说明」节**：用户手写的说明文字一律不碰
- **不主动删字段**：upstream 已删除的字段，先列给用户看，确认后再删

当前版本变更记录（**只记 user-config 结构，页面/模板改动见下节**）：
- v1：初始版本，无迁移。
- v2：新增 `LOGO` 字段（默认 `default`），老用户升级时自动补 `LOGO: default`，无需手动迁移（缺省即默认）。

页面模板版本记录（与 `CONFIG_VERSION` 是两套，别混）：
- `dock@6`：Logo 从「小船靠岸（右侧码头）」升级为「灯塔归航（左侧灯塔）」——JS 驱动动画（5 条真海浪波浪滚动 + 灯塔光束连续扫海 + 小船 12s 往返 + 弦月星星）。老用户升级时只需浅升级 `<style>` 块与交互脚本，`<DIR>/data/` 数据文件不动。

## 产物升级（回炉）

壳页面与 `modules/*.html` 头部**共用同一个版本戳** `<meta name="sf-template" content="dock@8">`（模板升级时递增 @N，并同步 reference.html、全部模块页与本文档）。用户说「升级船坞页面」（默认升级当前目标目录那份——本会话指定目录、否则配置 DIR）/「升级所有旧版船坞页面」（列已知位置清单：配置 DIR 与本会话提过的目录逐个读版本戳筛旧版，确认后逐份升级）/「升级 <目录> 的船坞页面」（只升指定目录）时，兼容旧触发语「回炉船坞页面」；用户只说「升级船坞」未指明对象 → 一句话确认：升级本地页面还是技能包（技能包升级走 skill-forge 安装器）：扫 `<DIR>` 下 dock.html 与 `modules/*.html` 读版本戳筛旧版 → 列清单（文件/旧版本）→ AskUserQuestion 选全部或部分 → 逐份升级：浅升级（仅 CSS/JS 变化）替换 `<style>` 块与交互脚本；深升级（DOM 结构变化）从 reference.html 重建壳、并把 `resources/modules/` 下**全部模块页整体覆盖**到 `<DIR>/modules/`（先备份 `.bak-<时间戳>`，滚动上限只留最近 3 份、超出删旧），**重建必须沿用原页 dock-id meta 值**（换 ID = 多文件隔离记忆失联），`<DIR>/data/` 数据文件一概不动。版本递增判定：数据格式改动（JSON 字段/存储结构）、页面改动（样式/布局/交互，含模块页）任一发生即模板升级，版本戳 +1 并同步 reference.html、modules/ 与本文档；纯措辞润色不 bump。

## 文档同步自检纪律（维护者必读）

修改本技能任一文件（SKILL.md / user-config.md / resources/* / scripts/*）后，必须 grep 全文核对相关关键词在各文件间一致（目录名/JSON 字段名/参数名/命令参数改名时新旧词全仓核对，旧词零残留才算完成）。

## 规则速览

- 壳与数据严格分离：壳只认 `{key, title, url, category}`，页面永远可从 reference.html 重建，数据文件（data/*.json）一概不动
- 两级挂载：壳不限于自有技能（第三方/自托管/公网也能挂），但识别到 SkillForge 技能（kind: "skillforge"）走深度对接（版本戳感知 / 端口自动发现 / 数据契约 / 主题 hint），第三方（kind: "generic"）只做通用 iframe 挂载
- 单 iframe 切换：标签页切换改 iframe src，不常驻多 iframe
- registry 全局目录 vs installed 每工作台选装：装/卸只改 workbenches/*.json，不动 registry
- **多工作台数据隔离**：每个工作台两件套 `<key>.json`（元信息）+ `<key>/`（业务数据），模块业务数据按工作台分存、互不串；切换工作台只切索引不改数据，新建/删除一台不影响其他台；用户换目录另建船坞时各 `<DIR>` 之间也天然隔离
- **数据单元与部署模式解耦**：备份（`backup/<key>/`）、单台导出（`/export?workbench=<key>`）、单台导入（409 + `conflict=replace|new`）都只按 `<key>` 走，所以聚合/子目录/独立三种模式下行为一致；实例级文件（dock.json 索引 / registry / custom-themes / templates）不随台走，导入时只更新索引该行、补缺失主题、并回报 `missing` 模块
- **一个实例 = 一个 ROOT = 一份壳**：子目录/独立模式下每个工作台目录各拷一份壳（dock.html + modules/ + assets/），各起一个实例（端口顺延）；壳多份不是数据、不会混淆，任何一份都随时可从 reference.html 重建
- 数据打通走契约 + postMessage，不把业务数据耦合进壳
- 一切确定性文件操作经 serve.py 脚本完成，不写新脚本绕过
- 页面能做的（装卸 / 向导新建工作台）助手不代劳；口述代笔写 JSON 前先备份 .bak-时间戳（滚动上限只留最近 3 份）
- 数据走 HTTP 访问：file:// 直开 JSON 读取被浏览器拦截，起服务用 serve.py
- **局域网共享**：serve.py 第 3 位置参数传 `0.0.0.0` 开局域网监听，`DOCK_TOKEN` 环境变量开鉴权（cookie 免重复输）；默认 127.0.0.1 仅本机；共享模式多端实时读写同一份数据，多设备同时编辑最后写入胜出
- **默认 Logo 必带**：顶栏左侧默认显示「小船靠岸」动画 SVG（inline 嵌入 reference.html，8s 循环，currentColor 跟随主题），用户不主动说「去掉 Logo / 换个 Logo」就不动；用户要替换时改 user-config.md 的 `LOGO` 字段（`none` 移除 / 自定义 SVG 路径），升级保护不覆盖该字段
- **改服务先跑回归**：改过 `serve.py` 后执行 `python3 scripts/test_serve.py`（标准库 unittest，14 条：写入/越界、守卫、鉴权、ETag、白名单、导出导入、备份滚动、体积上限），全绿再交付
- **模块数据统一走 `assets/store.js`**：`SFStore.get(path)` / `SFStore.put(path, data)`，新模块禁止再各自手写 fetch+PUT 样板
