# 定制模块生成契约：AI 帮用户造模块的标准

> 「搭功能」任务落地时，覆盖不了的模块由 AI 按本契约定制生成。定制模块与内置模块
> 同构（同款数据隔离、同款主题适配、同款升级规则），保证生成即能用、升级不弄丢。

## 一、文件与数据布局

| 资产 | 位置 | 说明 |
|:---|:---|:---|
| 模块页面 | `<DIR>/modules/<key>.html` | 单文件 HTML；`<DIR>` 是用户工作台实例目录，升级只覆盖技能包不覆盖用户目录，定制模块天然安全 |
| 业务数据 | `<DIR>/data/workbenches/<wb>/<key>.json` | 按工作台实例隔离（`wb` 参数定位，无参回落 default），模块只读自己这份 |
| registry 登记 | `<DIR>/data/registry.json` | 追加 `"<key>": {title, category, url, builtin, desc}`，`builtin: false` 标记用户定制模块 |
| 挂载 | `<DIR>/data/workbenches/<active>.json` | 在 `installed` 数组追加 `<key>`，挂进当前工作台 |

## 二、页面标准形态（照内置模块写，如 resources/modules/notes.html）

```
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta name="sf-template" content="dock@17">        ← 版本戳随壳
<script src="../assets/store.js"></script>          ← SFStore 读写
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>XX · Dock</title>
<link rel="stylesheet" href="../assets/module.css"> ← 主题令牌样式
<style> …模块自身样式，全部用 var(--dock-*) 变量… </style>
</head>
<body>
<div class="wrap">
  <div class="hd"><h1>模块名</h1><span class="hint">一句话说明</span></div>
  …表单/列表/卡片…
</div>
<div class="toast" id="toast"></div>
<script src="../assets/theme.js"></script>
<script>
/* 工作台数据隔离 */
var WB = new URLSearchParams(location.search).get("wb") || "default";
function dataPath(k) { return "../data/workbenches/" + WB + "/" + k + ".json"; }
/* 读数据 → 空则写示例种子 → 渲染 → 写回 SFStore.put */
</script>
</body>
</html>
```

硬性要求：

1. **零外部依赖**：纯原生 HTML/CSS/JS，禁引 CDN/字体/图标库/框架——离线可用是底线。
2. **主题随壳**：颜色只准用 `var(--dock-card)`/`var(--dock-border)`/`var(--dock-sub)`/`var(--dock-accent)` 等模块令牌（见 assets/module.css），禁硬编码色值；图标用内联 SVG（1.5px 描边、currentColor、统一风格），禁 emoji 当图标。
3. **数据隔离**：只读写 `data/workbenches/<wb>/<key>.json` 自己这份；`wb` 参数定位（模块页由壳以 `?wb=<key>&theme=<t>` 载入）。
4. **示例数据种子**：页面首次读数据为空时，写入 3-8 条贴近场景的示例数据（「看看效果」时用户一眼看懂用法），字段与真实数据同构。
5. **返回仪表盘**：页面顶栏左侧必带「← 返回仪表盘」按钮（`window.parent.location.hash` 切回 landing）。
6. **手机端可用**：375px 窄屏表单换行、网格单列，不横向溢出。

## 三、数据 schema 约定

- 每模块一份 JSON：`{ "items": [ …条目… ] }`，条目结构按场景字段定（如 books：`{id, title, author, status, rating, progress}`）。
- `id` 用自增整数（`(max||0)+1`）或时间戳，不撞即可；时间字段写 `YYYY-MM-DD` 或 `HH:MM` 明文，不存 Date 对象。
- 写回统一走 `SFStore.put(dataPath("<key>"), data)`（PUT 写前自动备份）；读用 `SFStore.get` 失败时回退空结构 + 种子数据。
- **不加字段迁移逻辑**：示例数据与真实数据同构，用户从示例改成自己的就是字段全量使用。

## 四、registry 登记格式

```json
"books": { "title": "藏书", "category": "read",
           "url": "modules/books.html", "builtin": false, "desc": "书架三态/评分/进度" }
```

- `key`：英文小写 slug（模块数据文件名），语义可读（books/train/menu/shop…）；与已登记 key 撞名时报用户「同名模块已存在，换名或覆盖」。
- `category`：场景标签（read/fitness/food/shop/class/home…），市场按类展示。
- `builtin: false`：用户定制模块（区别于技能包内置模块），卸载只删数据不删页面文件。

## 五、生成流程与验收

**生成流程**（AI 代笔，全程备份）：

1. 按场景方案的字段与交互设计写 `<DIR>/modules/<key>.html`（可先在工作区写再 `cp`，或直接落盘）。
2. 写 registry 登记（写前备份 `registry.json.bak-<时间戳>`，滚动留 3 份）；挂载 `installed` 追加 `<key>`（同样备份）。
3. 机器校验：`python3 -c "import json;json.load(open('<DIR>/data/registry.json',encoding='utf-8'))"` 与 workbenches JSON 均解析通过；页面零外部依赖（grep `https?://` 无命中）。
4. 收尾告知：「刷新工作台即可看到『XX』模块；数据存在 `data/workbenches/<wb>/<key>.json`，示例数据可直接改成你自己的」。

**验收标准**（任一不过则修）：

- [ ] 页面在壳 iframe 内打开零 pageerror、渲染出示例数据
- [ ] 增删改查走通（表单加一条 → 刷新还在 → 删除不残留）
- [ ] 壳切主题模块跟色（读 theme 参数应用 applyDockTheme）
- [ ] 切换工作台数据不串（`?wb=` 不同读不同 JSON）
- [ ] 手机 375px 无横向滚动

## 六、升级与用户改动的边界

- **技能包升级不碰用户模块**：升级只覆盖技能包自带的 resources/modules/ 与壳页；`<DIR>/modules/<key>.html`（用户实例目录）与 registry 里 `builtin:false` 的条目一概不动。
- **用户改内置模块**：用户若改了技能包内置模块页（如把 notes.html 改成自己的），升级覆盖会丢失——发现时提示「你的改动会被升级覆盖，需要我帮你把这份另存为定制模块吗？」
- **定制模块想转内置**：多次场景沉淀验证通用的模块，由维护者搬进技能包 resources/modules/ 并把 registry 条目 `builtin` 置 true（升级随技能包分发，老用户目录的旧版页面升级时被覆盖为技能包版，数据不动）。
