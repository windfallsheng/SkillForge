# one-pager（一页纸海报）· 设计文档

> 一句话主题进 → 一屏海报出：32 套布局 × 25 套主题正交组合出 800 种版式。本技能实现入口为 [SKILL.md](../one-pager/SKILL.md) 的「生成流程」，样式真相源为 [resources/reference.html](../one-pager/resources/reference.html)。

## 1. 定位

把一个主题 / 一句话想法变成**一页纸 HTML 海报**（大标题 + 金句 + 要点块 + 页脚，纵向一屏、适合分享/打印/截图）。内置 32 套布局模板（七组流派：现代主义/编辑出版/数据商务/艺术流派/国风雅韵/先锋实验/场景专用）× 25 套配色主题，随点随切；`?shot` 参数可截出 PNG。用户说「专业设计」时走七步专业设计引导。

## 2. 设计理念

1. **正交组合**：模板管布局骨架、主题管配色变量，32×25=800 种版式正交组合——两坞（模板坞七组流派分组 + 主题坞 5×5 色点）默认折叠成胶囊把手不遮正文
2. **一屏原则**：海报纵向一屏展示（内容自适应缩放不滚出第二屏）；要点块 3-5 条每条 15-30 字，禁止长篇大论
3. **设计专属清爽底**：无噪点/网格/星点/扫描线氛围层，背景只有纯色→细腻线性渐变，设计感全靠版式与配色本身（与报表家族的科技氛围刻意区分）
4. **Pro 七步引导**：需求诊断 → 信息架构 → 版式 → 配色 → 字体 → 焦点 → QA，每步给推荐+理由，可确认/改选/「你定」，生成后附四段式设计说明
5. **内容问清再动**：主题句不够明确时先与用户确认标题/要点口径，不猜

## 3. 架构

```
one-pager/
├── SKILL.md              # 薄入口（32 模板 + 25 主题清单内嵌）
├── user-config.md        # 用户配置（TEMPLATE/THEME/TPL_DIR/DIR/OPEN_HTML/SHOT/ASPECT，CONFIG_VERSION: 4）
└── resources/
    ├── reference.html    # 样式真相源（32 模板 + 25 主题全集）
    ├── content.md        # 内容提炼规则
    ├── design-process.md # Pro 七步专业设计引导
    ├── user-template-example.html  # 用户模板三段式注释约定
    └── usage-guide.md    # 咨询应答原样输出源
```

**产物契约**：`<DIR>/<主题slug>/` 子目录三件套成组——`poster.html` + `poster.md`（内容底稿）+ `poster.png`（SHOT 截图）；html 头部 `<meta name="poster-id">`（UUID v4 查重）+ `<meta name="sf-template" content="one-pager@15">`。

**TPL_DIR 用户模板库**：目录外、升级不覆盖；`*.html` 模板文件按三段式注释约定内嵌，模板坞出现「我的模板」分组。

## 4. 工作流

0 读配置 → 0.5 Pro 模式七步引导（可选，取代默认提炼草稿）→ 1 内容提炼（问清再动）→ 2 生成 HTML（先 Read reference.html 骨架替换数据）→ 2.5 自检（pageerror 零容忍 + 一屏无溢出 + SHOT 截图）→ 3 使用咨询。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | 样式真相源（32 模板 + 25 主题） | 随升级更新 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |
| `TPL_DIR/*.html` | 用户模板库 | 技能目录外，永不覆盖 |
| `<DIR>/<slug>/poster.md` | 内容底稿（深升级重建源） | 用户数据，绝不覆盖 |

## 6. 升级保护

- **CONFIG_VERSION=4**：迁移链 v1→v4——v2 加 TEMPLATE、v3 加 TPL_DIR、v4 TPL_DIR auto 落点从 `~/.skillforge/user-templates` 改为与海报库根目录平级（发现旧位置有模板而新位置空时自动迁移并告知）
- **产物回炉**：sf-template@15，浅升级（替换 style+脚本）/深升级（md 底稿重建），重建沿用原页 poster-id（换 ID = 模板/主题记忆失联）；顺扫两种形态（新子目录 `<slug>/poster.html` + 旧平铺 `poster-*.html`）筛旧版
- **报修流程**：reference.html 立标准 → 比对定位 → 修复 → 自证 → 汇报
- **文档同步自检纪律**：grep 全仓新旧词零残留

## 7. 后续路线

- 模板与主题持续扩充（目标 40+ 模板、30+ 主题，正交组合继续放大）
- Pro 设计引导沉淀：用户每次改选的历史作为下次推荐的先验
- PNG 截图规格扩展（竖版 1080×1920 手机壁纸档）
