# 提示词预检 · 用户配置

> 升级技能时本文件不会被覆盖，你的修改永久保留。改配置前先看 SKILL.md 的「配置版本机制」。

## CONFIG_VERSION: 5

## 基础配置

```yaml
# 改写完成后的默认行为（可被 /prompt-prep --go / --ask 临时覆盖）
#   ask = 展示改写结果，问「执行 / 只复制 / 再调整」
#   go  = 直接按改写结果执行原任务
EXEC_MODE: ask

# 每轮追问上限（1-5，超出先问最关键的）
MAX_QUESTIONS: 3

# 改写后是否存为可复用模板
#   ask  = 轻问一句要不要存（默认）
#   auto = 自动存（抽象占位符后入模板库）
#   off  = 不存
# 临时使用：「/prompt-prep --temp ...」或说「这次先不存」→ 本次改写只本次用、不入库不追问
SAVE_TEMPLATE: ask

# 输出格式默认值（用户未指定时用）
#   auto = 跟随共享画像偏好（无画像则用 markdown）
#   markdown / table / plain / json = 固定某格式
DEFAULT_FORMAT: auto

# 默认改写风格（四档，定义见 resources/prep.md「改写风格」节）
#   minimal  = 轻改只修结构（不扩写不补约束，对照表 ≤3 行）
#   standard = 标准四维补全（默认）
#   thorough = 深度重构+补约束（追加边界/验收标准/示例骨架/风险提示）
#   brief    = 极简（只输出优化后提示词，不带对照表）
# 生效优先级：调用时 --style X > 句里自然语言风格词 > 画像 profile.json 的 prepStyle > 本配置 STYLE
STYLE: standard

# 清晰度门控（v5 配置起）：四维评估后「中间地带」输入的分流档位
#   relaxed  = 少打扰：模糊也按假设放行（补默认并声明），不追问
#   balanced = 均衡（默认）：任一维「缺失」或两维以上「部分缺」才追问
#   strict   = 多确认：一律追问
# 明显清晰/明显模糊走确定性预筛（不依赖本档位），详见 resources/prep.md「评估与分流」节
CLARITY_GATE: balanced
```

## 我的模板目录（my-templates/，升级永不覆盖）

> 自己的模板放同目录 `my-templates/`：**一个模板一个 .md 文件，文件名即模板名**
> （如 `接口文档.md`）。预检每次执行开始时自动并入模板库用户库（templates.user.json，按 name 对账
> 去重、source=user），参与「场景路由」与「模板复用」匹配。写法与示例见 `my-templates/README.md`。

## 共享数据目录

```yaml
# 与提示词教练共用的数据目录（画像 + 模板库）。
#   auto = 自动探测：先找 ~/forge-pages/prompt-coach/data/，找不到则用本技能目录 data/
#   或填绝对路径，如 /Users/you/Documents/prompt-data
SHARED_DATA_DIR: auto
```

- 画像文件 `profile.json`（职业/工作内容/输出格式偏好）与模板库双文件（`templates.preset.json` 预置库 + `templates.user.json` 用户库）的字段契约见 `resources/prep.md` 的「数据契约」节。
- 首次使用时没有画像 → 走完预检后轻问一句「要不要花 1 分钟建个画像（职业/工作内容/输出偏好），以后预检能自动按你的习惯补默认值？」用户同意才建档（3-4 个选项式提问），拒绝则本次跳过、之后不再主动问。

## 配置升级规则

- 新增字段 → 补默认值（按上方 yaml 注释里的默认）

### 版本变更记录

- v4 → v5：新增「清晰度门控」CLARITY_GATE 配置（三档 relaxed/balanced/strict，默认 balanced，评估分流中间地带用）。其余字段不变。
- v3 → v4：移除「我的模板清单」MY_TEMPLATES 配置区——个人模板改为独立 MD 文件存放于技能目录 `my-templates/`（一个模板一个文件、文件名即模板名，升级永不覆盖）；MY_TEMPLATES 非空时升级迁移自动把每条清单拆成 `my-templates/{name}.md`；预检执行改为扫该目录并入模板库。其余字段不变。
- v2 → v3：新增「我的模板清单」MY_TEMPLATES 配置区（个人模板声明式清单，预检执行时自动并入模板库；默认空清单 []）；新增临时使用机制（--temp / 「这次先不存」，跳过存模板询问）。其余字段不变。
- v1 → v2：新增 `STYLE` 字段（默认改写风格，默认值 standard）。升级时补入默认值即可，其余字段不变。
- 改名字段 → 按映射改写，旧值迁移
- 删除字段 → 值保留在 .bak 备份中，对话提示用户
