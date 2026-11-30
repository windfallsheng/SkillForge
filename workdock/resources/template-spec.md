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

内置桨叶（builtin）：`todo` 待办 / `notes` 便签 / `daily` 日报 / `collector` 采集 / `links` 书签 / `habits` 习惯 / `invest` 持仓 / `budget` 记账 / `crm` 客户 / `design` 交付；可选集成（skillforge）：`mentor` 谋定 / `pouch` 锦囊。

| 模板 | category | 默认主题 | 预装桨叶 |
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

> 预装清单里的 key 须存在于 registry（内置桨叶 + 可选集成 mentor/pouch）；registry 持续扩展时，模板可随之增删，不必改代码。
