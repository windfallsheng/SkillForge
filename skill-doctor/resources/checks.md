# 扫描与逐项检查（阶段 1-2）

## 扫描

TARGET: auto 时按序探测技能目录（~/.qoder-cn/skills → ~/.claude/skills → ~/.cursor/rules → 当前项目 .agents/skills），汇总发现清单（技能名 / 目录 / 有无 SKILL.md）展示给用户确认范围；指定目录时直接扫描该目录。

## 检查项（CHECKS: full）

### 通用项（每个技能）

1. **frontmatter 完整性**：name 与目录名一致且非占位符；description 非空且含触发词；allowed-tools 存在
2. **resource 引用可达**：SKILL.md 中每个 `读 resources/xxx.md` 的文件真实存在（grep 提取 → ls 核对）
3. **配置标准**：user-config.md 存在且含 `CONFIG_VERSION:` 声明 + 「升级不会被覆盖」说明；SKILL.md 含「配置版本机制」节
4. **机制节齐全**：SKILL.md 含使用咨询接线（读 usage-guide.md）+ 文档同步自检纪律节
5. **旧词零残留**：SKILL.md 与 resources 全文 grep 占位符（skill-name / TODO / REF- 残留）与废弃字段名

### HTML 产出技能专属项（有产物模板的技能）

**模板判定（按声明，不按文件名）**：SKILL.md frontmatter 声明了 `artifact-template:` 的，以声明路径为准；未声明时按约定探测 `resources/reference.html`；声明路径不存在，或两者都缺但技能产出 HTML → 报「缺产物模板」。沿用历史别名（launch.html / cover-template.html / handoff-template.html）本身不算问题，但必须有声明——未声明的别名一律按缺模板处理（否则体检与回炉都会漏检）。

6. **模板可达与双轨接线**：模板文件真实存在（缺失即问题）；SKILL.md 流程节点标注先 Read 该模板（未标注即问题）；并附逐处替换清单（缺清单按警告处理，不算问题）
7. **字体零侵权**：模板文件全文 grep 品牌字体（PingFang/YaHei/苹方/雅黑/apple-system）零出现；无 CDN 外链（@import / https:// 资源引用）
8. **多文件隔离**（页面有 localStorage 记忆时）：grep 所有 localStorage 键——带命名空间拼接（内嵌 ID），固定键零残留；HTML 头部含 `<meta name="{前缀}-id">` 且 content 为合法 UUID v4
9. **产物版本戳**：模板头部含 `<meta name="sf-template" content="{前缀}@N">`（N≥1）；前缀默认等于技能名，历史别名须在 frontmatter 用 `artifact-stamp-prefix:` 显式登记（如 workdock 登记 dock），未登记且前缀≠技能名即报不一致；SKILL.md 含「产物升级（回炉）」节与主动提示语
10. **入场动画兜底**：含滚动入场动画时脚本有 2s 兜底强制全显代码
11. **半定制资产声明**（通用项延伸）：SKILL.md 引导用户直接修改的非 `resources/` 官方文件，已在 `.preserve` 登记且所列文件真实存在；反向也查——`.preserve` 里列了不存在或纯官方的文件即警告（user-config.md 由 CLI 内置保护，无需登记）

### slim（核心项）

只跑通用项 1-3，其余跳过并在报告注明。
