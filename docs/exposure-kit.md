# SkillForge 曝光工具包（Exposure Kit）

> 收录提交文案与操作指南，供向各技能目录/搜索引擎提交时直接摘用。2026-12-24 验证。

## 1. skills.sh（Vercel 官方技能目录）

**状态**：已验证可安装（`npx skills add windfallsheng/SkillForge --list` 成功列出全部 28 个 skill）；目录搜索索引收录需等待爬取或由安装触发。

**触发索引的操作**（任选其一）：
- 任意机器执行安装：`npx skills add windfallsheng/SkillForge --skill mentor -g -y`（安装即计入安装量统计）
- 耐心等待 skills.sh 爬虫定期索引公开仓库（无需人工提交表单）

**提交文案（英文，供目录编辑/PR 使用）**：

> **SkillForge — 28 reusable agent skills in one repo** (`windfallsheng/SkillForge`)
> A curated collection of Chinese-first agent skills with thin SKILL.md entry points: daily/weekly/monthly/quarterly/annual reports, meeting minutes, article-to-HTML beautifier with per-chapter Retina screenshots, one-pager posters (32 layouts × 25 themes), magic-deck slides (61 layouts × 17 themes), deck-stage PPTX with speaker notes, prompt-pouch prompt manager (local HTML console), mentor personal investment dashboard (grid-trading signals, factor scoring, risk center, AI chat with SSE), launchpad local services launcher, workdock personal AI workbench, doc2md/md2doc Pandoc converters, twin-docs bilingual sync, commit-heatmap, report-collector data pipeline, and more. Fully offline, zero external dependencies, config isolated from upgrades. Install: `npm i -g skill-forge-hub` or `npx skills add windfallsheng/SkillForge`.

## 2. awesome-claude-skills / awesome 列表（PR 条目）

**仓库**：`ComposioHQ/awesome-claude-skills`、`sickn33/agentic-awesome-skills`、`heilcheng/awesome-agent-skills` 等

**操作**：Fork → 在对应分类下添加条目 → 提 PR（需要 GitHub 账号登录，AI 无法代操作）

**条目文案（可直接粘贴）**：

```markdown
- [SkillForge / 技能锻造坊](https://github.com/windfallsheng/SkillForge) — 28 个可复用 Agent Skills 一次装齐（npm 包 `skill-forge-hub`）：日报/周报/月报/季报/年报、会议纪要、文章转 HTML（逐章 Retina 截图）、一页纸海报（32 布局 × 25 配色）、魔法幻灯片（61 版式）、PPTX 登台文稿、锦囊提示词管理台、谋定个人投资看板（网格信号 + 因子打分 + 风控中心 + AI 会话）、星港发射台、船坞工作台、文档互转、数据采集器。全部离线零依赖，SKILL.md 薄入口跨宿主迁移（Claude Code / Cursor / Qoder / Codex）。
```

## 3. 搜索引擎收录（Google / Bing）

**现状**：GitHub 公开仓库 + GitHub Pages 文档站（`windfallsheng.github.io/SkillForge`）会被自动爬取，周期数天至数周。

**加速操作（需账号，AI 无法代操作）**：
1. [Google Search Console](https://search.google.com/search-console) 添加资源 `windfallsheng.github.io/SkillForge/` → 提交 sitemap
2. [Bing Webmaster Tools](https://www.bing.com/webmasters) 同理
3. Gitee 镜像仓库（`gitee.com/windfullsheng/skill-forge`）对国内搜索引擎（百度）曝光

## 4. 中文社区引流（可选）

- 掘金 / 知乎 / 公众号发布介绍文章（可让 AI 生成初稿，主题：Agent Skills 入门 + 谋定/锦囊等实战技能展示）
- 关键词建议：Agent Skills、SKILL.md、Claude Code 技能、AI 投资看板、AI 周报自动化

## 5. 已具备的 SEO 资产（免操作）

| 资产 | 作用 |
|:---|:---|
| `llms.txt`（仓库根，78 行双语） | AI 爬虫标准入口，28 技能全列 |
| GitHub Pages 交互式文档站 | 搜索引擎可收录的网页入口 |
| 双语 README + `SKILLS_CATALOG.md` | 供目录收录的整段摘录 |
| 每个 skill 的 YAML frontmatter（name/description） | AI 检索友好 |
| npm 包 `skill-forge-hub` | npmjs.com 包页曝光 |
| GitHub + Gitee 双仓 | 国内外双渠道 |
