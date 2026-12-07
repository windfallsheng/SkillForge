# release-notes（发版说明生成器）· 设计文档

> git 两个版本标签之间的提交 → 中英双语发版说明 + CHANGELOG 条目 + 发布自检清单。本技能实现入口为 [SKILL.md](../release-notes/SKILL.md) 的「生成流程」。

## 1. 定位

把 git 提交流变成人能读的发版说明：收集提交 → 分类归纳 → 用户视角改写 → 中英双语落盘 → 发布自检清单。面向 npm 包 / 开源项目维护者的发版收尾环节——版本发布前最后一道「说人话」工序。

## 2. 设计理念

1. **用户视角改写**：每条「做了什么 + 带来什么价值」，禁止照抄 commit message 流水账；同类合并、无价值提交（chore 琐碎项）一句话带过或忽略
2. **区间口径可辨**：优先两个 tag 之间（git log vA..vB）；只有一个 tag 取该 tag 到 HEAD；没有 tag 按提交日期区间或最近 N 次——先与用户确认口径，不猜
3. **中英对照**：术语一致性（同一概念同一译法），命令/路径/文件名/版本号不翻译；两份内容语义对齐、排版结构一致
4. **发布自检硬门禁**：版本号三处一致（package.json / README / 源码内嵌）未过不动发布
5. **纯文档技能**：无 HTML 产物，轻量但保留 CONFIG_VERSION 与自检纪律

## 3. 架构

```
release-notes/
├── SKILL.md                  # 薄入口
├── user-config.md            # 用户配置（REPO/LANG/CHANGELOG_FILE/REL_DIR/STATS/SCOPE_HINT，CONFIG_VERSION: 1）
└── resources/
    ├── collect.md            # git log 区间聚合 + 口述补充合并
    ├── write.md              # 分类归纳（feat/fix/docs）+ 用户视角改写 + 双语产出
    ├── publish-checklist.md  # 发布自检清单（版本号一致性/npm pack/tag 推送）
    └── usage-guide.md        # 咨询应答原样输出源
```

**产物形态**：`RELEASE-{tag}.md`（中英双语）+ CHANGELOG 条目插入（CHANGELOG_FILE 位置可配）；无版本戳（非 HTML 产物）。

## 4. 工作流

0 读配置 → 1 收集提交（git log 区间 + 口述合并去重）→ 2 分类与改写（feat/fix/docs 归类 + 用户视角重写）→ 3 双语产出与落盘（RELEASE-{tag}.md + CHANGELOG 插入）→ 4 发布自检清单 → 5 使用咨询。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/write.md` | 分类与改写规范真相源 | 随升级更新 |
| `resources/publish-checklist.md` | 发布自检清单真相源 | 随升级更新 |
| `CHANGELOG_FILE` 指向的文件 | 用户变更历史 | 仅按规则插入条目，不重写 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |

## 6. 升级保护

- **CONFIG_VERSION=1**：发现版本不一致 → 备份 `.bak-时间戳` → 迁移 → 告知
- **文档同步自检纪律**：改任一文件后 grep 全仓核对新旧词零残留
- 无 HTML 产物 → 无回炉机制；git 仓库只读（git log 不写）

## 7. 后续路线

- 多仓聚合：monorepo 多包各自发版说明 + 总览汇总
- 与 GitHub Release / npm 发布流程联动（自动填 release body）
- 分类维度扩展（breaking/perf/refactor 细分类）
