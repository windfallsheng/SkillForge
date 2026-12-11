# quarterly-report（季度总结生成器）· 设计文档

> 聚合 git 当季提交 + 会话口述，生成四段式季度总结（含环比/同比双基准），对话输出 + 四件套落盘。本技能实现入口为 [SKILL.md](../quarterly-report/SKILL.md) 的「生成流程」，样式真相源为 [resources/reference.html](../quarterly-report/resources/reference.html)。

## 1. 定位

把一个季度的工作变成一份四段式季度总结：**季度概览 / 季度关键成果 / 问题与改进 / 下季度计划**。报表家族中口径最长的一份：核心数据卡带环比（较上季度）+ 同比（较去年同期）双基准，概览附 Q1-Q4 季度走势图，支持全年 Q1-Q4 季度回顾模式。

## 2. 设计理念

1. **双基准对比**：数据卡数字必带环比上季度 + 同比去年同期（缺基准来源不作要求）——季度报告看趋势，单一数字无意义
2. **双时间线**：单季报按季度内 M1/M2/M3 月时间线 8-12 项；全季报（全年回顾）按 Q1/Q2/Q3/Q4 季度时间线
3. **汇报链联动**：当季内已生成的月报核心指标可直接引用（同源数据不重复统计），但季报必须有季度视角的独立判断，不把月报原文拼贴成季报
4. **双模板目录**（v5）+ **歧义先问**（五选一分流）+ **自检硬门禁**，与报表家族同构
5. **Q1-Q4 走势图**：概览卡附季度走势图，让一年趋势一目了然

## 3. 架构

```
quarterly-report/
├── SKILL.md              # 薄入口
├── user-config.md        # 用户配置（CONFIG_VERSION: 5）
├── resources/            # date-parsing / data-collection / content-rules
│                         # / industry-dictionary / disk-and-html / reference.html
├── templates/            # 内置模板
└── user-templates/       # 用户模板（.preserve 保护）
```

**数据通道**：优先 report-collector 采集器取数（git 当季提交 + 环比/同比双基准统计），未安装按 data-collection.md 手工路径降级。

**产物契约**：html 头部 `<meta name="quarterly-id">`（UUID v4 查重）+ `<meta name="sf-template" content="quarterly-report@5">`；五主题换肤坞；文件命名 `quarterly-report-YYYY-QN.html`。

## 4. 工作流

0.5 周期歧义分流 → 0 读配置与模板 → 1 解析季度（自然语言 → 目标季度区间）→ 2 收集数据（含双基准统计）→ 3 归类润色 → 4 画像词条 → 5 落盘截图 → 5.5 自检（断言季度概览/季度关键成果/问题与改进/下季度计划四张分节卡）→ 6 使用咨询。

写作口径：概览一句话 TL;DR + 4-6 项核心数据卡；成果段 8-12 项每项 20-40 字；问题三环（问题+影响+改进）；下季度计划 3-5 项目标各带量化指标与月度行动节点 M1/M2/M3。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | 样式真相源 | 随升级更新，三者对齐 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |
| `user-templates/*.md` | 用户模板 | .preserve 保护 |
| `templates/default.md` | 内置兜底模板 | 随升级更新 |

## 6. 升级保护

- **CONFIG_VERSION=5**：迁移链 v1→v5 与日报同构，备份 `.bak-时间戳` + 告知
- **模板保全硬规则**：迁移只动 yaml 块，用户模板一字不碰
- **无法迁移项三绝不** + AskUserQuestion 三选项
- **产物回炉**：sf-template@5，浅/深升级分级，顺扫旧版主动提示
- **报修流程**：reference.html 立标准 → 比对定位 → 修复 → 自证 → 汇报

## 7. 后续路线

- 与年报联动：全年四份季报自动上卷为年报输入（Q1-Q4 时间线直接复用）
- 跨季度同比走势图增强（近 8 季度趋势）
- 模板市场扩充（如战略回顾模板）
