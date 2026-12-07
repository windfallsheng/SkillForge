# workdock（船坞 · 个人 AI 工作台）· 设计文档

> 本地单文件工作台：薄壳 + registry + 装卸 + 多工作台模板，把技能/工具/网页挂成可切换标签页。本技能实现入口为 [SKILL.md](../workdock/SKILL.md) 的「执行流程」，样式真相源为 [resources/reference.html](../workdock/resources/reference.html)。

## 1. 定位

生成并维护本地单文件工作台壳页面（dock.html）：一个薄壳 + 顶部/侧边可切换标签栏 + 单 iframe 主区 + 模块市场，把用户装过的技能、自托管的工具、常看的网页挂成可切换的标签页。壳 skill-agnostic——只认「挂哪个 URL / 归哪一类 / 装没装」，不绑定自有技能。

## 2. 设计理念

1. **壳与数据严格分离**：壳只认 `{key, title, url, category}`，页面永远可从 reference.html 重建，数据文件（data/*.json）一概不动
2. **两级挂载**：壳不限于自有技能（第三方/自托管/公网也能挂），但识别到 SkillForge 技能（kind: "skillforge"）走深度对接（版本戳感知 / 端口自动发现 / 数据契约 / 主题 hint），第三方（kind: "generic"）只做通用 iframe 挂载
3. **registry 全局目录 vs installed 每工作台选装**：装/卸只改 workbenches/*.json，不动 registry——目录是所有可能，选装是每个工作台的选择
4. **单 iframe 切换**：标签页切换改 iframe src，不常驻多 iframe——内存友好、互不干扰
5. **多工作台 + 职业模板冷启动**：一人可开多个工作台，每个工作台一份独立数据目录 `data/workbenches/<key>/`，多台数据互不混淆不冲突；内置 11 职业模板（default/dev/product/writing/invest/ops/marketing/sales/hr/finance/design）+ 用户模板（升级永不覆盖）；新建工作台两路引导——三步向导（选模块含职业模板一键预选 / 命名与外观 / 生成）或助手 runbook（问画像 → 推荐 → 确认 → 校验落盘 → 读回验证）

## 3. 架构

```
workdock/
├── SKILL.md                  # 薄入口（四大任务 + 新建工作台 runbook）
├── user-config.md            # 用户配置（DIR/PORT/THEME，CONFIG_VERSION: 1）
├── scripts/
│   └── serve.py              # 本地 HTTP 服务（/export 数据包 + /export-all 整目录打包 + /import 还原 + 局域网监听 0.0.0.0 与 DOCK_TOKEN cookie 鉴权）
└── resources/
    ├── reference.html        # 样式真相源（壳页面）
    ├── registry-spec.md      # registry.json 字段契约（url 四类来源）
    ├── template-spec.md      # 职业模板契约（11 个职业→模块映射）
    ├── templates/            # 内置 11 份职业模板 JSON（初始化拷贝到 <DIR>/data/templates/）
    └── (modules/ + assets/)  # 内置模块（todo/notes/daily/collector/links/habits/invest/budget/crm/design + 可选集成 mentor/pouch）与静态资源
```

**产物契约**：`<DIR>/dock.html`（reference.html 复制 + 注入 dock-id UUID v4 查重 + `<meta name="sf-template" content="dock@4">`）+ `data/dock.json`（主配置：active_workbench + workbenches 索引）+ `data/registry.json`（全局模块目录，url 四类来源：本地相对路径/本机端口/自托管服务/公网只读外链）+ `data/templates/*.json`（内置职业模板，初始化从 resources/templates/ 拷贝）+ `data/user-templates/*.json`（用户自定义，升级永不覆盖）+ `data/workbenches/<key>.json`（每个工作台实例一份 installed 选装清单）+ `data/workbenches/<key>/<module>.json`（模块业务数据，**按工作台隔离**）+ `data/custom-themes.json`（自定义主题，9 色值）。

## 4. 工作流

第 0 步读配置 → 任务①初始化（目录确认 → 拷壳页面 + 内置模块 + 职业模板 + 资产 + 建数据 → 起服务打开）→ 任务②维护（装卸优先走页面市场 / 新建工作台两路：三步向导（职业模板一键预选 → 命名与外观（空名拦截 + 同名提示）→ 生成（失败回滚 dock.json））与助手 runbook（画像 → 推荐 → 确认 → 值域校验落盘 → 读回验证 → 失败回滚）/ 口述代笔 / 备份导出导入 / 自定义主题三分支 / 字段答疑）→ 任务③打开 → 问用法走 usage-guide。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | 样式真相源（壳页面） | 随升级更新 |
| `resources/registry-spec.md` | registry 契约真相源 | 随升级更新 |
| `resources/template-spec.md` | 职业模板契约真相源 | 随升级更新 |
| `<DIR>/data/*.json` | 用户数据（dock/registry/workbenches/用户模板） | 绝不覆盖，写回前备份 |

## 6. 升级保护

- **CONFIG_VERSION=1**：初始版本无迁移
- **产物回炉**：sf-template@4，浅升级（替换 style+脚本）/深升级（reference.html 重建），**重建沿用原页 dock-id**（换 ID = 多文件隔离记忆失联）；data/ 数据文件一概不动
- **多工作台数据隔离**：模块业务数据按 `data/workbenches/<key>/<module>.json` 分台存放，壳只读当前台的 `?wb=` 路径；active_workbench 悬空时壳自愈回落首个工作台；新建/切换/删除任一台不影响其他台
- **写回前备份**：`.bak-时间戳` 滚动只留最近 3 份；导入前自动整目录备份到 `backup/data.<时间戳>`
- **三层备份与跨设备同步**：① 日常写回自动备份；② `/export` 数据包（仅 data/，同机还原）；③ `/export-all` 整目录打包（壳+模块+资产+数据+脚本，排除 backup/ 与 .bak-*，发手机/换机解压即跑）+ `/import` 覆盖式还原（导入前自动整目录备份、两端都改时电脑侧改动不丢可取回）；工作台 key 为 UUID v4 跨导出导入不冲突
- **局域网共享**：serve.py 第 3 位置参数 `0.0.0.0` 开局域网监听，`DOCK_TOKEN` 环境变量开 cookie 鉴权（登录一次免重复输，页面零改动）；默认 127.0.0.1 仅本机；共享模式多端实时读写同一份数据，同时编辑最后写入胜出（非协作存储）
- **文档同步自检纪律**：目录名/JSON 字段名/参数名改名新旧词全仓核对
- **确定性操作经 serve.py**：不写新脚本绕过；页面能做的（装卸/向导新建）助手不代劳

## 7. 后续路线

- 更多职业模板（教育/科研/自由职业）
- 模块间数据打通深化（postMessage 契约标准化，跨模块联动场景）
- 工作台分享（导出单工作台配置，一键在他人环境复现）
