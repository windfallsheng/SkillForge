# mentor（谋定 · 个人投资罗盘）· 设计文档

> 本地单文件投资看板：页面纯 HTML 双击即开，数据四份 JSON 本地读写，「刷新信号」双通道。本技能实现入口为 [SKILL.md](../mentor/SKILL.md) 的「执行流程」，样式真相源为 [resources/reference.html](../mentor/resources/reference.html)。

## 1. 定位

生成并维护本地单文件投资看板页面（mentor.html）：夜空金七套主题 + 换肤坞 + 9 数据区块（含大盘行情：A股/港股/美股指数 + 黄金白银贵金属行情，国际惯例涨绿跌红、仅行情参考不参与网格）+ 三区配置弹框 + 持仓表单 + 方案匣 + 卡片式档位带（数字带 + SVG 价格阶梯图）+ 持仓市值占比堆叠条，响应式适配手机端。计算链：拉数 AkShare/BaoStock/集思录 + 新浪指数源 → 网格/转债/风控引擎计算 → 落 outputs/signals.json，页面刷新即见。

## 2. 设计理念

1. **页面与数据严格分离**：页面永远可从 reference.html 重建，数据四份 JSON（data/config.json + data/holdings.json + data/presets.json + outputs/signals.json）一概不动
2. **双通道计算**：「刷新信号」优先引导页面按钮（POST api/refresh 异步后台跑），助手代跑通道备用（refresh.py 全链：拉数→引擎→落盘，不跳过引擎直写 signals.json）
3. **方案匣只存参数快照**：切换/另存/删除都走 presets.json 契约；引擎永远只读当前生效 config.json；default 兜底方案不可删；内置四套预置方案（default/新手稳健/均衡成长/进取积极）
4. **表单优先**：参数配置、持仓回填在页面里改（PUT 写回白名单落盘、原子写），助手不代劳页面能做的；口述代笔写 JSON 前先备份 .bak-时间戳（滚动只留 3 份）
5. **数据走 HTTP 服务**：file:// 直开 JSON 读取被浏览器拦截（页面有横幅提示），起服务用 serve.py；自动备份双触发（页面 PUT 写回与 refresh 落盘前滚动存 backup/，不暴露 HTTP）

## 3. 架构

```
mentor/
├── SKILL.md              # 薄入口（四大任务 + 刷新/回测双通道）
├── user-config.md        # 用户配置（DIR/PYXIS_HOME/THEME/PORT，CONFIG_VERSION: 1）
├── scripts/
│   ├── serve.py          # 本地 HTTP 服务（PUT 白名单落盘 + api/refresh + api/backtest）
│   └── refresh.py        # 计算链（拉数 → 网格/转债/风控引擎 → signals.json）
└── resources/
    ├── reference.html    # 样式真相源（七主题 + 9 区块 + 响应式）
    ├── data-contract.md  # 四份 JSON 数据契约（默认值与字段边界）
    ├── refresh-guide.md  # 刷新信号失败处理表
    └── usage-guide.md    # 咨询应答原样输出源
```

**产物契约**：`<DIR>/mentor.html`（reference.html 复制 + 注入 mentor-id UUID v4 查重 + `<meta name="sf-template" content="mentor@19">`）+ data/ 三份 JSON + outputs/ 信号结果；换肤记忆按 mentor-id 命名空间隔离。

## 4. 工作流

第 0 步读配置 → 版本自检（静默前置，全时机：读 mentor.html 与 reference.html 两行 meta 比对，按场景分级提示）→ 任务①初始化（目录确认 → 复制页面 + 建三份数据 JSON → 起服务打开）→ 任务②维护（表单优先 / 方案匣 / 备份恢复 / 口述代笔 / 字段答疑）→ 任务③取用（读 signals.json 汇报操作清单/风控状态/组合概览/数据健康）→ 任务④打开 → 刷新信号 / 回测（页面按钮异步 + 助手代跑双通道）。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | 样式真相源（七主题 + 9 区块） | 随升级更新，与 CHANGELOG 对齐 |
| `resources/data-contract.md` | 数据契约真相源（四份 JSON 字段） | 随升级更新 |
| `<DIR>/data/*.json` | 用户数据（配置/持仓/方案匣） | 绝不覆盖，写回前备份 |
| `<DIR>/outputs/signals.json` | 信号结果 | 只经 refresh.py 落盘，不手写 |

## 6. 升级保护

- **CONFIG_VERSION=1**：初始版本无迁移；user-config.md 的「📝 自定义说明」节是升级保护区
- **产物回炉**：sf-template@19，浅升级（替换 style+脚本）/深升级（reference.html 重建），**重建沿用原页 mentor-id**（换 ID = 换肤记忆失联）；data/、outputs/ 数据一概不动；升级时在 CHANGELOG.md 记一条
- **写回前备份**：`.bak-时间戳` 滚动只留最近 3 份；自动备份双触发（页面 PUT + refresh 落盘）
- **文档同步自检纪律**：目录名/JSON 字段名/参数名改名新旧词全仓核对
- **脱敏纪律**：示例数据与文档零真实身份（示例持仓用占位标的）；历史回测 ≠ 未来收益，报告仅用于压力测试与风控认知

## 7. 后续路线

- 更多指数源接入（恒生/日经等境外指数）
- 回测报告增强（多策略对比、参数敏感性分析）
- 信号历史留档与复盘（当前 signals.json 只保留最新一轮）
