# registry 规格：全局模块目录 + url 四类来源

## 定位

registry 是「全局模块目录」——列出「有哪些模块可挂」，所有工作台共享同一份。装/卸只改每个工作台自己的 installed 清单，不动 registry。

## 条目契约

每个模块条目是一个 `{key, title, url, category, builtin, desc}`：

| 字段 | 类型 | 说明 |
|:---|:---|:---|
| key | string | 唯一键，工作台 installed 清单用它引用 |
| title | string | 标签栏显示的标题 |
| url | string | 挂载地址，四类来源见下 |
| category | string | 分类标签：builtin / report / invest / product / dev / tool / read … |
| builtin | bool | 是否内置模块（内置由技能自带，其余为可选集成） |
| kind | string | 挂载方式：`skillforge` 深度对接 / `generic` 通用挂载（缺省 generic） |
| desc | string | 一句话描述，模块市场展示用 |

## url 四类来源（壳 skill-agnostic 的关键）

| 类型 | 写法 | 例子 |
|:---|:---|:---|
| 本地相对路径 | `modules/todo.html` | 内置模块，随技能自带 |
| 本机端口 | `http://127.0.0.1:8934/mentor.html` | 本机起的单文件 HTML 技能；是否深度对接由 `kind` 决定 |
| 自托管服务 | `http://localhost:3000` | 用户自己的工具 |
| 公网 URL | `https://…` | 只读外链（注意 iframe 跨域，作外链不内嵌） |

## 两级挂载：不绝对绑定，但深度对接自家技能

壳**不限于**挂 SkillForge 技能——第三方、自托管、公网页都能挂（通用挂载）。但识别到 **SkillForge 技能（`kind: "skillforge"`）** 时，走一等公民的深度对接，把共享约定全用上：

| 共享约定 | 深度对接行为 |
|:---|:---|
| 单文件 HTML + `sf-template` 版本戳 + 稳定 ID meta | 读版本戳做升级感知，旧了提示回炉；沿用稳定 ID 做多文件记忆隔离 |
| serve.py 本地 HTTP + 端口约定 | 从该技能 user-config 读 PORT，自动补全 url，免手填 |
| 数据契约（report-collector / 锦囊 prompts / 谋定 signals） | 内置模块（采集/日报）可直接读写该技能的 data 真相源 |
| 主题 | 壳切主题时下发 theme hint（右上角主题选择框，19 套场景主题），技能自行套用 |
| 零侵权脱敏离线 | 挂载后仍离线可开，不破离线约束 |

而 `kind: "generic"` 的第三方条目，只做通用 iframe 挂载，不做上述对接。

> 一句话：**「不绝对绑定」是下限，「深度对接自家技能」是上限。** 第三方能挂进来，自家技能能挂得最深。

## data/dock.json（主配置，只做索引，不吞业务数据）

```json
{ "name": "dock", "version": "1.0.0", "config_version": 1,
  "active_workbench": "default", "theme": "light",
  "workbenches": [ { "key": "default", "name": "默认工作台" } ] }
```

- `active_workbench`：当前激活的工作台 key，对应 `data/workbenches/<key>.json`；
- `workbenches`：已创建工作台实例的索引 `[{key, name}]`，供壳顶栏「切换工作台」下拉枚举。**新建工作台时须同步在此数组追加一条**，否则下拉看不到新实例；切换只改 `active_workbench` 后重载，不动其余字段。
- **key 唯一性规范**：`key` 是工作台实例的唯一标识（也是 `data/workbenches/<key>.json` 与 `data/workbenches/<key>/` 的目录名），`name` 只是显示名。内置默认实例 `key` 恒为 `"default"`（保留字）；用户新建实例 `key` 一律用 UUID v4（向导 `crypto.randomUUID()`、助手代笔 `python3 uuid`），唯一不重复、删除不复用、跨导出导入不冲突，故重名（两个都叫「写作台」）也各自落独立数据。

## data/registry.json（全局模块目录示例）

```json
{
  "todo":      { "title": "待办", "category": "builtin", "url": "modules/todo.html",      "builtin": true },
  "notes":     { "title": "便签", "category": "builtin", "url": "modules/notes.html",     "builtin": true },
  "daily":     { "title": "日报", "category": "report",  "url": "modules/daily.html",     "builtin": true },
  "collector": { "title": "采集", "category": "report",  "url": "modules/collector.html", "builtin": true },
  "links":     { "title": "书签", "category": "builtin", "url": "modules/links.html",     "builtin": true },
  "habits":    { "title": "习惯", "category": "builtin", "url": "modules/habits.html",    "builtin": true },
  "invest":    { "title": "持仓", "category": "invest",  "url": "modules/invest.html",    "builtin": true },
  "budget":    { "title": "记账", "category": "finance", "url": "modules/budget.html",    "builtin": true },
  "crm":       { "title": "客户", "category": "sales",   "url": "modules/crm.html",       "builtin": true },
  "design":    { "title": "交付", "category": "design",  "url": "modules/design.html",    "builtin": true },
  "books":     { "title": "藏书", "category": "read",    "url": "modules/books.html",     "builtin": true },
  "mentor":    { "title": "谋定", "category": "invest",  "url": "http://127.0.0.1:8933/mentor.html",        "kind": "skillforge" },
  "pouch":     { "title": "锦囊", "category": "product", "url": "http://127.0.0.1:8952/prompt-pouch.html", "kind": "skillforge" }
}
```

> 内置模块（`builtin: true`）随技能自带静态页面，可按需新增（新增一个模块 = 在 `modules/` 加一份 HTML + 在此 registry 登记一条）；`kind: "skillforge"` 的集成条目 url 里写端口仅作示意，深度对接时会从该技能 user-config 读 PORT 自动补全，示例值不必与真实端口完全一致。

## data/workbenches/<name>.json（一个工作台实例 = 一组选装清单）

```json
{ "name": "默认工作台", "theme": "light", "layout": "top", "installed": ["todo", "notes", "daily"] }
```

- `installed` 里的 key 必须存在于 registry；不存在的 key 忽略并提示。
- `layout`：导航布局（`top` 顶栏 / `side` 侧栏），缺省 `top`；用户右上角「布局」按钮切换并写回本字段。
- `user-templates/` 里的文件与内置 templates/ 同构，属升级保护区（.preserve）。

## data/workbenches/<name>/<module>.json（该工作台的模块业务数据，按工作台隔离）

- 每个模块的业务数据存 `data/workbenches/<name>/<module>.json`，`<name>` 为工作台 key、`<module>` 为模块 key（如 `data/workbenches/default/todo.json`）；壳给模块 iframe 传 `?wb=<name>`，模块据此拼路径，首写由 serve.py PUT 自动建目录。
- 同一模块装在两个工作台 → 各自一份数据，互不串；字段结构见 data-contract.md。

## data/custom-themes.json（自定义主题，全局一份）

```json
{ "haibian": { "name": "海边度假", "bg": "#e0f2fe", "card": "#ffffff", "text": "#0c4a6e", "sub": "#64748b", "accent": "#0284c7", "accent2": "#f59e0b", "border": "#bae6fd", "hover": "#dbeafe" } }
```

- 用户 / AI 新增的自定义主题存这里（全局一份，跨工作台共享外观；`key` 建议用可读英文 slug，重名覆盖）。
- 字段 = 9 个色值：`bg`/`card`/`text`/`sub`/`accent`/`accent2`/`border`/`hover`/`shadow`（`shadow` 可选，缺省 `0 8px 24px rgba(0,0,0,.25)`）。
- 运行时：内置 19 套主题走 CSS 类（`html[data-theme="X"]`），自定义主题走 `assets/theme.js` 的 `applyDockTheme()` 把色值注入 `--dock-*` 变量；壳 / 模块 / 向导共用同一套逻辑，保证取色一致。
- 主题选择框 = 内置 19 套 + custom-themes 动态合并，`name` 作显示名。
