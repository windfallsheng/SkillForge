# spec-doc2spec（文档 → Markdown）· 设计文档

> Word/PDF/Markdown 文档 → 结构化 Markdown：Pandoc 机械转换 + AI 全程校对防错。本技能实现入口为 [SKILL.md](../spec-doc2spec/SKILL.md) 的「生成流程」。

## 1. 定位

把 Word / PDF / Markdown 文档转成高质量结构化 Markdown，可选「需求加工档」（整理成需求规格 + 功能单元切片）。与 spec2doc 互为逆过程：doc2spec 是「文档进 → Markdown 出」，spec2doc 是「Markdown 出 → 文档交付」。

## 2. 设计理念

1. **机械产物只作底稿**：Pandoc 对复杂表格（合并单元格拆裂）、文本框（内容丢失）、图片（EMF 浏览器不可渲染）、修订痕（删除线残留）有已知局限——转换产物一律只作底稿，AI 必须对照原文逐段校对、纠错补漏后再整理成稿
2. **双通道完整性比对**：Pandoc 同时出 gfm（结构版）与 plain（纯文本版），量化校验断言 + 双通道比对，保证零丢段
3. **图片全链处理**：提取到 IMG_DIR 拍平（无 media/ 残留）、引用校验、EMF/WMF 跨系统转 PNG（soffice → qlmanage → magick 按系统探测）
4. **底稿溯源**：00-converted.md 底稿保留溯源，整理稿（01-正文.md）另写不覆盖底稿
5. **疑点进澄清清单**：有疑点进 _clarify.md，不臆造内容

## 3. 架构

```
spec-doc2spec/
├── SKILL.md              # 薄入口（含跨系统安装指引）
├── user-config.md        # 用户配置（OUTPUT_DIR/IMG_DIR/EMF_POLICY/CONFIRM，CONFIG_VERSION: 2）
└── resources/
    ├── checklist.md      # AI 校对清单（量化断言 + 双通道比对 + 专项排查）
    ├── images.md         # 图片处理（拍平/引用校验/EMF 转 PNG）
    ├── structure.md      # 输出目录规则与整理规范
    └── usage-guide.md    # 咨询应答原样输出源
```

**产物形态**：`{文档名}-spec/` 子目录——`00-converted.md`（机械底稿）+ `00-plain.txt`（纯文本底稿）+ `01-正文.md`（整理稿）+ 可选 `01-需求规格.md`/`requirements/`（需求加工档）+ README 索引 + `_clarify.md`。

**格式路由**：`.docx` 走 Pandoc；`.md` 直接 Read（跳过转换、校对照做）；`.pdf` 先 LibreOffice 转 docx（保留图片版式）再走 docx 路径，无 LibreOffice 降级 pdftotext 纯文本。

## 4. 工作流

0 读配置 → 1 依赖检测（pandoc --version，未装输出安装指引并停止）→ 2 格式路由 → 3 建目录 + Pandoc 机械转换（cd 到输出目录执行，图片引用路径才正确）→ 4 AI 逐段校对（量化断言 + 双通道比对 + 专项排查，直接在 00-converted.md 上修正）→ 5 图片处理（拍平 + EMF 转 PNG + 抽检）→ 6 AI 整理与落盘（去噪 + 表格列表修复 + 图片引用就位；需求加工档按需）→ 7 报告（产出路径/章节清单/校对记录/待澄清点）。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/checklist.md` | 校对防错规范真相源 | 随升级更新 |
| `resources/structure.md` | 输出目录与整理规范 | 随升级更新 |
| `00-converted.md` | 机械底稿（溯源保留） | 生成产物，不覆盖 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |

## 6. 升级保护

- **CONFIG_VERSION=2**：v1→v2——OUTPUT_DIR 绝对路径模式同样按 {文档名}-spec/ 建子目录（多文档互不覆盖）；PDF 输入改 LibreOffice 转 docx 优先；图片提取改「输出目录内执行 pandoc + media/ 拍平」
- **文档同步自检纪律**：改任一文件后 grep 全仓核对新旧词零残留
- 无 HTML 产物 → 无回炉机制；源文档只读不写

## 7. 后续路线

- 需求加工档增强：与 SpecCore unitize/analyze 流程衔接（切片直接可喂任务拆分）
- .docx 复杂排版（公式/脚注/批注）转换能力补强
- 批量转换模式（目录级多文档并行 + 汇总索引）
