# 数据流规格：模块间数据打通约定

## 分层：壳管挂载，契约管打通

- **壳（iframe）管挂载**：标签页切换改 iframe src，模块各自独立渲染；
- **数据打通走契约**：模块间共享数据靠「数据契约 + postMessage」，不靠把业务数据耦合进壳；字段级契约见 [data-contract.md](data-contract.md)（每个 `data/workbenches/<wb>/<key>.json` 的字段结构真相源）。

## 三条约定

1. **数据各归其位**：每个模块自己管自己的 data/workbenches/<wb>/*.json，壳不吞业务数据（壳只存 dock.json / registry.json / workbenches）；
2. **postMessage 总线**：跨模块消息（装/卸联动、主题切换、数据引用）经 postMessage 收发，消息带 `{from, to, type, payload}` 头；未知消息忽略，不抛错；
3. **多文件隔离**：模块若有 localStorage 记忆，键按各自页内嵌唯一 ID（UUID v4）命名空间——多份产物、多个工作台互不串台。

## 数据单元（与部署模式无关）

一个工作台 = 一个自包含单元，两件套：

```
data/workbenches/<key>.json     元信息 {name, theme, layout, installed}
data/workbenches/<key>/<模块>.json   该台全部业务数据
```

三种部署模式（聚合 / 子目录 / 独立）只决定**有几个实例、壳在哪**，不改变单元内部结构——所以备份（`backup/<key>/`）、单台导出（`/export?workbench=<key>`）、单台导入（409 + `conflict=replace|new`）在任何模式下行为一致，多个目录并存也不会串数据（key 是 UUID v4，各实例独立生成）。

**实例级文件不随台走**：`dock.json`（索引 + active_workbench）、`registry.json`（模块目录）、`custom-themes.json`（自定义主题）、`templates/`（内置模板）。单台导入只做三件事：替换该 key 单元、更新索引里该行（不改 `active_workbench`）、把包里 `_theme.json` 指向的主题并入（已存在则跳过），并回报 `missing`（该台 installed 里目标实例没装的模块）。

## 主题同步

壳切换主题时，经 postMessage 或 iframe query 把 `theme` 下发给当前模块；模块自行套用，壳不强制。

## 边界

- **SkillForge 技能（kind: "skillforge"）**：虽与本机端口跨源，但因「端口已知 + 数据契约共享」，仍可走深度对接——版本戳感知、端口自动发现、data 真相源读写、主题 hint 下发；
- **第三方 / 自托管 / 公网（kind: "generic"）**：默认不同源、无共享契约，无法 postMessage 互通——视为「只读外链」或「各自独立」，不强行打通；
- 真需要跨模块共享数据时，优先落成一份共享的 data 真相源（如 report-collector 的五报共用），而不是让壳中转。
