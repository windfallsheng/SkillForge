# 模板规格：职业模板 + 多工作台

## 定位

「适配不同职业」不靠预测，靠模板 + 装卸。模板 = 一组预置的 installed 清单 + 主题 + 布局，一键冷启动一个工作台。

## 模板契约

每份模板一个 JSON，结构同 workbenches 实例：

```json
{ "name": "研发工作台", "category": "dev", "theme": "tech", "layout": "top",
  "installed": ["todo", "daily", "collector", "links", "habits"] }
```

## 目录

- `templates/`：内置职业模板，随技能升级更新（升级不覆盖用户已建的工作台实例）；
- `user-templates/`：用户自定义模板，**升级永不覆盖**（.preserve 保护）；
- `workbenches/`：用户实际创建的工作台实例，各归各，互不影响。

## 内置模板（分类标签 → 预装清单）

内置模块（builtin）：`todo` 待办 / `notes` 便签 / `daily` 日报 / `collector` 采集 / `links` 书签 / `habits` 习惯 / `invest` 持仓 / `budget` 记账 / `crm` 客户 / `design` 交付；可选集成（skillforge）：`mentor` 谋定 / `pouch` 锦囊。

| 模板 | category | 默认主题 | 预装模块 |
|:---|:---|:---|:---|
| default.json | 默认 | light 浅色护眼 | todo + notes + daily |
| dev.json | 研发 | tech 深蓝科技 | todo + daily + collector + links + habits |
| product.json | 产品 | biz 浅色商务 | todo + notes + daily + links + pouch |
| writing.json | 写作 | paper 暖纸阅读 | todo + notes + habits + pouch |
| invest.json | 投资 | warm 暖橙夜读 | todo + daily + collector + mentor + invest |
| ops.json | 运营 | ocean 海蓝清亮 | todo + daily + collector + links |
| marketing.json | 市场 | violet 霓虹紫 | todo + notes + links + pouch |
| sales.json | 销售 | coral 珊瑚橙 | todo + daily + habits + links + crm |
| hr.json | 人事 | nordic 北欧原木 | todo + notes + daily + habits |
| finance.json | 财务 | classicblue 经典蓝 | todo + daily + collector + notes + budget |
| design.json | 设计 | rose 玫瑰金 | todo + notes + links + habits + design |

## 场景推荐矩阵（AI 引导搭建时用）

AI 引导新建工作台时，不只套模板默认值，按「场景情绪」给 2-3 套推荐让用户选：

### 布局（layout）推荐

| 场景 | 推荐 | 理由 |
|:---|:---|:---|
| 模块 ≤4 个、快速切换 | `top` 顶栏 | 信息密度低，横向切换顺手 |
| 模块 ≥5 个、长时间停留 | `side` 侧栏 | 分类导航清晰，不挡主区 |
| 研发/投资（多模块） | `side` | 5+ 模块竖向导航 |
| 写作/运营（少模块） | `top` | 3-4 个模块横向快切 |

### 主题（theme）按场景情绪分组

| 场景情绪 | 推荐主题 | 适用 |
|:---|:---|:---|
| **专注编码**（低饱和、高对比、减少干扰） | tech 深蓝科技 / ink 墨黑 / midnight 午夜 | 研发台、长时间编码 |
| **创意写作**（柔和、有情绪、不刺眼） | paper 暖纸 / rose 玫瑰金 / violet 霓虹紫 | 写作台、内容创作 |
| **数据报表**（冷静、专业、长时间看不累） | classicblue 经典蓝 / ocean 海蓝 / biz 商务 | 财务台、投资台、运营台 |
| **轻松日常**（明亮、温暖、低压力） | mint 薄荷 / nordic 北欧原木 / coral 珊瑚橙 | 人事台、销售台、日常办公 |

### 交互风格推荐

| 场景 | 推荐交互 | 理由 |
|:---|:---|:---|
| 研发/产品（键盘手） | 快捷键优先（Ctrl+1/2/3 切模块、Ctrl+K 命令面板） | 效率最高 |
| 设计/运营（视觉手） | 拖拽优先（模块卡片拖拽排序） | 直观 |
| 销售/人事（点击手） | 点击优先（大按钮、少快捷键） | 低学习成本 |

### 推荐输出格式

```
📋 工作台方案推荐（3 套）：

方案 A（推荐）：研发工作台 · side 侧栏 · tech 深蓝科技
  模块：todo + daily + collector + links + habits
  布局理由：5 个模块，侧栏导航清晰
  交互：快捷键优先（Ctrl+1 切待办，Ctrl+2 切日报）

方案 B：写作工作台 · top 顶栏 · paper 暖纸阅读
  模块：todo + notes + habits + pouch
  布局理由：4 个模块，顶栏快切
  交互：点击优先

方案 C：自由组合 · side 侧栏 · mint 薄荷
  模块：todo + daily + notes + collector
  布局理由：4 个模块但想侧栏
  交互：拖拽优先
```

## 个人兴趣场景推荐（生活台/混合台）

除了职业模板，用户可能要开「生活台」（健身/阅读/旅行等）。AI 引导时按业内习惯推荐模块组合：

### 健身运动台

| 模块 | 用途 | 布局 | 主题 | 交互 |
|:---|:---|:---|:---|:---|
| habits | 训练打卡（每日记录） | top 顶栏（3-4 模块） | coral 珊瑚橙（活力） | 点击优先（运动场景键盘手冷） |
| todo | 课程安排（健身房/在家） | | | |
| notes | 饮食记录（吃了什么） | | | |
| collector | 灵感动作（收藏训练视频） | | | |

### 阅读学习台

| 模块 | 用途 | 布局 | 主题 | 交互 |
|:---|:---|:---|:---|:---|
| notes | 读书笔记（摘录 + 感想） | top 顶栏 | paper 暖纸（模拟纸质） | 点击优先 |
| links | 藏书清单（想读/在读/已读） | | | |
| habits | 每日阅读（30 分钟打卡） | | | |
| collector | 灵感摘录（金句收藏） | | | |

### 投资理财台

| 模块 | 用途 | 布局 | 主题 | 交互 |
|:---|:---|:---|:---|:---|
| invest | 持仓管理（股票/基金） | side 侧栏（5+ 模块） | classicblue 经典蓝（冷静） | 快捷键优先 |
| budget | 记账（收支记录） | | | |
| daily | 每日复盘（涨跌/操作） | | | |
| collector | 财经资讯（新闻/研报） | | | |

### 旅行记录台

| 模块 | 用途 | 布局 | 主题 | 交互 |
|:---|:---|:---|:---|:---|
| collector | 行程素材（照片/攻略） | top 顶栏 | mint 薄荷（清新） | 滑动优先（手机端多） |
| notes | 旅行攻略（目的地/预算） | | | |
| todo | 签证/预订（机票/酒店） | | | |
| links | 目的地收藏（想去的地方） | | | |

### 美食烹饪台

| 模块 | 用途 | 布局 | 主题 | 交互 |
|:---|:---|:---|:---|:---|
| notes | 菜谱收藏（想学/做过） | top 顶栏 | rose 玫瑰金（温暖） | 点击优先 |
| collector | 餐厅灵感（想试的店） | | | |
| todo | 食材采购（买菜清单） | | | |
| habits | 每周下厨（打卡） | | | |

### 混合台（工作 + 生活）

| 模块 | 用途 | 布局 | 主题 | 交互 |
|:---|:---|:---|:---|:---|
| todo | 工作待办 + 生活待办 | 混合布局（上 top + 左 side） | nordic 北欧原木（中性） | 快捷键优先 |
| notes | 工作笔记 + 生活笔记 | | | |
| habits | 工作习惯 + 生活习惯 | | | |
| collector | 工作采集 + 生活灵感 | | | |

> 混合布局：上 top 放常用模块（3-4 个快速切），左 side 放分类导航（工作/生活分组），主区放核心模块。适合模块 ≥6 个的复杂场景。

> 预装清单里的 key 须存在于 registry（内置模块 + 可选集成 mentor/pouch）；registry 持续扩展时，模板可随之增删，不必改代码。

## 部署模式（3 种，初始化时问用户）

### 模式 1：聚合模式（推荐个人使用）

```
~/MyWork/workbench/               ← DIR
├── dock.html                     ← 壳（唯一）
├── modules/                       ← 模块（共享）
├── assets/                         ← 主题（共享）
└── data/
    ├── dock.json                  ← 主配置
    ├── registry.json              ← 全局模块目录
    ├── workbenches/
    │   ├── default.json          ← 默认工作台
    │   ├── a1b2c3.json           ← 研发台（壳配置）
    │   ├── a1b2c3/               ← 研发台数据
    │   │   ├── todo.json
    │   │   └── notes.json
    │   ├── d4e5f6.json           ← 健身台（壳配置）
    │   └── d4e5f6/               ← 健身台数据
    │       ├── habits.json
    │       └── todo.json
```

**特点**：壳共享，数据按 UUID 隔离。个人使用最方便，一个端口跑所有工作台。

---

### 模式 2：子目录模式

```
~/MyWork/workbench/               ← DIR（壳共享）
├── dock.html
├── modules/
├── assets/
├── data/
│   ├── dock.json
│   └── registry.json
├── 研发台/                        ← 工作台子目录（数据独立）
│   └── data/
│       └── workbenches/
│           └── default/           ← 壳配置复用
│               ├── todo.json
│               └── notes.json
└── 健身台/                        ← 另一工作台
    └── data/
        └── workbenches/
            └── default/
                ├── habits.json
                └── todo.json
```

**特点**：壳共享，但按目录物理区分。适合「想按目录看，不想混在 data/workbenches/ 里」。

---

### 模式 3：独立目录模式（跨电脑迁移/给不同人用）

```
~/MyWork/workbench/
├── 研发台/                        ← 完全独立目录
│   ├── dock.html
│   ├── modules/
│   ├── assets/
│   └── data/
│       ├── dock.json
│       ├── registry.json
│       └── workbenches/
│           └── default/
│               ├── todo.json
│               └── notes.json
└── 健身台/                        ← 完全独立目录
    ├── dock.html
    ├── modules/
    ├── assets/
    └── data/
        ├── dock.json
        ├── registry.json
        └── workbenches/
            └── default/
                ├── habits.json
                └── todo.json
```

**特点**：每个工作台完全独立（壳+数据全独立），可以单独打包迁移到其他电脑。适合「给不同人用」或「跨电脑同步」。

---

### 推荐选择

| 场景 | 推荐模式 |
|:---|:---|
| 个人使用（1-3 个工作台） | 聚合模式 |
| 想按目录物理区分 | 子目录模式 |
| 跨电脑迁移 / 给不同人用 | 独立目录模式 |
