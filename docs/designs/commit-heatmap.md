# commit-heatmap（提交热力图）· 设计文档

> git 仓库近一年提交 → GitHub 风格提交热力图 HTML（53 周×7 天格子 + 统计卡），离线零依赖、主题可切换。本技能实现入口为 [SKILL.md](../commit-heatmap/SKILL.md) 的「生成流程」，样式真相源为 [resources/reference.html](../commit-heatmap/resources/reference.html)。

## 1. 定位

把冷冰冰的 git log 变成一张可视的代码活跃度图：聚合近一年提交 → 按日计数 → 热力图 HTML（GitHub 风格格子 + 统计卡）落盘。年度代码贡献图、代码活跃度展示、个人 git 成就回顾的轻量可视化工具。

## 2. 设计理念

1. **数据零编造**：热力图格子只画 git 统计出的真实数字；EXCLUDE 名单（邮箱/路径）过滤的提交如实排除并备注
2. **离线零依赖**：页面禁止 CDN/@import/外链资源，纯 HTML/CSS/JS 渲染格子，双击可开
3. **三主题随点随切**：github 经典绿 / dark 深夜绿 / amber 琥珀金，换肤坞 localStorage 记忆（键按 heat-id 命名空间隔离）
4. **计数口径透明**：单仓库按提交者邮箱（默认）或姓名聚合；合并提交按 --no-merges 排除（需含时用户说明）；时区按仓库本地 git 配置
5. **交付前自检硬门禁**：Chrome headless 零报错 + 全页截图自查（标题卡/统计卡/热力图格子全渲染）

## 3. 架构

```
commit-heatmap/
├── SKILL.md              # 薄入口
├── user-config.md        # 用户配置（REPO/DAYS/DIR/OPEN_HTML/THEME/EXCLUDE，CONFIG_VERSION: 1）
└── resources/
    ├── collect.md        # git log 聚合按日计数
    ├── generate.md       # reference.html 骨架替换数据
    ├── html-rules.md     # 渲染规则（53 周×7 天格子/色阶分档/悬停统计）
    ├── reference.html    # 样式真相源
    └── usage-guide.md    # 咨询应答原样输出源
```

**产物契约**：html 头部 `<meta name="heat-id">`（UUID v4 查重）+ `<meta name="sf-template" content="commit-heatmap@3">`；统计卡（总提交数/最长连续提交天数）+ 格子悬停显示日期与次数。

## 4. 工作流

0 读配置 → 1 收集数据（git log 聚合按日计数）→ 2 生成 HTML（先 Read reference.html 骨架替换数据）→ 2.5 自检（pageerror 零容忍 + 全页截图自查）→ 3 使用咨询。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | 样式真相源 | 随升级更新，与 html-rules.md 对齐 |
| `resources/collect.md` | 计数口径真相源 | 随升级更新 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |

## 6. 升级保护

- **CONFIG_VERSION=1**：发现版本不一致 → 备份 `.bak-时间戳` → 迁移 → 告知
- **产物回炉**：sf-template@3，浅升级（替换 style+脚本）/深升级（重新跑 git 收集按当前 reference.html 重建），重建沿用原页 heat-id（换 ID = 主题记忆失联）；顺扫旧版主动提示一键升级
- **报修流程**：reference.html 立标准 → 比对定位 → 修复 → 自证 → 汇报
- **文档同步自检纪律**：grep 全仓新旧词零残留

## 7. 后续路线

- 多仓库对比视图（同一页面多格子图并列）
- 团队热力图（按成员聚合各自热力格）
- 色阶自定义（分档数与颜色用户可调）
