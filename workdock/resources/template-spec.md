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

> 预装清单里的 key 须存在于 registry（内置模块 + 可选集成 mentor/pouch）；registry 持续扩展时，模板可随之增删，不必改代码。
