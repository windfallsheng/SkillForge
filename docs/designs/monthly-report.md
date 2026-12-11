# monthly-report（月度总结生成器）· 设计文档

> 聚合 git 当月提交 + 会话口述，生成四段式月度总结，对话输出 + 四件套落盘。本技能实现入口为 [SKILL.md](../monthly-report/SKILL.md) 的「生成流程」，样式真相源为 [resources/reference.html](../monthly-report/resources/reference.html)。

## 1. 定位

把一个月的工作变成一份四段式月度总结：**月度概览 / 本月关键成果 / 问题与改进 / 下月计划**。数据来源：聚合各仓库 git 当月提交 + 会话口述 + 口头补充；开发类用户天然适配，非开发用户口述同样成稿。

## 2. 设计理念

1. **周级时间线**：关键成果按周 W1-W4 时间线组织 6-10 项，每项 20-40 字——月度颗粒度下自然呈现节奏感
2. **三环反思**：问题与改进每条走「问题+影响+改进」三环，杜绝只列问题不给解法
3. **量化优先**：概览卡数字必带环比上月基准；下月计划每项目标带量化指标与周级行动节点
4. **双模板目录**（v5）+ **歧义先问**（五选一分流）+ **自检硬门禁**，与日报/周报同族同构
5. **同源联动**：当月的周报、月报核心指标可互相引用，同源数据不重复统计

## 3. 架构

```
monthly-report/
├── SKILL.md              # 薄入口
├── user-config.md        # 用户配置（CONFIG_VERSION: 5）
├── resources/            # date-parsing / data-collection / content-rules
│                         # / industry-dictionary / disk-and-html / reference.html
├── templates/            # 内置模板
└── user-templates/       # 用户模板（.preserve 保护）
```

**数据通道**：优先 report-collector 采集器取数（git 当月提交聚合），未安装按 data-collection.md 手工路径降级。

**产物契约**：html 头部 `<meta name="monthly-id">`（UUID v4 查重）+ `<meta name="sf-template" content="monthly-report@5">`；五主题换肤坞；文件命名 `monthly-report-YYYY-MM.html`。

## 4. 工作流

0.5 周期歧义分流 → 0 读配置与模板 → 1 解析月份（自然语言 → 目标月份区间）→ 2 收集数据（采集器 + 口述合并去重）→ 3 归类润色（四段式按模板输出）→ 4 画像词条 → 5 落盘截图 → 5.5 自检（断言月度概览/本月关键成果/问题与改进/下月计划四张分节卡）→ 6 使用咨询。

写作口径：四段式骨架行业无关；中文顿号序号；段内无内容写「暂无」；术语/指标/里程碑主题/风险话术按画像词典六表叠加取词（未提职业按 user-config 六维画像）。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | 样式真相源 | 随升级更新，三者对齐 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |
| `user-templates/*.md` | 用户模板 | .preserve 保护 |
| `templates/default.md` | 内置兜底模板 | 随升级更新 |

## 6. 升级保护

- **CONFIG_VERSION=5**：迁移链与日报同构（v1→v5），备份 `.bak-时间戳` + 三段式告知
- **模板保全硬规则**：迁移只动 yaml 块，用户模板一字不碰
- **无法迁移项三绝不** + AskUserQuestion 三选项
- **产物回炉**：sf-template@5，浅/深升级分级，md 底稿重建，顺扫旧版主动提示
- **报修流程**：reference.html 立标准 → 比对定位 → 修复 → 自证 → 汇报

## 7. 后续路线

- 月报自动上卷当月周报核心指标（汇报链联动深化）
- 跨月趋势图：概览卡支持近 N 月走势（与季报/年报衔接）
- 模板市场扩充（如 OKR 月报模板）
