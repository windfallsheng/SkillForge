# prompt-coach（提示词教练）· 设计文档

> 把用户自己的真实输入当教材，教用户写好提示词：7 概念学习路径 + 微练习 + 进度断点续学 + 可视化教练台。实现入口为 [SKILL.md](../prompt-coach/SKILL.md) 的「执行流程」，页面样式真相源为 [resources/reference.html](../prompt-coach/resources/reference.html)。

## 1. 定位

辅导用户**学习和编写**高质量提示词：按用户的职业、工作内容与使用习惯做教学适配，用用户自己的真实输入做改写示范、框架讲解与针对性微练习，按学习路径推进并记录进度。与 prompt-prep 的分工：想**学**找教练，只想**用**走预检。

## 2. 设计理念

1. **真实输入做教材**：优先拿用户的原话改写示范（before → after 对照 + 讲原理），用户不愿提供时才用案例库种子——学以致用，不教空泛理论
2. **7 概念固定清单**：说清目标 → 给足上下文 → 补约束边界 → 指定输出格式 → 给示例引导 → 拆复杂任务 → 迭代反馈；诊断水平后从薄弱概念开始，每轮只教一个
3. **教学循环五步**：引入 → 示范 → 框架 → 微练习 → 反馈 + 门控；苏格拉底式回应优先提问引导，不直接灌答案；掌握才进下一个，不赶进度
4. **进度落盘断点续学**：progress.json 记录概念三态（todo/doing/done）+ 练习日志（滚动 20 条）+ 薄弱点清单，下次「继续学」从断点恢复
5. **语义触发 + 负向边界**：双段式 description——正向列出学习意图场景，负向明确排除「只想快速完成任务」「与提示词学习无关的任务」，避免打扰日常工作流

## 3. 架构

```
prompt-coach/
├── SKILL.md              # 薄入口（语义触发 + 7 概念清单 + 教学流程）
├── user-config.md        # 用户配置（PAGE_DIR/DATA_DIR/PORT/画像 fallback，CONFIG_VERSION: 1）
├── resources/
│   ├── teach.md          # 诊断 + 教学循环五步 + 反馈维度 + 苏格拉底式回应
│   ├── frameworks.md     # 7 概念框架库（口诀/结构/示例/常见误区）
│   ├── data-format.md    # 4 个 JSON 数据契约 + 写盘纪律
│   ├── examples.md       # 案例库 8 条种子清单
│   ├── usage-guide.md    # 咨询应答原样输出源 + 部署流程
│   └── reference.html    # 教练台样式真相源（暖棕金主题，四区块）
└── scripts/
    └── serve.py          # 本地服务：静态托管 + PUT data/*.json（写前备份滚动 3 份）
```

**产物契约**：`<PAGE_DIR>/coach.html`（原样复制 reference.html，仅换 coach-id UUID）+ `<PAGE_DIR>/data/` 四件套（profile / progress / templates / examples）；`<meta name="sf-template" content="prompt-coach@1">`。

**共享底座**：PAGE_DIR 默认 `~/forge-pages/prompt-coach/`——prompt-prep 的 SHARED_DATA_DIR=auto 先探测该目录，两个技能共用画像与模板库；教练台是它们的统一管理界面。

## 4. 工作流

0 读配置（PAGE_DIR/DATA_DIR/PORT/画像 fallback）→ 1 诊断（读 profile + progress，定位水平与薄弱点）→ 2 教学循环（每轮一个概念：引入 → 示范 → 框架 → 微练习 → 反馈门控）→ 3 进度落盘（concepts 状态 + practiceLog + weakPoints）→ 4 打开教练台（部署：建目录 → 拷页面 → 生成 4 JSON → 起 serve.py → 按平台打开）→ 5 使用咨询（读 usage-guide.md 原样输出）。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | 教练台样式真相源 | 随升级更新，与 CHANGELOG 对齐 |
| `resources/data-format.md` | 数据契约真相源（4 JSON） | 随升级更新 |
| `resources/teach.md` / `frameworks.md` | 教学法真相源 | 随升级更新 |
| `<PAGE_DIR>/data/*.json` | 用户数据真相源 | 绝不覆盖，写前备份 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |

## 6. 升级保护

- **CONFIG_VERSION=1**：结构变化时按三绝不迁移（绝不静默/绝不丢失/一次说清），旧配置备份 .bak-时间戳
- **产物回炉**：sf-template@1——浅升级（替换 style+脚本）/深升级（reference.html 重建），沿用原页 coach-id；data/ 四件套一概不动
- **写前备份**：serve.py PUT 写回前自动 .bak-时间戳，同文件名滚动留 3 份；AI 直写同样先备份再合并
