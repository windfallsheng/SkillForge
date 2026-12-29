---
name: launchpad
description: 星港发射台（launchpad）本地服务统一入口 Skill：一键起一个零依赖本地服务（仅 Python 标准库），把 SkillForge 全部技能页面（锦囊/船坞/谋定/各产物页）与用户自托管 HTML 收纳进一个 launch.html 发射台首页统一启动；静态类直接挂载（PUT 写回 data/*.json 写前自动备份）、带后端技能（船坞/谋定）发射台页面一键子进程委派拉起（启动成功自动打开页面，不用再点第二次）、收藏架 ~/forge-pages 丢进任意 HTML 自动列出（或把 html 直接拖进收藏架区即上架）、卡片可增删改（key 唯一 ID + 目录全局唯一 + 「✎ 名称」改名）、可选 DOCK_TOKEN 鉴权；多实例共存（不同技能包副本各自独立：每份端口顺延、状态文件分条目带 skill_dir 归属、桌面图标自动编号副本，收藏架可共享或分开；同一份配置重复启动有单实例保护，会直接打开已有实例，`--force` / `LP_ALLOW_MULTI=1` 可强制再开）、顶栏「⬇ 备份/⬆ 导入」配置一键导出恢复（换机器迁移用）；双击桌面「星港发射台」图标即启动服务（不依赖 AI），页面工具栏「⏻ 停止」一键全停。当用户说「星港/星港发射台/打开星港/统一入口/打开所有技能」（旧名「发射台/技能台/打开技能台」仍兼容）或询问星港用法（星港怎么用/星港使用说明）时使用。
artifact-template: resources/launch.html
allowed-tools: Bash, Read, Write, Edit
disable-model-invocation: false
---

# 星港发射台（StarPort / launchpad）· 本地服务统一入口

一个零依赖本地服务 + launch.html 发射台首页，统一启动 SkillForge 全部技能页面与用户自托管 HTML。**用户双击桌面火箭图标即可自启，不必依赖 AI**；AI 只负责首次安装与维护。

## 执行流程

0. **读用户配置**（PORT/HOST/AUTO_OPEN/PAGES_DIR/SERVER_DIR/HTML_DIR/CONFIG_VERSION）→ 先 Read 同目录 `user-config.md`
1. **意图分流**：

| 用户意图 | 常见说法 | 走哪支 |
|:---|:---|:---|
| 安装 | 装星港 / 装星港发射台 / 装个统一入口（旧名「装发射台/装技能台」兼容） | 任务① |
| 打开 | 打开星港 / 打开星港发射台 / 打开所有技能（旧名「打开技能台」兼容） | 任务② |
| 维护 | 加个目录 / 移除目录 / 改端口 / 换个托管目录 / 给卡片改名 | 任务③ |
| 问用法 | 星港怎么用 / 星港发射台怎么用 / 星港使用说明 | 任务④ |

### 任务① 安装（首次）

1. **环境检测**（先查再装）：星港服务端**仅 Python 3.8+ 实现**（纯标准库零依赖，无 Node 版本——机器只有 Node 也需装 Python，安装器会明示）。`python3 --version`（Windows 依次试 `python --version`、`py -3 --version`）。未检测到 → 引导安装：macOS 运行 `xcode-select --install`（Apple 官方弹窗引导）或到 python.org；Windows 到 python.org 下载（勾选 Add python.exe to PATH）或 `winget install Python.Python.3.12`。版本 < 3.8 → 提示升级（launchpad.py 内置版本门禁会直接报出）。装好后继续。
2. **找到安装器并双击**：
   - macOS：双击 `~/.trae-cn/skills/launchpad/scripts/install.command`（路径按你的 AI 工具目录：trae-cn/trae/qoder-cn/claude/cursor/windsurf/codex/gemini/cline/continue/amazonq/workbuddy/codebuddy 其中一个）
   - Windows：双击 `~/.trae-cn/skills/launchpad/scripts/install.bat`（同上路径规则）
3. **首次安装自动弹框引导**（新版行为）：
   - 自动弹框 3 步：服务目录（默认 `~/starport`）/ 收藏架目录（默认 `~/forge-pages`）/ 页面文件位置（默认跟随服务目录）
   - 用户填完自动写入 `user-config.md` → 落盘到指定目录 → 生成桌面图标
   - 已配置过的机器重跑 install.command 不会弹框，直接用现有配置落盘
4. **安装器自动完成**：服务代码落盘（`launchpad.py` 复制到 SERVER_DIR，技能包只是默认模板——用户改过的服务代码升级不覆盖、没改过则模板升级自动同步）→ 探测技能部署目录（锦囊/船坞/谋定/产物目录，候选路径探测 + 已固化配置优先）→ 生成部署目录 `launchpad.local.json`（旧版技能包内配置自动迁移）→ 创建收藏架目录（macOS `~/forge-pages/` / Windows `%USERPROFILE%\forge-pages`，含 WELCOME.txt 说明）→ 生成桌面启动器（macOS「星港发射台.app」火箭图标，双击即启动服务无终端窗口 / Windows「Launchpad.bat」@1.3.69 后台常驻版——服务在最小化窗口独立运行、日志写 starport.log、主窗口 2 秒自动退出，关窗口不停服务，停止统一用页面「⏻ 停止」；安装器同时在 Windows 启动文件夹放自启快捷方式「星港发射台.lnk」（最小化运行），开机自动拉起、重启自动回来，删除该快捷方式即取消自启），启动器指向部署目录服务代码。
5. **收尾告知**：桌面双击火箭图标即启动服务（已在运行则直接打开页面）；停止方式：页面工具栏「⏻ 停止」一键全部停止；改端口/加令牌见 .app 内 `Contents/MacOS/launcher` 脚本（纯文本，`export DOCK_TOKEN=…` 固化）。
6. **探测结果逐条报告**（✅ 已找到 / ⬜ 未找到附候选路径），未找到的技能提示「说『装XX』先初始化该技能，装完重新探测」。
7. **安装完成后顺手实测**：起服务 → 访问 launch.html → 确认技能清单与收藏架正常。

### 后续维护（装完之后）

| 场景 | 操作 |
|:---|:---|
| **想换目录** | macOS 双击 `自助初始化.command` / Windows 双击 `自助初始化.bat`，弹框选新目录 |
| **桌面图标删了** | 重新双击 `install.command`（macOS）或 `install.bat`（Windows），自动重新生成图标 |
| **移动了文件夹** | 双击桌面图标 → 弹窗「服务目录未找到 → 重新初始化」→ 自动打开自助初始化弹框 |
| **升级 skill** | `skill-forge update`，自动检测所有已装目录（trae-cn/trae/qoder-cn/claude/cursor/windsurf/codex/gemini/cline/continue/amazonq/workbuddy/codebuddy） |

### 任务② 打开

0. **页面版本自检（静默前置）**：目标页面存在时（SERVER_DIR 默认 `~/starport/launch.html` 或 HTML_DIR 指定路径），读其 `<meta name="sf-template" content="launchpad@N">` 与技能包 `resources/launch.html` 当前版比对（两行 meta，零网络、不碰数据），结果只影响提示不影响执行；版本旧 → 打开前 AskUserQuestion（A 升级后打开（推荐）——备份旧页 .bak-时间戳（滚动留最近 3 份）+ 复制技能包新版 launch.html（**页面归用户所有，用户手动改过的页面也会被替换，备份可随时找回**）+ launchpad.local.json 配置一概不动；B 直接打开旧版——本次会话不再询问）；问题文案末尾附一句：选「直接打开旧版」也没关系，之后想升级随时复制「恢复星港默认页面」发给 AI 即可。安装/维护场景发现旧版 → 收尾轻提示——标准文案：「📦 星港页面还是旧版（@N，当前 @M）。想换新的话，复制下面这句话发给 AI 即可（原页面自动备份）：」，随后用代码块输出 `恢复星港默认页面` 供一键复制（默认恢复配置 HTML_DIR 那份页面；指定目录就说「恢复 <目录> 的星港默认页面」）；用户拒绝过升级则本次会话静默。

1. 快速环境检测：`python3 --version` 失败 → 同任务①环境检测引导安装后再继续。
2. 读配置 PORT/HOST/AUTO_OPEN/SERVER_DIR/HTML_DIR。
3. **部署目录自检（@1.3.26 新增，不瞎猜）**：读配置后必须验证 `SERVER_DIR` 真实存在且里面有 `launchpad.py`。三种情况分别处理：
   - **目录存在且 launchpad.py 也在** → 直接进第 4 步
   - **目录不存在** → **AskUserQuestion 让用户选**（不自己 cp 文件、不自己改环境变量）：
     - [1] 重新安装（推荐）—— 双击 `install.command` / `install.bat`，重走一遍目录选择
     - [2] 跑自助初始化 —— 双击 `自助初始化.command` / `自助初始化.bat`，弹框选新目录
     - [3] AI 代笔改配置 —— 用户告诉新路径，AI 改 user-config.md 的 SERVER_DIR/HTML_DIR
   - **目录存在但 launchpad.py 缺失** → 同上三选一（多半是迁移/误删）
4. 后台起服务：优先 `python3 <SERVER_DIR>/launchpad.py [PORT] [HOST] --open`（Windows 优先 `python <SERVER_DIR>\launchpad.py`，若无 `python` 则用 `py -3 <SERVER_DIR>\launchpad.py`；SERVER_DIR 默认 `~/starport/`；配环境变量 `LP_SKILL_DIR=<技能包目录>` 与 `LP_DEPLOY_DIR=<SERVER_DIR>`；部署目录缺代码时自愈从技能包复制，或回退 `python3 scripts/launchpad.py`。端口占用自动顺延；AUTO_OPEN: false 时不加 --open；HTML_DIR 非空时以环境变量 `LAUNCHPAD_HTML=<路径>` 传给服务，服务改从该文件读发射台页面）。
5. 按平台打开浏览器（macOS `open`，Windows `start`）访问 `http://localhost:<PORT>/launch.html`；AUTO_OPEN: true 时脚本已自动开，直接报地址。
6. 对话中报：发射台页面地址、技能清单状态（哪些就绪/缺失）、收藏架路径。

> **AI 行为约束（@1.3.26）**：禁止自行猜测 SERVER_DIR、禁止手动 cp launchpad.py 到新位置、禁止绕过配置直接跑 `scripts/launchpad.py` 就当「装好了」。目录问题一律弹框让用户选，绝不代笔落盘。

### 任务③ 维护

- **加目录**：优先让用户在发射台页面「自定义目录」表单添加（POST /api/dirs 写 launchpad.local.json）；AI 代笔时直接编辑 `launchpad.local.json` 的 `extra_dirs` 数组（绝对路径，UTF-8、2 空格缩进）。
- **工程目录托管（递归扫描 + 入口页）**：目录内 html 递归扫描（多级子目录，限 4 级；跳过 node_modules/.git/backup/隐藏目录等噪声）——用户把整个前端工程目录（html + css/js/图片资源）加进来即可，相对路径资源正常加载；列表按目录分组展示（文件夹图标组头 + 缩进文件行，目录路径 `~` 缩写，悬停看完整路径）。「打开」默认用入口页：目录根有 index.html 自动用它，否则列表第一个；用户可在页面点「🎯 入口」（自定义目录）或「🎯 设置入口」（收藏架）从 html 下拉中指定任意页面为入口（含子目录内页面），存 `ext_entry`/`pages_entry`；AI 代笔时直接编辑这两个字段（值为目录内相对路径，空 = 恢复自动默认）。
- **改技能目录**：两种模式二选一——
  - **AI 代笔（默认）**：AI 直接编辑部署目录 `launchpad.local.json` 的 `skills.<key>` 为新路径；改完重跑探测验证：`LP_SKILL_DIR=<技能包目录> LP_DEPLOY_DIR=<SERVER_DIR> python3 <SERVER_DIR>/launchpad.py --init-local`（Windows 用 `set LP_SKILL_DIR=xxx && python <SERVER_DIR>\launchpad.py --init-local`）。
  - **用户手动操作**：用户说「我要手动改目录」「我自己来」时 → AI 只执行 `自助初始化.command`（macOS）或 `自助初始化.bat`（Windows），弹框让用户自己填新目录，AI 不代笔。
- **改端口/主机**：改 user-config.md 的 PORT/HOST；启动器文件内手动改过参数的，提醒用户同步更新启动器。
- **恢复默认页面**：用户说「恢复星港默认页面/恢复默认页面」（默认恢复配置 HTML_DIR 那份页面；指定目录就说「恢复 <目录> 的星港默认页面」）时 → 备份当前页面 launch.html（.bak-时间戳，滚动留最近 3 份）→ 从技能包复制 resources/launch.html 覆盖用户目录页面 → 刷新页面即生效（launchpad.local.json 配置与收藏架数据一概不动）；用户手动改过的页面按此备份后替换，旧版随时可从备份找回。
- **升级页面（新版模板，@1.3.67）**：用户说「升级星港页面」（或页面横幅「复制提示词」后把这句话发来）时 → 执行 `LP_SKILL_DIR=<技能包目录> LP_DEPLOY_DIR=<SERVER_DIR> python3 <部署目录>/launchpad.py --sync-page <页面文件> --force`（Windows：`set LP_SKILL_DIR=xxx && set LP_DEPLOY_DIR=yyy && python <SERVER_DIR>\launchpad.py --sync-page <页面文件> --force`）→ 备份旧页 .bak-时间戳 → 换新版模板 → 让用户刷新页面。页面文件即 user-config.md 的 HTML_DIR（默认 `~/starport/launch.html`）。升级内容清单在 launchpad.py 的 `PAGE_CHANGELOG`（按版本号登记），报告时顺带说 1-3 条用户可感知变化。**页面内升级检测（@1.3.67）**：页面每次打开 GET `/api/page-upgrade` 检测——落盘页面版本旧且未被用户改过时服务端静默自愈换新版；版本旧且用户改过时页面顶部出横幅（⚡ 立即升级 / 📋 复制提示词 / ✕ 暂不）；双击启动器启动（LP_LAUNCHED=1）时服务端弹框确认升级（列出升级内容清单，macOS osascript 三按钮 / Windows MessageBox YesNoCancel）；弹框「不再提示」按版本号记跳过标记（页面同目录 .launch-skip-ver，@1.3.68）——该版本横幅与弹框都静默，模板出新版本时标记失效恢复提示，页面升级后标记自动清除；AI 起的服务不带该变量 → 不弹框。
- **改页面目录（锦囊式，页面与 API 解耦）**：页面默认落盘在 `~/starport/launch.html`（user-config.md 的 HTML_DIR；目录不存在时安装器/服务自动创建并从技能包复制；升级技能包时模板戳同步——你改过的不覆盖、没改过的自动换新版并备份旧页，页面归用户所有）。用户说「把星港页面放到 XX 目录」→ 复制 `resources/launch.html` 到目标路径 → 更新 user-config.md 的 `HTML_DIR`（留空恢复自带页面）→ 重启服务生效（桌面启动器每次启动自动读取该配置，无需重装安装器）。之后用户/AI 直接改用户目录里的 launch.html，刷新页面即生效；技能台/产物架/收藏架/自定义目录/委派启停等能力全在 `/api` 层，不受页面文件位置影响。**页面须经星港服务访问**（`http://127.0.0.1:<端口>/launch.html`，端口每次顺延启动日志有打印），勿 file:// 直开用户目录里的页面文件——页面内 `/api/*` 全为相对路径，直开会全部失效。多发射台共存不冲突：端口自动顺延、`.lp-running.json` 实例数组各记各的互不覆盖；技能卡数据按「技能包目录」隔离（两份发射台 = 两个技能包副本时各自独立），收藏架（pages_dir）默认共享 `~/forge-pages`，要隔离需为每份配置不同 pages_dir。**同一份配置（同技能目录 + 同 pages_dir）重复启动会被单实例保护拦下并直接打开已有实例**（`--force` / `LP_ALLOW_MULTI=1` 可强制再开）；不同技能包副本共享同一收藏架时只提示一行、照常并存。
- **鉴权**：环境变量 `DOCK_TOKEN=<令牌>` 开启（与船坞/谋定共用同一令牌，一次登录三处通）；启动器文件内 `export DOCK_TOKEN=…` 固化。未设令牌时发射台页面页脚显示局域网警告。

### 任务④ 问用法

读 `resources/usage-guide.md`，将其内容原样输出（首行标题改为「星港发射台使用指南」），不执行任何文件操作。

## 🔧 配置版本机制（升级保护）

`user-config.md` 头部有 `CONFIG_VERSION` 字段，声明配置结构版本。本 skill 当前配置版本为 `2`。每次执行前先读 user-config.md：

1. 若 CONFIG_VERSION 缺失或小于当前配置版本：先将旧 `user-config.md` 备份为 `user-config.bak-<时间戳>.md`
2. 按迁移说明处理字段差异（新增补默认值 / 改名按映射 / 删除的值留在备份并告知用户）
3. 更新 `CONFIG_VERSION` 为当前配置版本
4. 一句话告知用户「配置已从 vX 升到 vY，旧配置备份在 <路径>」

配置结构如有变化必须同步更新本节版本号与迁移说明；禁止未声明版本变更就静默改变配置语义。

## 规则速览

- **星港发射台优先检测协议（其他技能接入本协议，此处为唯一真相源）**：宿主 AI 在任何技能「打开页面」时先探测星港发射台——① 读 `<pages_dir>/.lp-running.json`（默认 ~/forge-pages）→ 存在且 `http://127.0.0.1:<port>/api/services` 200 → 星港发射台在运行，从返回 JSON 找目标技能 entry 直接 open；② 状态文件失效 → 探测已安装（存在 launchpad/SKILL.md）→ `python3 launchpad.py --open` 起之再 open entry；③ 未安装 → 各技能原有降级路径（自己起服务），收尾轻提示一次「说『装星港发射台』即可统一入口，双击桌面图标自己开」。轻提示纪律：同一会话内同一技能最多提示一次，用户说「不用/别提醒」后本会话静默。
- **零依赖（仅 Python 实现）**：launchpad.py 仅用 Python 标准库、无 pip 依赖，**无 Node 版本**（2026-12 决策：避免双实现维护成本与行为漂移，只推荐 Python；安装器对「只有 Node 无 Python」的用户明示引导装 Python）；用户机器有 Python 3.8+ 即可——macOS 通常经 Xcode 命令行工具提供（终端运行 `xcode-select --install` 装一次），Windows 到 python.org 装一次；launchpad.py 内置版本门禁，版本过低直接报出升级指引，不报莫名语法错误。
- **挂载三态**：静态类（锦囊）直接挂载 `/static/<key>/`；委派类（船坞/谋定）发射台页面一键拉起各自 serve.py（子进程，星港发射台退出时自动停靠）；产物目录扫描挂载 `/artifact/<key>/`。
- **收藏架**：`~/forge-pages/` 任意 HTML 丢进去页面自动列出，挂载 `/pages/`；PUT 写回 `data/*.json` 写前自动备份 `backup/`（滚动留 10 份，@91 3→10）。
- **鉴权统一**：DOCK_TOKEN 与船坞/谋定同令牌；发射台页面内输令牌登录（cookie），委派服务首次访问用 login_hint 链接各登录一次。
- **数据不混淆**：各技能数据仍在自己部署目录，星港发射台只做入口与转发，不复制不搬家。
- **页面与数据分离**：launch.html 是纯静态入口（样式真相源 `resources/launch.html`），配置在部署目录 `launchpad.local.json`（人机双笔，AI 编辑前先重读合并）。
- **页面与 API 解耦**：页面文件可经 user-config.md `HTML_DIR` 移到用户指定目录（环境变量 `LAUNCHPAD_HTML`），服务照常提供全部 `/api/*`——多前端托管能力与页面位置无关；HTML_DIR 指向的文件不存在时自动回退技能包自带页面。
- **服务代码落盘（锦囊式）**：`launchpad.py` 与 `launchpad.local.json` 在部署目录（SERVER_DIR，默认 `~/starport/`），技能包只是默认模板——服务代码归用户所有：改过的不覆盖、没改过则模板升级自动同步（.launchpad-template.sha256 哈希戳判定）；配置备份 backup/ 随部署目录；启动器与 AI 起服务均指部署目录（LP_SKILL_DIR 指向技能包取资源模板）。
- **对外语义化版本（v1.0.0 起）**：页脚「星港 vX.Y.Z」展示 launchpad.py 顶部 `VERSION`（服务端注入、页脚动态渲染，读不到只显「星港」）；发版纪律——功能/交互/服务任一升级时 bump VERSION 给用户看的语义化号，对内升级检测仍用页面戳 `launchpad@N`（sf-template），两者解耦互不影响。
- **页面交互增强（@22）**：⌘K/Ctrl+K 聚焦搜索、Esc 清空、卡片整行点击即打开；工具栏「👁 隐藏未装」过滤未安装卡片（浏览器 localStorage 记忆）；收藏架区拖 html 文件直接上架（POST /api/pages-put：仅 .html/.htm、单文件 ≤8MB、同名覆盖）；三区空态引导（无结果清空搜索 / 无服务引导添加 / 空收藏架引导丢文件或拖放）。
- **工程目录模式（@24）**：目录 html 递归扫描（≤4 级子目录，跳噪声目录），收藏架/自定义目录均支持；入口页三级解析（用户配置 ext_entry/pages_entry → 根 index.html → 列表第一个），页面列表带「入口」徽章。
- **列表分组展示（@25→@26）**：页面列表文件树化——目录组块（深色抽屉底 + 边框 + 组间距）包住「组头（文件夹图标 + 目录名 + 计数）+ 缩进文件行（细分隔线 + hover 高亮）」，根文件直接列出；自定义目录同款组块（`~` 缩写显示名 + 「N 页」徽章 + 操作组），整行点击与「打开 ↗」同走入口；搜索命中仍按组展示。
- **产物架列表截断 + 全部弹框（@34）**：产物架卡片内页面列表只预览前 4 条（ART_PEEK），包在 `.plist` 限高 220px 滚动容器内不再无限撑高；超过时卡片底部出「查看全部 N 个」虚边按钮，点开弹框（`#allArtMask`）看全部页面（列表 max-height 56vh 滚动、✕/遮罩点击/Esc 三种关闭方式）；搜索过滤同样生效。
- **页面视觉演进史 → `resources/page-history.md`**：logo 火箭动画（@27→@39 追踪镜头/发射架/夹子/变速/循环）与太空港氛围层（@28→@30 星云/光斑/流星移除）等纯页面实现细节已迁出本入口，只在做页面相关改动时按需读取。

## 核心约束

- 星港发射台是**入口不是容器**：绝不把各技能的数据/页面复制进星港目录，一切数据留在技能自己的部署目录。
- 委派启动失败不硬来：端口占用/缺 Python 依赖时报原因（附日志尾部），并用 `GET /api/logs?key=<key>&tail=40` 可直接取该服务日志；失败原因持久化在 `.lp-failed.json`，星港重启后 `/api/services` 仍带 `failed_at` 与 `last_error`，不会退化成「未启动」。引导用户对 AI 说「打开XX」诊断；禁止自行改各技能 serve.py。
- 委派技能用 `service.json` 声明（`{key,name,script,port,entry,desc,icon}`）：接入新委派技能 = 放一个声明文件，不改星港源码；无声明的技能仍按内置列表工作（见 `resources/serve-spec.md`）。
- 同一份配置（同技能目录 + 同 pages_dir）默认只跑一个实例：重复启动会打印已有地址并退出（`--open` 时顺便打开它）；需要多开加 `--force` 或 `LP_ALLOW_MULTI=1`。不同技能包副本共享同一收藏架仍可并存（只提示一行）。
- 不写脚本绕过：所有确定性操作走 launchpad.py 与 install 脚本，AI 禁止自造中间脚本。
