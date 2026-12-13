# 数据契约：模块 data/workbenches/<wb>/*.json 字段真相源

## 定位

本文件是「模块数据字段」的单一真相源。模块间跨读（如日报读待办）以本文件为准；改任一字段结构，必须同步改对应模块代码与本文件，grep 全文核对旧字段零残留。

## 通用约定

- 每个模块自管一份 `data/workbenches/<wb>/<key>.json`（`<wb>` 为当前工作台 key，由 iframe `?wb=` 传入；无则回落 `default`），壳不吞业务数据（壳只存 dock.json / registry.json / workbenches）。
- `id` 自增：`Math.max(现有 id, 0) + 1`。
- `ts`：`new Date().toISOString()`。
- 首写：文件不存在时，模块首次写入用 PUT 落盘（serve.py 写前自动备份到 backup/）。
- 跨模块只读：同源 iframe 用 `dataPath("<other>")` 读**同一工作台**的他模块数据（`data/workbenches/<wb>/<other>.json`），只读不写、不中转；写入仍归数据所属模块。

## 字段契约（按模块）

> ⚠️ 字段写错**不会报错**，只会显示为空（例如待办用 `done` 而非 `state`、习惯用 `name` 而非 `text`）。AI 或用户手写数据前必须对照本表；新增字段先改模块代码再改本表。

| 文件 | 顶层结构 | 数组元素字段 |
|:---|:---|:---|
| todo.json | `{ items: [] }` | `{ id, text, state: todo\|doing\|done, pri: 0\|1, ts }` |
| notes.json | `{ notes: [] }` | `{ id, text, color: gold\|blue\|green\|pink, pin: bool, ts }` |
| daily.json | `{ days: [] }` | `{ date: "YYYY-MM-DD", tasks, plan, risk }`（tasks/plan/risk 为纯文本） |
| collector.json | `{ updated, sources: [] }` | `{ key, type, last_scan, commits_7d, add, del, note }` |
| links.json | `{ links: [] }` | `{ id, title, url, ts }` |
| habits.json | `{ habits: [] }` | `{ id, text, days: ["YYYY-MM-DD"], ts }` |
| invest.json | `{ holdings: [] }` | `{ id, name, code, qty, cost, price, ts }` |
| budget.json | `{ entries: [] }` | `{ id, type: income\|expense, cat, note, amount, date: "YYYY-MM-DD", ts }` |
| crm.json | `{ leads: [] }` | `{ id, name, contact, amount, stage: lead\|contacted\|proposal\|negotiation\|won\|lost, ts }` |
| design.json | `{ items: [] }` | `{ id, name, type, due, state: draft\|review\|revise\|delivered, ts }` |

## 跨读示范：日报 ← 待办

`daily` 模块的「从待办带入」按钮：读**同工作台**的 `data/workbenches/<wb>/todo.json`，筛 `state !== "done"` 的未完成项，逐条追加到「今日任务」文本区（每行 `- <text>`，按文本去重，避免重复点击重复带入）。只读同工作台的 todo.json，写回仍落同工作台的 daily.json。

> 契约边界：跨读方只做「读 + 渲染」，不代写他模块数据；真需要多模块共享同一份真相源时，优先落成一份共享 data 文件（见 data-flow.md），而不是经壳中转。
