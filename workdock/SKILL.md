---
name: workdock
description: 船坞（workdock）个人 AI 工作台技能：生成并维护本地单文件工作台壳页面（dock.html），一个薄壳 + 顶部/侧边可切换标签栏 + 单 iframe 主区 + 模块市场，把用户装过的技能、自托管的工具、常看的网页挂成可切换的标签页。壳 skill-agnostic 只认「挂哪个 URL / 归哪一类 / 装没装」，不绑定自有技能；数据契约 data/dock.json（主配置）+ data/registry.json（全局桨叶目录，url 四类来源：本地相对路径 / 本机端口 / 自托管服务 / 公网只读外链）+ data/templates/*.json（内置职业模板 default/dev/product/writing/invest/ops/marketing/sales/hr/finance/design）+ data/user-templates/*.json（用户自定义，升级永不覆盖）+ data/workbenches/*.json（每个工作台实例一份 installed 选装清单）。多工作台实例 + 职业模板冷启动 + 按需装卸，一人可开多个工作台互不干扰；模块间数据打通走数据契约 + postMessage，不把业务数据耦合进壳。当用户说「工作台 / 船坞 / 个人工作台 / 建工作台 / 打开工作台 / 加个模块 / 卸个模块 / 新建工作台 / 切换工作台」，或询问船坞用法（船坞怎么用）时使用。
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

**第 0 步（固定）**：读用户配置 → 先 Read 同目录 `user-config.md`（DIR/PORT/THEME/CONFIG_VERSION）。

### 任务① 初始化（建工作台）

1. 确认目标目录：默认 user-config 的 `DIR`；目录不存在时回退用户主目录；用户口头指定目录永远优先。
2. 生成壳页面与内置模块：拷 `resources/reference.html` → `<DIR>/dock.html`、`resources/modules/` → `<DIR>/modules/`、`resources/assets/` → `<DIR>/assets/`；用 Bash 在 dock.html `<head>` 内注入全局唯一内嵌 ID `<meta name="dock-id" content="<UUID>">`（UUID 用 `python3 -c "import uuid;print(uuid.uuid4())"` 生成标准 v4，禁止手写；落盘前顺扫 `<DIR>/` 下 dock 命名的 html 读 id meta 查重，撞号重掷）。
3. 建数据：`<DIR>/data/dock.json`（主配置，含 `active_workbench` + `workbenches` 索引）、`<DIR>/data/registry.json`（全局桨叶目录，内置 todo/notes/daily/collector/links/habits/invest/budget/crm/design + 可选集成 mentor/pouch）、`<DIR>/data/templates/`（内置职业模板）、`<DIR>/data/user-templates/`（空目录）、`<DIR>/data/workbenches/default.json`（默认工作台实例）。字段与默认值见 resources/registry-spec.md、resources/template-spec.md。
4. 起服务并打开：`python3 scripts/serve.py <DIR> <PORT>`（默认 8777，占用则顺延）→ 按平台打开浏览器访问 `http://localhost:<PORT>/dock.html`。
5. 收尾告知：告诉用户「点右上角『新建』走向导一步步搭工作台，或说『加个模块』从市场装卸桨叶」；并说明 file:// 直开会被浏览器拦 JSON 读取，务必走 HTTP 服务。

### 任务② 维护（加模块 / 卸模块 / 新建工作台 / 备份 / 答疑）

- **装卸优先走页面**：模块市场（新标签页打开）列 registry，装/卸经 postMessage 联动写回 `data/workbenches/<active>.json`，用户刷新即见。助手不代劳页面能做的。
- **新建工作台**：两条路——① 用户点右上角「新建」打开向导 `modules/wizard.html`，一步步勾选模块、命名、选主题/布局，自动写 `data/workbenches/<key>.json` 并在 `data/dock.json` 的 `workbenches` 数组追加 `{key,name}`（写回后经 postMessage 通知主壳刷新，助手不代劳）；② 用户说「新建工作台 / 帮我搭个工作台 / 开个 XX 台」时，助手在 AI 对话框按下面 runbook 引导（不再默默代笔）：
  1. **问清画像（尽可能全面）**：AskUserQuestion 一次问三点——① 职业/身份（研发 / 产品 / 运营 / 市场 / 销售 / 人事 / 财务 / 设计 / 投资 / 写作 / 其他）；② 主要工作内容（让用户一句话描述，或给常见项 multiSelect：写代码、写文档、管项目、管客户、管钱、做数据、做设计、内容创作）；③ 最想解决的功能（multiSelect 列 registry 模块：待办 / 便签 / 日报 / 采集 / 书签 / 习惯 / 持仓 / 记账 / 客户 / 交付 / 市场）。用户已明说用途（如「开个投资台」）则跳过本步直接定位。
  2. **评估并推荐**：据画像匹配内置模板（见 `resources/template-spec.md` 的职业→模板映射，11 个：default/dev/product/writing/invest/ops/marketing/sales/hr/finance/design），或自由组合；回显评估结论（「你像是 X 角色、日常 Y，建议装这些模块…」）让用户确认或增删；模板分支默认套该模板默认主题，自由组合默认 `light` + `top`。
  3. **回显确认**：回显「名称 / 主题 / 布局 / 模块清单」给用户最终确认。
  4. **落盘**：key 用 UUID v4（`python3 -c "import uuid;print(uuid.uuid4())"` 生成标准 v4，禁止手写；key 只作唯一标识、删除不复用，`name` 才是显示名，故无需做重名检测——重名也会各自落独立数据）；写 `data/workbenches/<key>.json`（`{name, theme, layout, installed}`）+ 在 `dock.json` 的 `workbenches` 追加 `{key,name}`；写前备份 `*.json.bak-<时间戳>`（滚动留 3 份）；完成告知「顶栏下拉切换即可见，主题/布局可再改」。
- **口述代笔**：用户口述「把 X 加进研发工作台」时，助手读 registry-spec.md / template-spec.md 契约写 JSON（UTF-8、2 空格缩进）；**写回前备份** `*.json.bak-<时间戳>`（滚动上限：同目录 `.bak-*` 按时间戳排序只留最近 3 份、超出删旧）。
- **备份 / 导出导入**：导出整份数据 `curl http://127.0.0.1:PORT/export -o dock-data.zip`（或浏览器开 `/export` 直接下载）；导入还原 `curl -X POST --data-binary @dock-data.zip http://127.0.0.1:PORT/import`（还原前自动整目录备份到 `backup/data.<时间戳>`，滚动留 3 份）。日常逐文件写回仍走 `*.json.bak-<时间戳>` 备份（口述代笔路径）。
- **自定义主题（加主题）**：用户说「想要个 XX 感觉的主题 / 加个主题：XX」时按三分支——① 用户明确指定色值（如「墨绿+金」）→ 先给专业判断（对比度 / 明暗是否适合长时办公），修正后落地；② 用户只描述感觉（如「海边度假」）→ 从内置 19 套 + 业内成熟色板推荐 2-3 个最接近的让用户选；③ 业内无匹配 → 把描述整理成「色相 / 明暗 / 情绪 / 行业」四关键词，生成 2-3 套专业方案（每套 9 色值 + 名称）让用户选。选定后写 `data/custom-themes.json`（key 用可读英文 slug、name 显示名、9 色值字段见 registry-spec），写前备份，完成告知「刷新后主题框即出现新主题」。
- **字段答疑**：读 `resources/registry-spec.md` / `resources/template-spec.md` 解释字段含义与取值边界。

### 任务③ 打开

`python3 scripts/serve.py <DIR> <PORT>` 起服务（端口占用顺延）→ 按平台打开浏览器（macOS `open`，Windows `start`）访问 `http://localhost:<PORT>/dock.html`。

## ⚙️ 配置与自定义

**执行本 skill 前必须先 Read 同目录 `user-config.md`**：`DIR`（工作台落盘根目录）、`PORT`（服务端口）、`THEME`（默认主题）都在该文件中，以它为准。升级技能时 user-config.md 不会被覆盖，你的修改永久保留。

## 配置版本机制（升级保护）

本 skill 当前配置版本为 `1`（对应 user-config.md 中的 `CONFIG_VERSION`）。执行时若发现 user-config.md 的 CONFIG_VERSION 与本节声明不一致：
1. 将旧 user-config.md 备份为 `user-config.bak-<时间戳>.md`
2. 保留用户全部自定义字段，按本节「当前版本变更记录」逐项改写旧字段
3. 更新 CONFIG_VERSION 为当前版本
4. 对话中明确告知用户「检测到配置版本从 X 升级到 Y，旧配置已备份至 <路径>」

当前版本变更记录：
- v1：初始版本，无迁移。

## 产物升级（回炉）

壳页面生成时头部写版本戳 `<meta name="sf-template" content="dock@4">`（模板升级时递增 @N 并同步 reference.html 与本文档）。用户说「升级船坞/回炉船坞页面」时：扫 `<DIR>` 下 dock 生成的 html 读版本戳筛旧版 → 列清单（文件/旧版本）→ AskUserQuestion 选全部或部分 → 逐份升级：浅升级（仅 CSS/JS 变化）替换 `<style>` 块与交互脚本；深升级（DOM 结构变化）从 reference.html 重建（先备份 `.bak-<时间戳>`，滚动上限只留最近 3 份、超出删旧），**重建必须沿用原页 dock-id meta 值**（换 ID = 多文件隔离记忆失联），`<DIR>/data/` 数据文件一概不动。版本递增判定：数据格式改动（JSON 字段/存储结构）、页面改动（样式/布局/交互）任一发生即模板升级，版本戳 +1 并同步 reference.html 与本文档；纯措辞润色不 bump。

## 文档同步自检纪律（维护者必读）

修改本技能任一文件（SKILL.md / user-config.md / resources/* / scripts/*）后，必须 grep 全文核对相关关键词在各文件间一致（目录名/JSON 字段名/参数名/命令参数改名时新旧词全仓核对，旧词零残留才算完成）。

## 规则速览

- 壳与数据严格分离：壳只认 `{key, title, url, category}`，页面永远可从 reference.html 重建，数据文件（data/*.json）一概不动
- 两级挂载：壳不限于自有技能（第三方/自托管/公网也能挂），但识别到 SkillForge 技能（kind: "skillforge"）走深度对接（版本戳感知 / 端口自动发现 / 数据契约 / 主题 hint），第三方（kind: "generic"）只做通用 iframe 挂载
- 单 iframe 切换：标签页切换改 iframe src，不常驻多 iframe
- registry 全局目录 vs installed 每工作台选装：装/卸只改 workbenches/*.json，不动 registry
- 数据打通走契约 + postMessage，不把业务数据耦合进壳
- 一切确定性文件操作经 serve.py 脚本完成，不写新脚本绕过
- 页面能做的（装卸 / 向导新建工作台）助手不代劳；口述代笔写 JSON 前先备份 .bak-时间戳（滚动上限只留最近 3 份）
- 数据走 HTTP 访问：file:// 直开 JSON 读取被浏览器拦截，起服务用 serve.py
