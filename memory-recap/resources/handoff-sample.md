# 样例快照（结构真相源，写快照时照着填）

> 仅示意结构，内容取自一次真实交接（已脱敏）。`recap-version` 迁移与「结构对不对」都以本文件为准。

```markdown
---
recap-version: 2
created: 2026-12-13
updated: 2026-12-13T18:40:00
unread: true
project: SkillForge
workspace: /Users/<name>/SmartDeveloper/DevWorkspace/AI/SkillForge
expires: 2026-12-20
---

# 记忆回顾（2026-12-13 · 配置版本统一）

## 一句话

把全仓配置版本声明统一成可机器读的口径，并修好让合并提示词从未触发的解析 bug；CI 自检已上线，0 错误。

## 现在能否继续

- 能：自检 0 错误、工作区干净，直接接着做

## 继续需要你

- 无（若要发版，需要有效的 npm token）

## 思路转变

- 原：给合并提示词维护一份「用户可改字段白名单」（12 键）
- 转：改为「除 CONFIG_VERSION 外默认保留本地值」——白名单永远追不上 60+ 配置键的增长（原因：漏登记会建议覆盖用户配置）

## 关键事件

### SkillForge（配置与发布）

#### [修复]
- `parseUserConfigYaml` 只认 `---` 包围块 → 改为三档兼容（frontmatter / yaml 围栏 / 裸 KEY 行）
- deck-stage 模板缺版本戳 → 补 `deck-stage@1`

#### [决策] ⚡关键
- 模板按 frontmatter `artifact-template` 声明判定，文件名自由、声明强制 → decision-log: template-contract-by-declaration

#### [坑]
- `git push` 报 `'origin' does not appear to be a git repository`：本仓只有 github / gitee 两个镜像远程，没有 origin

#### [设计]
- memory-recap 拆成 schema / switching / distribution 三册，SKILL.md 445 → 115 行

### SkillForge（CI）

#### [发布]
- 1.3.42 发布：memory-recap 拆分 + CHANGELOG 回填 1.3.32–1.3.40

## 产物指针

- 自检脚本 → `scripts/check-skills.js`
- 工作流 → `.github/workflows/check-skills.yml`
- 合并提示词生成 → `cli.js` 的 `generateMergePrompt()`

## 提示词提取（已归并，问用户要不要存锦囊）

- 「仓库一致性检查：改完跑 node scripts/check-skills.js，0 错误再提交」→ 要存吗？

## 接下来做什么

状态位：`- [ ]` 未做 · `- [-]` 进行中 · `- [x]` 已完成

- [x] 统一配置版本声明
- [x] 回填 CHANGELOG 1.3.32–1.3.40
- [-] 把 memory-recap 从日志改成检查点（本版已做一半）
- [ ] article-to-html 257 行是否继续拆分（暂定保留，平铺结构已在架构文档声明）

## 本次忽略（写入策略可审计）

- 忽略 9 条：低信息量 5 · 重复 3 · 客套 1
  - 低信息量：连续确认「好」「可以」「执行吧」×5
  - 重复：`git push` 两个镜像远程的解释说了两遍 ×3
  - 客套：开场寒暄 ×1
```
