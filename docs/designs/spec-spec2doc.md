# spec-spec2doc（Markdown → Word/PDF）· 设计文档

> Markdown 文档 → Word/PDF 交付稿：Pandoc 机械转换 + AI 排版整理与回验防错。本技能实现入口为 [SKILL.md](../spec-spec2doc/SKILL.md) 的「生成流程」。

## 1. 定位

把 Markdown 文档（规格 / 技术文档 / 说明文档 / 会议纪要等）导出为 Word / PDF 交付文档。与 doc2spec 互为逆过程，共同构成「文档 ⇄ Markdown」转换闭环——上游内容生产在 Markdown，下游交付在 Word/PDF。

## 2. 设计理念

1. **机械产物不直接交付**：Pandoc 对复杂表格、图片路径、中文字体有局限——AI 转换前排版整理（标题层级/表格规整/图片路径），转换后回验防错，发现问题修正源稿重新转换直到通过
2. **回验重转 ≤3 轮**：3 轮仍不通过如实报告「哪些项无法修复 + 原因」，不交付带错文档
3. **Word 主路径 + PDF 双路径**：Word 是 Pandoc 原生主路径；PDF 走 xelatex（LaTeX + CJK）或 Chrome headless 打印（免 LaTeX、跨系统兜底），引擎可配 PDF_ENGINE
4. **模板探测链**：template.docx → reference.docx → Pandoc 默认样式，逐级探测
5. **跨系统适配**：Pandoc/LaTeX 安装指引、中文字体探测、Chrome 路径探测，macOS/Windows/Linux 全覆盖

## 3. 架构

```
spec-spec2doc/
├── SKILL.md              # 薄入口（含跨系统安装指引）
├── user-config.md        # 用户配置（OUTPUT_DIR/TEMPLATE_DOCX/TOC/PDF_ENGINE，CONFIG_VERSION: 1）
└── resources/
    ├── images-and-template.md  # 模板探测与图片路径规则
    ├── pdf-path.md             # PDF 双路径命令与引擎探测
    ├── checklist.md            # AI 回验清单（反向转换比对/图片核对/中文显示/乱码排查）
    └── usage-guide.md          # 咨询应答原样输出源
```

**产物形态**：源文档同目录（或 OUTPUT_DIR）`<标题>.docx` / `<标题>.pdf`；转换前先 cd 到源 md 目录或 `--resource-path` 声明，图片相对路径以工作目录为基准。

## 4. 工作流

0 读配置 → 1 依赖检测（pandoc + PDF 引擎探测）→ 2 AI 排版整理（标题层级统一/超宽表拆表或改列表/图片引用检查/元信息确定）→ 3 Pandoc 输出（Word 主路径；PDF 双路径）→ 4 AI 回验（反向转换比对内容完整性/图片嵌入/标题层级/中文显示/乱码）→ 5 修正重转（≤3 轮）→ 6 报告（输出路径/回验结论/PDF 引擎与兜底说明）。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/checklist.md` | 回验防错规范真相源 | 随升级更新 |
| `resources/pdf-path.md` | PDF 双路径命令真相源 | 随升级更新 |
| `TEMPLATE_DOCX` 指向的模板 | 用户样式真相源（template.docx/reference.docx） | 永不覆盖 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |

## 6. 升级保护

- **CONFIG_VERSION=1**：发现版本不一致 → 备份 `.bak-时间戳` → 迁移 → 告知
- **文档同步自检纪律**：改任一文件后 grep 全仓核对新旧词零残留
- 无 HTML 产物 → 无回炉机制；源 md 与用户模板永不擅自修改

## 7. 后续路线

- 与 SpecCore spec2doc 命令族衔接（迭代 Spec 目录一键导出交付包）
- 多文档批量导出（目录级 + 统一目录 TOC）
- 更多 reference-doc 预设样式（红头公文/学术论文模板）
