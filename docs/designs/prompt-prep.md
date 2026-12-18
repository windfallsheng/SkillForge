# prompt-prep（提示词预检）· 设计文档

> 把用户口语化 / 模糊的原始输入优化成结构化高质量提示词（先澄清、再改写、后执行）。实现入口为 [SKILL.md](../prompt-prep/SKILL.md) 的「执行流程」。

## 1. 定位

**仅手动触发**（disable-model-invocation: true）的提示词预检：用户显式输入 `/prompt-prep` 或 `/提示词预检` 时，把本次输入评估 → 追问 → 改写 → 执行（或存为模板）。日常对话绝不主动介入——触发时机收紧是设计红线。

## 2. 设计理念

1. **四阶段流水**：四维评估（目标/上下文/约束/格式，各三档）→ 节制追问 → 三段改写 → 执行/存模板；评估结果决定追问清单，不追问已清楚维度
2. **追问节制**：每轮 ≤MAX_QUESTIONS（默认 3）问、每问 2-3 个候选选项、「你帮我定」→ 默认假设并标注；对话轻量，不被澄清淹没
3. **三段式改写输出**：优化后提示词（可直接复制）+ 改动对照表（补了什么、为什么）+ 待确认假设清单——用户知道改了什么，可复核可纠偏
4. **执行行为可配置**：EXEC_MODE=ask（展示改写后询问，默认）/ go（直接执行）；`--go` / `--ask` 单次临时覆盖；另可 /prompt-prep --tpl 只改写存模板不执行
5. **改写沉淀为模板**：多数预检实现停在呈现改写结果——本技能改写后可一键存为可复用模板（SAVE_TEMPLATE=ask/auto/off），与教练共享模板库，越用越快

## 3. 架构

```
prompt-prep/
├── SKILL.md               # 薄入口（手动触发 + 四阶段流程）
├── user-config.md         # 用户配置（EXEC_MODE/MAX_QUESTIONS/SAVE_TEMPLATE/SHARED_DATA_DIR/DEFAULT_FORMAT，CONFIG_VERSION: 1）
└── resources/
    ├── prep.md            # 评估分流/追问纪律/改写结构/执行与存模板
    ├── domain-questions.md # 8 场景澄清问题库（报告/代码/文案/数据/会议/邮件/翻译/通用）
    └── usage-guide.md     # 咨询应答原样输出源
```

**共享底座**：SHARED_DATA_DIR=auto 先探测 `~/forge-pages/prompt-coach/data/`（教练台数据目录），存在则读写其 profile.json（默认值来源）与 templates.json（存模板/复用计数），不存在则用自身 data/。画像让追问有默认值，模板让改写有参照。

## 4. 工作流

0 读配置（EXEC_MODE/MAX_QUESTIONS/SAVE_TEMPLATE/SHARED_DATA_DIR/DEFAULT_FORMAT）→ 1 评估（四维扫描，读画像补上下文/格式默认）→ 2 追问（按评估缺口选题、选项式、≤MAX_QUESTIONS 轮）→ 3 改写（三段式输出）→ 4 执行（EXEC_MODE + 临时覆盖）或存模板（SAVE_TEMPLATE + 复用计数）→ 5 使用咨询（读 usage-guide.md 原样输出）。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/prep.md` | 流程与纪律真相源 | 随升级更新 |
| `resources/domain-questions.md` | 追问问题库真相源 | 随升级更新 |
| 共享 `data/profile.json` / `templates.json` | 共享数据真相源 | 与教练台同契约，写前重读合并 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |

## 6. 升级保护

- **CONFIG_VERSION=1**：结构变化时按三绝不迁移（绝不静默/绝不丢失/一次说清），旧配置备份 .bak-时间戳
- **与教练数据契约对齐**：profile/templates 两 JSON 的 schema 以 prompt-coach/resources/data-format.md 为准——升级一方必须同步检查另一方读写兼容
