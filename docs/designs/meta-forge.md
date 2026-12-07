# meta-forge（元锻炉）· 设计文档

> 锻造新技能的元技能：从需求出发生成完整技能包，自动植入工坊机制体系。本技能实现入口为 [SKILL.md](../meta-forge/SKILL.md) 的「生成流程」，机制规范真相源为 [resources/forge-rules.md](../meta-forge/resources/forge-rules.md)。

## 1. 定位

把一段重复劳作锻造为标准技能包：薄入口 SKILL.md + 按阶段拆分的 resources/ + 用户配置 user-config.md，植入工坊机制体系后交付——产出可直接安装、可安全升级、可跨宿主迁移的技能。是 SkillForge 工坊的「造 skill 的 skill」，与 skill-doctor 形成「造 + 检」闭环。

## 2. 设计理念

1. **薄入口**：SKILL.md 只留 frontmatter / 生成流程 / 配置节 / 机制节 / 规则速览；重内容按阶段拆 resources/，一文件一职责
2. **机制体系缺一不可**：CONFIG_VERSION 配置版本钥匙 / user-config 配置抽离 / reference 双轨（含 HTML 输出时）/ 多文件隔离（页面有 localStorage 记忆时）/ 零侵权脱敏离线纪律（含 HTML 输出时）/ 产物升级回炉（含 HTML 输出时，工具型产物加全时机版本自检）/ preserve 保护清单（含半定制资产时）/ 文档同步自检纪律
3. **验证环不走过场**：静态门禁 grep 逐项 + 含 HTML 时 Playwright 运行时实测（零 JS 错误 / 键带路径 / 刷新恢复 / 多文件隔离 / 自愈实测），交付报告附验证证据，任一未过修复重跑禁止跳过
4. **三项标配**：新技能必须带 user-config.md（含 CONFIG_VERSION: 1）、resources/usage-guide.md（咨询应答原样输出源）与 skillforge-guide 双版（txt + html）
5. **仓库登记**：技能入 SkillForge 仓库时同步登记 README 分类表、cli.js CATEGORIES 与 package.json files，登记后跑 `skill-forge ls` 与 `npm pack --dry-run` 验证

## 3. 架构

```
meta-forge/
├── SKILL.md              # 薄入口（六步流程 + 机制体系速览）
├── user-config.md        # 用户配置（DIR/REGISTER/CONFIG_VERSION，CONFIG_VERSION: 1）
├── template/             # 技能模板骨架（frontmatter + 生成流程 + 配置版本机制）
└── resources/
    ├── forge-rules.md    # 机制规范真相源（澄清清单/结构规范/机制体系/验证环/仓库登记）
    └── usage-guide.md    # 咨询应答原样输出源
```

**机制植入条件表**：含 HTML 输出 → 加机制三（reference 双轨）、七（零侵权脱敏离线）、八（产物升级回炉）；页面有 localStorage 记忆 → 加机制六（多文件隔离）；含半定制资产 → 加机制五（preserve 保护清单）；工具型产物 → 加机制八「工具型产物版本自检」；其余机制无条件必植。

## 4. 工作流

0 读配置 → 1 需求澄清（技能名/触发场景/产出形态/可配置项/是否含 HTML 输出/是否入仓库）→ 2 结构生成（薄入口 + resources 拆分 + 咨询应答接线）→ 3 机制植入（缺一不可，按条件表勾选）→ 4 验证环（静态门禁 + Playwright 实测 + 交付报告附证据）→ 5 仓库登记（README/cli.js/package.json 三处 + 验证）→ 6 使用咨询。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/forge-rules.md` | 机制规范真相源 | 改机制规范必须同步检查 SKILL.md 与 template/ 三者对齐 |
| `template/` | 技能模板骨架 | 与 forge-rules.md 对齐 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |

## 6. 升级保护

- **CONFIG_VERSION=1**：发现版本不一致 → 备份 `.bak-时间戳` → 迁移 → 告知；无法迁移项三绝不 + AskUserQuestion 三选项
- **文档同步自检纪律**：改 forge-rules.md 的机制规范必须同步检查 SKILL.md 流程节点与 template/ 模板是否对齐，三者以 forge-rules.md 为规范真相源；互相 grep 关键参数确认对齐
- 无 HTML 产物 → 无回炉机制；被锻造技能的保护机制由各自植入

## 7. 后续路线

- 机制体系版本化（机制清单随工坊规范演进，新机制自动进锻造清单）
- 半自动锻造：从现有技能反推模板（拿一个成熟技能当参考锻造同类）
- 锻造报告归档（每次锻造的澄清/结构/验证记录留档）
