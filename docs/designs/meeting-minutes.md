# meeting-minutes（会议纪要生成器）· 设计文档

> 会议材料进 → 五段式会议纪要：行动项带负责人与截止时间，是汇报链源头。本技能实现入口为 [SKILL.md](../meeting-minutes/SKILL.md) 的「生成流程」，样式真相源为 [resources/reference.html](../meeting-minutes/resources/reference.html)。

## 1. 定位

整理会话口述 + 文字/文件/图片/录音材料，生成五段式会议纪要（会议信息 / 会议结论 / 议题讨论 / 决议与行动项 / 下次会议），对话输出 md 正文 + 落盘 md/txt/html/content-png 并自动打开 html。行动项带负责人与截止时间——日报/周报/月报/季报可直接引用会议行动项作为任务来源，是汇报链的源头。

## 2. 设计理念

1. **行动项是汇报链源头**：每条行动项必须带负责人与截止时间（三要素齐全）——纪要写完，任务就排上了
2. **五段式骨架行业无关 + 12 类会议类型词典**：周例会/项目评审/复盘会/客户会议等类型按词典取要素侧重与行动项模板（未提类型按 ROLE 画像推断）
3. **系列分组落盘**（v2+）：SERIES_GROUP=auto 时从会议主题提取稳定系列名（去日期词/序号词），落盘到 `meetings/{系列名}/`；未提取到回退月份平铺 `meetings/YYYY-MM/`；支持「把我旧纪要按系列整理」批量归置
4. **去口语化**：保留事实与数字，去掉「嗯/那个」等口语填充
5. **交付前自检硬门禁**：Playwright 零报错 + 分节卡断言 + 全页截图自查

## 3. 架构

```
meeting-minutes/
├── SKILL.md                      # 薄入口
├── user-config.md                # 用户配置（DISK/FORMATS/DIR/SERIES_GROUP/OPEN_HTML/TEMPLATE/ROLE/CONFIRM/DATA_SOURCES，CONFIG_VERSION: 3）
└── resources/
    ├── content-rules.md          # 要素提取 / 素材来源 / 五段式结构 / 写作风格
    ├── meeting-type-dictionary.md# 12 类会议类型词典
    ├── disk-and-html.md          # 落盘与截图规格
    ├── reference.html            # 样式真相源（五主题 + 换肤坞）
    └── usage-guide.md            # 咨询应答原样输出源
```

**产物契约**：html 头部 `<meta name="minutes-id">`（UUID v4 查重）+ `<meta name="sf-template" content="meeting-minutes@5">`；五主题换肤坞；落盘 `meetings/{系列名}/` 或 `meetings/YYYY-MM/`。

## 4. 工作流

0 读配置 → 1 提取会议要素（主题/日期/类型/地点/主持人/参会人）→ 2 收集会议内容（口述 + 材料合并去重）→ 3 内容归类与润色（五段式 + 行动项三要素）→ 4 会议类型词条 → 5 落盘与截图（系列分组落盘）→ 6 使用咨询。

写作口径：中文顿号序号；段内无内容写「暂无」；会议结论一句话 TL;DR + 核心决策 2-5 项；下次会议无信息写「待定」。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | 样式真相源 | 随升级更新，三者对齐 |
| `resources/content-rules.md` | 五段式结构与写作规范 | 随升级更新 |
| `user-config.md` | 用户配置唯一落点（含「📝 自定义模板」升级保护区） | 永不覆盖 |
| `meetings/` 落盘目录 | 用户纪要数据 | 绝不覆盖 |

## 6. 升级保护

- **CONFIG_VERSION=3**：v2 加 SERIES_GROUP: auto；v3 数据收集配置归位（DATA_SOURCES 唯一落点 user-config.md）
- **模板保全硬规则**：「📝 自定义模板」节原样保留一字不碰
- **产物回炉**：sf-template@5，浅升级（替换 style+脚本）/深升级（md 底稿重建），顺扫旧版主动提示
- **报修流程**：reference.html 立标准 → 比对定位 → 修复 → 自证 → 汇报

## 7. 后续路线

- 与报表五件套联动：行动项自动进入日报/周报的任务来源候选
- 录音转写接入（当前支持录音材料整理，可强化转写+校对闭环）
- 系列会议看板（同系列多期纪要的时间线视图）
