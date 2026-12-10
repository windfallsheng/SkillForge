# article-to-html（文章装裱师）· 设计文档

> Word/MD/纯文本文章 → 独立排版 HTML + 每章 Retina 截图。本技能实现入口为 [SKILL.md](../article-to-html/SKILL.md) 的「Workflow」，样式真相源为 [resources/reference.html](../article-to-html/resources/reference.html)。

## 1. 定位

把任意文章（Word / Markdown / 纯文本）装裱成一份排版精致的独立 HTML 页面，并按章节截出规格统一的 Retina 截图——公众号配图、内部发布、文章归档一条龙。同时支持对已有 HTML 的「只美化」「只截图」快捷分支。

## 2. 设计理念

1. **字体白名单锁死**：全页只有两个字体家族——思源黑体（SIL OFL 1.1）+ Roboto（Apache 2.0，本地 woff2），均为免费可商用；字体栈绝对纯粹（`--sans`/`--mono` 零兜底），宁可缺字方框不可静默回退——合规性高于美观性
2. **图表重绘不嵌图**：源文档内嵌图片逐张 Read 后用 HTML/CSS 矢量重绘——位图截图会糊，矢量在 Retina 下永远锐利
3. **六款版式按气质选**：暗色封面长文 / 文艺排版 / 极简白 / 终端极客 / 卡片流 / 报纸分栏，按文章气质推荐，拿不准让用户挑
4. **零侵权核查硬门禁**：生成后 grep 扫描品牌字体与外部资源，任何命中必须清零才交付
5. **先确认后截图**：HTML 交付后 RunPreview + AskUserQuestion，满意才截图；至多 3 轮调整

## 3. 架构

```
article-to-html/
├── SKILL.md              # 薄入口（全流程 + 快捷分支 + Pitfalls）
├── design-system.md      # 设计系统：六款版式风格菜单 + CSS 变量 + 组件模式
├── user-config.md        # 用户配置（THEME/DIR，CONFIG_VERSION: 3）
├── resources/
│   ├── reference.html    # A 款骨架与 18 组件全集（设计真相源）
│   └── usage-guide.md    # 咨询应答原样输出源
└── scripts/              # extract_docx / download_roboto / install_sourcehan / inline_fonts
```

**产物契约**：html 头部 `<meta name="article-id">`（UUID v4 查重，主题记忆按 ID 命名空间隔离）+ `<meta name="sf-template" content="article-to-html@4">`；四主题（tech/gold/forest/plum）换肤坞；标准版 + 单文件自包含版（Roboto base64 内嵌）。

**产物形态**：`<标题>.html` + `assets/fonts/` + `文章截图/<标题slug>/C00-C13.png`（1460px 统一宽度）。

## 4. 工作流

0 意图分流（全流程/只美化/只截图/问用法，识别词表对号入座）→ 1 解析源文档（docx 用 extract_docx.py；md/txt 直接 Read）→ 2 准备字体（Roboto 下载 + 思源黑体检测安装）→ 2.5 按气质选版式 → 3 构建 HTML（先 Read reference.html，分片追加）→ 3.5 零侵权核查（grep 清零）→ 4 本地交付 → 4.5 用户确认（先确认后截图）→ 5 截图（Browser 子代理 / headless 兜底，字体自检双 true）→ 6 快捷分支（只截图/只美化已有 HTML）。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | A 款设计真相源（与 design-system.md 冲突时它说了算） | 随升级更新 |
| `design-system.md` | 六款版式风格菜单 + 组件模式 | 随升级更新 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |
| `scripts/*.py` | 确定性工具（docx 解析/字体下载/内嵌） | 随升级更新 |

## 6. 升级保护

- **CONFIG_VERSION=3**：v1→v2 新增 DIR: auto + DIR_MAC/DIR_WIN（产物落盘根目录，auto 按系统选、不存在回退主目录、口头指定优先）；v2→v3 DIR 单字段化（跨系统写法统一）——DIR 不再支持 auto，直接写 ~/xxx（macOS/Linux，$HOME 亦可）或 %USERPROFILE%\xxx（Windows，~ 亦可）或绝对路径，~ 展开由 AI 执行时按当前系统完成
- **无法迁移项三绝不**：绝不静默 / 绝不丢失（.bak-时间戳）/ 一次说清，AskUserQuestion 三选项
- **产物回炉**：sf-template@4，浅升级（替换 style+脚本）/深升级（md 底稿重建，无底稿提取旧 html 正文）；升级前比对 html 与 md 底稿判断手改状态
- **报修流程**：reference.html 立标准 → 比对定位 → 修复 → 自证 → 汇报

## 7. 后续路线

- 六款版式扩充（如杂志双栏、学术论文版式）
- 截图规格扩展（长图拼接、封面竖版 9:16）
- 单文件版增量更新（改 CSS 不动字体重铸）
