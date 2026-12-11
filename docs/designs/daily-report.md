# daily-report（日报生成器）· 设计文档

> 多源数据 → 三段式工作日报，对话输出 + 四件套落盘。本技能实现入口为 [SKILL.md](../daily-report/SKILL.md) 的「生成流程」，样式真相源为 [resources/reference.html](../daily-report/resources/reference.html)。

## 1. 定位

把一天的工作变成一份结构恒定、口径专业的三段式日报：**今日任务进度 / 明日计划 / 风险阻塞点**。数据来源灵活——口述、一段文字、文件（Word/PDF/Excel/PPT）或图片皆可成稿；对话输出 md 正文，同时落盘 md/txt/html/content-png 并自动打开 html。

## 2. 设计理念

1. **多源合一**：git 采集器数据 + 会话口述 + 文件/图片，合并去重后再归类——用户怎么说都行，成稿一条不漏
2. **骨架恒定、话术行业相关**：三段式结构行业无关（写什么都一样的三段），但术语/指标/风险话术按画像词典六表叠加取词（未提职业按 user-config 六维画像）
3. **双模板目录**（v5）：报告结构由模板文件决定——内置模板在 `templates/`（随升级更新，勿改），用户模板在 `user-templates/`（升级永不覆盖）
4. **歧义先问**：用户说「写总结/汇报」等未言明周期的词，先 AskUserQuestion 五选一（日/周/月/季/年）分流，不擅自默认
5. **交付前自检硬门禁**：HTML 落盘后 Playwright headless 零报错 + 截全页 PNG 自查三张分节卡齐全，全绿才交付

## 3. 架构

```
daily-report/
├── SKILL.md              # 薄入口：流程 + 配置节 + 机制节 + 规则速览
├── user-config.md        # 用户配置（CONFIG_VERSION: 5）
├── resources/            # 按阶段拆分，一文件一职责
│   ├── date-parsing.md       # 自然语言 → YYYY-MM-DD
│   ├── data-collection.md    # 采集器取数 + 降级路径
│   ├── content-rules.md      # 归类润色 / 写作风格 / 纯文字模式
│   ├── industry-dictionary.md# 六维画像词典（12 岗位×10 行业×6 职位×5 企业性质×3 公司规模×3 团队规模）
│   ├── disk-and-html.md      # 落盘与截图规格
│   └── reference.html        # 样式真相源（五主题 + 换肤坞）
├── templates/            # 内置模板（随升级更新）
└── user-templates/       # 用户模板（升级永不覆盖，.preserve 保护）
```

**数据通道**：优先跑 report-collector 采集器统一取数（未安装则按 data-collection.md 手工降级）。数据源唯一真相源在 report-collector 的 `DATA_SOURCES`；本技能 `DATA_SOURCES` 仅为单技能补充源。

**产物契约**：html 头部带 `<meta name="daily-id">`（UUID v4，落盘前顺扫查重）+ `<meta name="sf-template" content="daily-report@4">` 版本戳；五主题（tech/biz/mono/light/warm）换肤坞按 `daily-id` 命名空间隔离 localStorage。

## 4. 工作流

0.5 周期歧义分流（五选一）→ 0 读用户配置与模板文件 → 1 解析日期 → 2 收集数据（采集器 + 口述合并，回采集摘要反馈）→ 3 内容归类与润色（按 TEMPLATE 指向模板输出）→ 4 画像词条取词 → 5 落盘与截图 → 5.5 交付前自检（硬门禁）→ 6 使用咨询。

写作口径：任务进度 3-6 点每点 20-40 字；中文顿号序号；段内无内容写「暂无」；计划点带进度百分比 + 预估用时 + 完成标准；风险点四环（问题+影响+建议+责任与时间）；数字凡有对比基准必带。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | 样式真相源（布局/配色/交互） | 随升级更新，与 disk-and-html.md 三者对齐 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖，升级只迁移 yaml 块 |
| `user-templates/*.md` | 用户模板（文件名即模板名） | .preserve 保护，永不覆盖 |
| `templates/default.md` | 内置兜底模板 | 随升级更新 |
| `resources/usage-guide.md` | 咨询应答原样输出源 | 随升级更新 |

## 6. 升级保护

- **CONFIG_VERSION=5**：执行时发现版本不一致 → 备份 `.bak-时间戳` → 按变更记录迁移 → 告知用户。变更史：v2 加 THEME → v3 加 DATA_SOURCES → v4 数据源配置归位（唯一落点 user-config.md）→ v5 模板文件化（TEMPLATE 从二选一升级为模板名）
- **模板保全硬规则**：迁移只动 yaml 块字段，「📝 用户模板」节与 user-templates/ 原样保留一字不碰
- **无法迁移项三绝不**：绝不静默 / 绝不丢失 / 一次说清，AskUserQuestion 三选项收尾
- **产物回炉**：版本戳 +1 分级（业务/数据格式/页面改动任一即 bump），浅升级替换 style+脚本、深升级从 md 底稿重建；顺扫旧版主动提示一键升级
- **报修流程**：立标准（reference.html）→ 找问题 → 修复 → 自证 → 汇报

## 7. 后续路线

- 与周报/月报/季报/年报深化汇报链联动（日报数据直接上卷为周报输入）
- 模板市场：内置模板扩充（如研发专项/销售专项模板）
- 采集器数据与口述数据的自动冲突提示（同一条目来源不一致时标注）
