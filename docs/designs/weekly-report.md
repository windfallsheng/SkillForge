# weekly-report（周报生成器）· 设计文档

> 多源数据 → 四段式工作周报（含本周结论三句），对话输出 + 四件套落盘。本技能实现入口为 [SKILL.md](../weekly-report/SKILL.md) 的「生成流程」，样式真相源为 [resources/reference.html](../weekly-report/resources/reference.html)。

## 1. 定位

把一周的工作变成一份四段式周报：**本周结论三句 + 本周任务进度 / 下周计划 / 风险阻塞点 + 本周概览卡**。与日报同族（同源数据通道、同款页面主题、同套机制），差异在周期口径：周一起点、WEEK_END 周结束日可配置（默认周五，可改周日）。

## 2. 设计理念

1. **结论先行**：本周结论三句打头（最重要的结果 / 值得处理的变化 / 下周优先的动作），与 TL;DR 呼应不重复——上级只看前三句也够
2. **双基准对比**：概览卡同取上周数据供环比，数字凡有对比基准必带
3. **双模板目录**（v5）：内置 `templates/` 随升级更新、用户 `user-templates/` 永不覆盖，查模板顺序 user-templates → templates → default 兜底
4. **歧义先问**：未言明周期的「写总结」先 AskUserQuestion 五选一分流
5. **交付前自检硬门禁**：Playwright 零报错 + 三张分节卡断言 + 全页截图自查

## 3. 架构

```
weekly-report/
├── SKILL.md              # 薄入口
├── user-config.md        # 用户配置（CONFIG_VERSION: 5，含 WEEK_END）
├── resources/            # date-parsing / data-collection / content-rules
│                         # / industry-dictionary / disk-and-html / reference.html
├── templates/            # 内置模板
└── user-templates/       # 用户模板（.preserve 保护）
```

**数据通道**：与日报同构——优先 report-collector 采集器统一取数，DATA_SOURCES 唯一真相源在采集器侧。

**产物契约**：html 头部带 `<meta name="weekly-id">`（UUID v4 查重）+ `<meta name="sf-template" content="weekly-report@5">`；五主题换肤坞；落盘子目录名 = 当周最后一天（WEEK_END）日期。

## 4. 工作流

0.5 周期歧义分流 → 0 读配置与模板 → 1 解析周（周一起点、WEEK_END 结束日）→ 2 收集数据（含上周数据供环比）→ 3 归类润色 → 4 行业词条 → 5 落盘截图 → 5.5 自检（硬门禁）→ 6 使用咨询。

写作口径：任务进度 5-15 点每点 30-60 字；用时单位 X.XD（1D=8H），估算值注明「约」；计划点带进度百分比 + 预估用时 + 完成标准；风险点四环；流水无主语、结论归因处允许「我」；落笔前五问自检（结论/基准/闭环/可验证/归属）。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | 样式真相源 | 随升级更新，三者对齐 |
| `user-config.md` | 用户配置唯一落点（WEEK_END 可改周结束日） | 永不覆盖 |
| `user-templates/*.md` | 用户模板 | .preserve 保护 |
| `templates/default.md` | 内置兜底模板 | 随升级更新 |

## 6. 升级保护

- **CONFIG_VERSION=5**：迁移链 v1→v5 与日报同构（THEME → DATA_SOURCES → 配置归位 → 模板文件化），备份 `.bak-时间戳` + 告知
- **模板保全硬规则**：迁移只动 yaml 块，用户模板节与 user-templates/ 一字不碰
- **无法迁移项三绝不** + AskUserQuestion 三选项
- **产物回炉**：sf-template@5，浅升级（替换 style+脚本）/深升级（md 底稿重建），顺扫旧版主动提示
- **报修流程**：以 reference.html 立标准，修跑偏处，自证，汇报

## 7. 后续路线

- 周报自动引用本周已生成日报的核心数据（汇报链上卷）
- 周结束日自定义后的跨周统计口径校验提示
- 模板市场扩充（如管理层周报精简模板）
