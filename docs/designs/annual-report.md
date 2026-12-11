# annual-report（年度总结生成器）· 设计文档

> 聚合各仓库 git 全年提交 + 会话口述，生成五段式年度总结，对话输出 + 四件套落盘。本技能实现入口为 [SKILL.md](../annual-report/SKILL.md) 的「生成流程」，样式真相源为 [resources/reference.html](../annual-report/resources/reference.html)。

## 1. 定位

把一年的工作变成一份五段式年度总结：**年度概览 / 核心成果与里程碑 / 经验与成长 / 不足与反思 / 新年展望与规划**。报表家族口径最长的一份，也是「不足与反思」与「经验与成长」两块独有的深度沉淀——日报写事、年报写人。

## 2. 设计理念

1. **五段式骨架行业无关**：概览（一句话 TL;DR + 3-6 项核心数据卡）/ 成果里程碑（Q1-Q4 时间线 8-12 项）/ 经验成长（3-5 条）/ 不足反思（2-4 条三环：问题+影响+改进）/ 新年展望（3-5 项目标各带量化指标与分季度行动节点）
2. **标题变量化**：标题 = 年份前缀 + 行业词典标题变量（职业不同、标题气质不同）
3. **全年视角**：成果按 Q1-Q4 季度时间线，与四份季报直接衔接
4. **双模板目录**（v5）+ **歧义先问**（五选一分流）+ **自检硬门禁**，与报表家族同构
5. **反思有方法**：不足反思走三环（问题+影响+改进），新年展望带分季度行动节点——不写口号写路径

## 3. 架构

```
annual-report/
├── SKILL.md              # 薄入口
├── user-config.md        # 用户配置（CONFIG_VERSION: 5）
├── resources/            # date-parsing / data-collection / content-rules
│                         # / industry-dictionary / disk-and-html / reference.html
├── templates/            # 内置模板
└── user-templates/       # 用户模板（.preserve 保护）
```

**数据通道**：优先 report-collector 采集器取数（git 全年提交聚合），未安装按 data-collection.md 手工路径降级；会话口述与口头补充合并去重。

**产物契约**：html 头部 `<meta name="annual-id">`（UUID v4 查重）+ `<meta name="sf-template" content="annual-report@6">`；五主题换肤坞；文件命名 `annual-report-YYYY.html`。

## 4. 工作流

0.5 周期歧义分流 → 0 读配置与模板 → 1 解析年度（自然语言 → 目标年度区间）→ 2 收集数据（git 全年 + 口述）→ 3 归类润色（五段式按模板输出）→ 4 画像词条 → 5 落盘截图 → 5.5 自检（断言五张分节卡）→ 6 使用咨询。

写作口径：中文顿号序号；段内无内容写「暂无」；量化优先杜绝空话套话；行业术语/指标/里程碑主题/风险话术按画像词典六表叠加取词（未提职业按 user-config 六维画像）。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | 样式真相源 | 随升级更新，三者对齐 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |
| `user-templates/*.md` | 用户模板 | .preserve 保护 |
| `templates/default.md` | 内置兜底模板 | 随升级更新 |

## 6. 升级保护

- **CONFIG_VERSION=5**：迁移链与报表家族同构（THEME → DATA_SOURCES → 配置归位 → 模板文件化），备份 `.bak-时间戳` + 告知
- **模板保全硬规则**：迁移只动 yaml 块，用户模板一字不碰
- **无法迁移项三绝不** + AskUserQuestion 三选项
- **产物回炉**：sf-template@6，浅/深升级分级，md 底稿重建，顺扫旧版主动提示
- **报修流程**：reference.html 立标准 → 比对定位 → 修复 → 自证 → 汇报

## 7. 后续路线

- 年度时间轴可视化：成果段升级为可交互时间轴（点击展开细节）
- 跨年对比：概览卡支持与上一年度双基准
- 模板市场扩充（如管理层年度述职模板）
