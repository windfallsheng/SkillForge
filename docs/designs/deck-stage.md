# deck-stage（登台）· 设计文档

> 报告五件套 / 散装素材 → 专业 .pptx 演示文稿：常规页原生可编辑 + 封面/结尾 HTML 截图保真。本技能实现入口为 [SKILL.md](../deck-stage/SKILL.md) 的「生成流程」，版式真相源为 [resources/pptx-builder.js](../deck-stage/resources/pptx-builder.js)。

## 1. 定位

把日报/周报/月报/季报/年报的产出（md/HTML/口述大纲）或散装素材（目录/文件/随手文字）转成专业 .pptx 演示文稿——写报告 → 放映（magic-deck）→ 登台（本 skill），汇报链最后一公里闭环。与 magic-deck 分流：本技能产 **.pptx 可编辑文件**（PowerPoint/WPS 打开可改），magic-deck 产 HTML 网页幻灯片。

## 2. 设计理念

1. **三问交互模型**：素材（四通道：目录/文件/贴文字/口述主题）→ 页结构大纲表确认 → 成片方式（A 一键成片 / B 逐页确认），一问不跳
2. **混合模式**：常规页原生生成（文本/数据卡/时间线/柱图/饼图/折线全部可编辑）；封面与结尾页 HTML 截图贴图（视觉保真）——编辑性与美观性各取所长
3. **视觉与报告同源**：五主题（tech/biz/mono/light/warm）+ 五段节色（蓝概览/绿成果/紫成长/玫红反思/橙展望），与年报 HTML 同款令牌
4. **页面与数据分离**：data.json 只含结构化内容，绝不含版式参数（颜色/位置由 builder 主题令牌决定）——改样式不动数据，改数据不动样式
5. **零外部网络**：PptxGenJS 装本地 node_modules，截图用本地 Chrome/Edge headless，pptx 双击即开

## 3. 架构

```
deck-stage/
├── SKILL.md                  # 薄入口（三问交互 + 意图边界）
├── user-config.md            # 用户配置（DIR/THEME/OPEN_PPTX/CONFIRM/MODE/AUDIENCE/NOTES，CONFIG_VERSION: 2）
└── resources/
    ├── data-schema.md        # data.json schema + 段落映射（年报五段/季报四段… → 页类型与节色）
    ├── pptx-builder.js       # 版式真相源（PptxGenJS，本地 node_modules 离线可用）
    ├── cover-template.html   # 封面/结尾截图底版（静态版式，1280×720）
    └── usage-guide.md        # 咨询应答原样输出源
```

**页类型**：`cover-image`/`closing-image`（HTML 截图保真）+ `overview`/`timeline`/`bullets`/`chart`/`chart-pie`/`chart-line`（原生可编辑）；timeline 每页 8 条、bullets 每页 6 条自动续页；bullets 可配图（绝对路径，第一页带图）；每页可带演讲备注（notes/notesList）。

**产物契约**：16:9 pptx；同名已存在加日期后缀不覆盖；`unzip -l` 校验 slide 数与 data.json pages 一致 + `PPTX_OK` 输出。

## 4. 工作流

0 读配置 → 1 三问交互（素材 → 骨架大纲表 → 成片方式，MODE 未配置默认 B 逐页确认）→ 2 结构化提炼（读 data-schema.md 段落映射）→ 3 封面/结尾截图（无现成素材时：cover-template.html 替换 COVER 对象 → Chrome headless 1280×720）→ 4 生成 pptx（写 data.json → node pptx-builder.js）→ 5 交付前自检（硬门禁：文件存在 >20KB + unzip slide 数校验 + PPTX_OK）→ 6 落盘与打开 → 7 使用咨询。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/pptx-builder.js` | 常规页版式真相源 | 版式改动只改此处并同步 data-schema.md |
| `resources/cover-template.html` | 封面/结尾截图底版 | 视觉改动只改此处（静态无动画，截图零风险） |
| `resources/data-schema.md` | data.json schema 与段落映射 | 与 builder 同步更新 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |

## 6. 升级保护

- **CONFIG_VERSION=2**：发现版本不一致 → 备份 `.bak-时间戳` → 迁移 → 告知；无法迁移项三绝不 + AskUserQuestion 三选项
- **报修流程**：立标准（cover-template.html + pptx-builder.js + data-schema.md）→ 分诊（封面重截 / data.json 比对定位）→ 修复 → 自证（unzip 校验 + PPTX_OK）→ 汇报
- 无 HTML 产物 → 无回炉机制；产物 pptx 同名加日期后缀防覆盖

## 7. 后续路线

- 与报表五件套深联动：报表生成后一键「登台」（素材通道自动取最新报告）
- 更多原生图表类型（条形图/面积图/雷达图）
- 演讲备注生成器增强（按 AUDIENCE 画像自动写过渡话术）
