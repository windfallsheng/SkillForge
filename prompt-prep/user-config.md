# 提示词预检 · 用户配置

> 升级技能时本文件不会被覆盖，你的修改永久保留。改配置前先看 SKILL.md 的「配置版本机制」。

CONFIG_VERSION: 7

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

# 清晰度门控（模糊中间地带的放行倾向，分层门控规则见 resources/prep.md「评估与分流」节）
#   relaxed  = 少打扰：宁可放行模糊提示也少问（按假设补全并声明）
#   balanced = 均衡（默认）：明显模糊才追问，中间地带按既有规则分流
#   strict   = 多确认：宁可多问一句也不让 AI 跑偏（中间地带也追问）
# 注意：明显清晰/明显模糊两端由确定性预筛直接处理，不依赖本档位
CLARITY_GATE: balanced

# 预检历史保存（每次预检后把原始输入 + 改写结果存入「预检历史管理台」）
#   on  = 保存（默认）：改写交付后静默保存，收尾一句话告知；首次保存自动生成产物页面
#   off = 不保存：纯对话预检，不生成产物（最轻量形态）
# 临时覆盖：说「这次不存 / --no-history」跳过本次保存；off 时说「这次存一下 / --history」仅本次保存
# 保存后产物位置见下方「产物目录」节，历史数据为 <产物目录>/data/prep-history.json（全量留存不滚动）
SAVE_HISTORY: on
```

## 产物目录（预检历史管理台，懒初始化）

```yaml
# 「预检历史管理台」产物落盘目录（prompt-prep.html + data/）。
#   auto = 自动：首次保存历史时在 ~/forge-pages/ 下创建 prompt-prep/ 子目录（已存在则直接用）
#   或填绝对路径，如 /Users/you/Documents/prompt-prep
# 懒初始化纪律：SAVE_HISTORY: off 且从未保存过历史 → 不生成任何产物与数据，保持最轻量
PRODUCT_DIR: auto
```

## 我的模板目录（my-templates/，升级永不覆盖）

> 自己的模板放同目录 `my-templates/`：**一个模板一个 .md 文件，文件名即模板名**
> （如 `接口文档.md`）。预检每次执行开始时自动并入模板库（templates.json，按 name 对账
> 去重、source=user），参与「场景路由」与「模板复用」匹配。写法与示例见 `my-templates/README.md`。

## 共享数据目录

```yaml
# 与提示词教练共用的数据目录（画像 + 模板库）。
#   auto = 固定解析 ~/forge-pages/prompt-coach/data/（与教练台默认部署目录一致；不存在则创建，不装教练台也写这里）
#   或填绝对路径，如 /Users/you/Documents/prompt-data（同样不存在则创建）
# v7 前无教练台时数据落在技能目录 data/：首次执行自动一次性迁移到共享目录（同名不覆盖、旧文件留档不删除）
SHARED_DATA_DIR: auto
```

- 画像文件 `profile.json`（职业/工作内容/输出格式偏好）与模板库 `templates.json` 的字段契约见 `resources/prep.md` 的「数据契约」节。
- 首次使用时没有画像 → 走完预检后轻问一句「要不要花 1 分钟建个画像（职业/工作内容/输出偏好），以后预检能自动按你的习惯补默认值？」用户同意才建档（3-4 个选项式提问），拒绝则本次跳过、之后不再主动问。

## 配置升级规则

- 新增字段 → 补默认值（按上方 yaml 注释里的默认）

### 版本变更记录

- v6 → v7：SHARED_DATA_DIR 解析规则变更——auto 固定解析 `~/forge-pages/prompt-coach/data/`（不存在则创建，不再降级技能目录）；v7 前技能目录 data/ 的旧数据（模板库/画像）首次执行一次性迁移（同名不覆盖、旧文件留档）；画像落点定死（prep 自建 profile.json 只写自己字段，教练台字段不建不改）。无新增/删除配置字段。
- v5 → v6：新增 `SAVE_HISTORY` 字段（预检历史保存开关，默认 on 保存）+「产物目录」`PRODUCT_DIR` 配置区（预检历史管理台落盘目录，默认 auto 探测 ~/forge-pages/prompt-prep/）。历史数据全量留存于产物目录 data/prep-history.json；产物懒初始化（从未保存历史则不生成）。其余字段不变。
- v4 → v5：新增 `CLARITY_GATE` 字段（清晰度门控三档：relaxed 少打扰 / balanced 均衡默认 / strict 多确认）。其余字段不变。
- v3 → v4：移除「我的模板清单」MY_TEMPLATES 配置区——个人模板改为独立 MD 文件存放于技能目录 `my-templates/`（一个模板一个文件、文件名即模板名，升级永不覆盖）；MY_TEMPLATES 非空时升级迁移自动把每条清单拆成 `my-templates/{name}.md`；预检执行改为扫该目录并入模板库。其余字段不变。
- v2 → v3：新增「我的模板清单」MY_TEMPLATES 配置区（个人模板声明式清单，预检执行时自动并入模板库；默认空清单 []）；新增临时使用机制（--temp / 「这次先不存」，跳过存模板询问）。其余字段不变。
- v1 → v2：新增 `STYLE` 字段（默认改写风格，默认值 standard）。升级时补入默认值即可，其余字段不变。
- 改名字段 → 按映射改写，旧值迁移
- 删除字段 → 值保留在 .bak 备份中，对话提示用户
