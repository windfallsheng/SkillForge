# 谋定数据契约（data-contract）

六份 JSON 的字段级契约。页面表单 PUT 写回 data/ 下五份（config/holdings/presets/watchlist/risk-presets）；outputs/signals.json 由 refresh.py 落盘、页面只读（仅「导入备份」经白名单 PUT 恢复）；outputs/history/ 由 serve.py 刷新成功后自动留档、页面只读。所有 JSON 均为 UTF-8、2 空格缩进。

## 4.1 data/config.json —— 参数配置（页面表单 ↔ 计算参数）

与部署版 config.yaml 同构（无注释版），refresh.py 直接喂引擎。**初始化默认值**（本表同时是表单初始值）：

```json
{
  "capital": 50000,
  "grid": {
    "grid_step": 0.025, "base_ratio": 0.4, "levels": 5, "level_amount": 4000,
    "max_position_ratio": 0.2, "stop_loss_ratio": 0.1, "floor_buffer": 0.1, "lookback_days": 120,
    "targets": [
      {"symbol": "510888", "name": "示例ETF", "type": "etf"},
      {"symbol": "600000", "name": "示例银行", "type": "stock", "level_amount": 3000}
    ]
  },
  "risk": {"reserve_liquidity": 0.12, "max_total_position": 0.88, "single_side_down_days": 3},
  "convertible_bond": {
    "max_holdings": 7, "per_amount": 3500, "max_position_ratio": 0.15,
    "double_low_top": 7, "buy_price_max": 124.0, "buy_premium_max": 20.0,
    "sell_price_gt": 130.0, "sell_premium_gt": 30.0,
    "sell_double_low_pct": 0.2, "combo_stop_loss": 0.08
  }
}
```

字段语义（页面表单帮助文案同源）：

| 字段 | 含义 | 取值边界 |
|:---|:---|:---|
| capital | 总资金（元），所有信号按这笔钱算账 | 10000 ~ 1 亿 |
| grid.grid_step | 网格间距（小数，2.5% = 0.025） | 0.005 ~ 0.2 |
| grid.base_ratio | 底仓占比（小数，40% = 0.4） | 0 ~ 1 |
| grid.levels | 档位数 | 2 ~ 20 |
| grid.level_amount | 每档金额（元）；个股建议一手整数倍 | ≥100 |
| grid.max_position_ratio | 单标的上限（小数） | 0.01 ~ 1 |
| grid.stop_loss_ratio | 单标的止损线（小数，10% = 0.1） | 0.01 ~ 0.5 |
| grid.floor_buffer | 下限缓冲（小数，10% = 0.1） | 0 ~ 0.5 |
| grid.lookback_days | 回看窗口（交易日），120 ≈ 半年 | 20 ~ 500 |
| grid.targets[] | 标的池：symbol 6 位代码；name 显示名；type ∈ etf/index/stock；level_amount 可选（0 或缺省 = 用全局每档金额） | symbol 必填 6 位数字 |
| risk.reserve_liquidity | 预留流动性（小数，始终保留的现金比例） | 0 ~ 0.5 |
| risk.max_total_position | 总仓位上限（小数，88% = 0.88） | 0.1 ~ 1 |
| risk.single_side_down_days | 单边下跌观察（天），连续 N 天下跌信号标「观察」 | 1 ~ 10 |
| convertible_bond.max_holdings | 转债最多持有（只） | 1 ~ 20 |
| convertible_bond.per_amount | 每只转债金额（元） | ≥500 |
| convertible_bond.max_position_ratio | 单只转债上限（小数） | 0.01 ~ 1 |
| convertible_bond.double_low_top | 双低候选（只），双低 = 价格 + 溢价率×100 | 1 ~ 50 |
| convertible_bond.buy_price_max | 买入价上限（元），买入条件 A | 50 ~ 300 |
| convertible_bond.buy_premium_max | 买入溢价上限（%），买入条件 B | 0 ~ 100 |
| convertible_bond.sell_price_gt | 卖出价阈值（元），卖出条件 A | 50 ~ 500 |
| convertible_bond.sell_premium_gt | 卖出溢价阈值（%），卖出条件 B | 0 ~ 200 |
| convertible_bond.sell_double_low_pct | 双低排名阈值（小数，20% = 0.2），卖出条件 C | 0.01 ~ 1 |
| convertible_bond.combo_stop_loss | 组合止损（小数，8% = 0.08） | 0.01 ~ 0.5 |

## 4.2 data/holdings.json —— 持仓回填（页面表单 ↔ 组合计算）

对应部署版 holdings.csv 列（type/code/name/quantity/cost_price/note）；current_price 由行情自动回填，不留人工位。初始化模板 `positions: []`。

```json
{
  "positions": [
    {"type": "stock", "code": "600001", "name": "示例科技", "quantity": 100,
     "cost_price": 33.0, "note": "一手底仓"}
  ],
  "history": [
    {"type": "etf", "code": "510888", "name": "示例ETF", "quantity": 500,
     "cost_price": 4.1, "note": "清仓离场", "removed_at": "2026-12-23T10:00:00+08:00"}
  ],
  "updated_at": "2026-11-13T10:00:00+08:00"
}
```

| 字段 | 含义 | 说明 |
|:---|:---|:---|
| positions[].type | 类型 ∈ stock/etf/index/cb | 网格持仓 etf/index/stock、转债持仓 cb；与引擎 _GRID_TYPES 对齐 |
| positions[].code | 6 位代码 | 与 targets[].symbol 对齐才能联动信号 |
| positions[].name | 显示名 | 任意 |
| positions[].quantity | 持股数量 | 正整数 |
| positions[].cost_price | 成本价（元） | 浮亏/浮盈按此算；0 = 未回填 |
| positions[].note | 备注 | 可选 |
| positions[].group | 分组（@113 起，与关注池同款；清仓转关注时默认带入） | 可选 |
| history[] | 清仓留档（@114 起） | 保存时对比前后 positions，被移除的条目自动写 入；滚动保留 20 条；历史中心「💼 持仓历史」可「↩ 重新持仓」恢复或「删除」清除 |
| history[].type/code/name | 原持仓快照 | 与 positions[] 同构 |
| history[].quantity/cost_price/note | 原持仓快照 | 清仓时点快照 |
| history[].removed_at | 清仓时间（ISO 8601） | 页面写回时自动填；恢复/删除的定位键（含 code） |
| updated_at | 最近修改时间 | 页面写回时自动刷新 |

## 4.3 outputs/signals.json —— 信号结果（refresh.py 落盘，页面只读）

一张 JSON 聚合部署版全部输出，页面一次 fetch 渲染 9 区块：

```json
{
  "generated_at": "2026-11-13T15:35:00+08:00",
  "source": "RULE",
  "quotes": {"510888": {"price": 4.114, "pct_change": 0.52, "date": "2026-11-12", "src": "baostock"}},
  "market": {"updated_at": "2026-11-13T15:35:00+08:00",
             "indices": [{"code": "s_sh000001", "name": "上证指数", "market": "A股", "price": 3584.58,
                          "pct_change": -0.5, "source": "sina-hq"}]},
  "signals": [
    {"priority": 1, "target_type": "etf", "target_code": "510888", "target_name": "示例ETF",
     "action": "paused", "amount": 0.0, "trigger_reason": "现价已跌破下限，暂停买入",
     "risk_status": "pass"}
  ],
  "levels": [{"symbol": "510888", "name": "示例ETF", "current_price": 4.114, "level": 1,
              "upper_sell": 4.217, "lower_buy": 4.011, "distance_pct": 2.5, "level_amount": 4000}],
  "portfolio": {"total_asset": 63645.0, "cash": 50000.0, "grid_value": 13645.0, "cb_value": 0.0,
                "position_pct": 27.3, "max_single": 11.2, "combo_pnl_pct": 0.0},
  "risk_gate": {"market_status": "normal", "single_side_down_days": 0},
  "cb": {"candidates": [], "sells": []},
  "health": {"ok": true, "markets": {"510888": {"source": "baostock", "stale": false,
              "last_success": "09:41:22", "warnings": ["AkShare 主源超时，BaoStock 接棒"]}}},
  "recommendations": {"battle_plan": {"available": true, "zone": "cold", "recommended": {"preset": "均衡成长", "risk": "均衡"}, "aligned": {"preset": false, "risk": false, "all": false}},
                     "watch_radar": {"available": true, "ranked": [{"symbol": "600000", "score": 77.2, "reasons": ["距买档 2.5%", "估值 S 级"]}], "pending": [], "sample_note": "关注池 4 只 · 可评 2 只 · 未评级 2 只"},
                     "rebalance_rx": {"status": "warn", "checks": [{"key": "single", "status": "ok", "value": 16.8, "limit": 20.0}], "exposure": {"stock": 16.5, "etf": 15.7, "cb": 0.0, "cash": 67.7}}},
  "factors": {"items": [{"symbol": "600000", "name": "示例银行", "pe_ttm": 5.2, "pb": 0.6,
              "dy": 4.8, "pe_pct_self": 0.12, "pb_pct_self": 0.08, "score": 90, "grade": "S",
              "note": "自身历史分位打分（估值越低分越高，PE/PB 双因子平均）"}],
              "warnings": []},
  "ai_review": "（可选）AI 审查附注全文"
}
```

| 字段 | 区块 | 语义 |
|:---|:---|:---|
| generated_at / source | 0 状态栏 | 生成时间、来源恒为 RULE |
| quotes | 0.5 实时快照 | 各标的现价快照（price/pct_change/date/src；pct_change 为当日涨跌幅百分比，缺失时按前收自算） |
| market | 0 大盘行情 | indices 指数列表（code/name/market/price/pct_change/source）；market ∈ A股/港股/美股 |
| signals[] | 1 操作清单 | priority 1-3 排序；action ∈ buy/sell/paused/observe/hold；risk_status ∈ pass/blocked |
| levels[] | 4 网格档位 | 每标的档位表：current_price/level/upper_sell/lower_buy/distance_pct/level_amount |
| portfolio | 3 组合总览 | 总资产/现金/网格市值/转债市值/仓位比/单标最大/组合盈亏 |
| risk_gate | 0 状态栏 | market_status ∈ normal/observe/blocked；single_side_down_days 连续下跌天数 |
| cb | 5 转债轮动 | candidates 候选池、sells 卖出清单 |
| health | 6 数据健康 | ok 布尔；markets 逐标的源/新鲜度/警告/最近成功时间（last_success HH:MM:SS，缓存兜底不写） |
| factors | 0.6 因子打分卡 | items[] 逐标的估值分（pe_ttm/pb/dy 当前值 + pe_pct_self/pb_pct_self 自身历史分位 + score/grade 打分）；warnings[] 拉取受阻清单。标的池 + 关注池中 type=stock 的标的参评（ETF/指数无市盈率不参评） |
| recommendations | —（v1.75.0 起） | 三推荐器聚合：battle_plan 今日作战卡（温度→方案/风控映射 + aligned 对齐态）、watch_radar 关注池雷达（三因子打分 TOP3 + pending 待评级）、rebalance_rx 再平衡处方（体检四项 + 超标处方，只处方不执行）。旧页面无此字段自动忽略，零破坏 |
| ai_review | 2 AI 附注 | 可空字符串；永不与 signals 混排 |

**recommendations 推荐引擎**（@1.75.0）：refresh 链末尾聚合三推荐器，推荐对象是「纪律配置」而非交易指令（不下单/不荐股/需确认/可降级，任一数据缺失降级标注绝不硬算）：

- `battle_plan`（今日作战卡）：市场温度五档 → 方案匣 + 风控模板映射（frozen→进取积极+均衡；cold/neutral→均衡成长+均衡；hot→均衡成长+稳健；overheat→新手稳健+保守）；`reasons` 三行理由（估值/波动/温度走势，缺失替换降级文案）；`aligned` 当前方案（presets.active）与当前风控（config.risk 匹配内置模板）相对推荐的对齐态；温度不可用 → `available:false` 不硬推映射
- `watch_radar`（关注池雷达）：三因子打分（估值 40% 因子打分卡等级折算 + 距买档 30% + 温度适配 30%）→ TOP3；`grid_dist` 为锚维度——无网格档位的标的直接进 `pending`（note 区分「标的池但档位缺失」与「非网格标的」），估值/温度缺失降级、权重归一；factors 未接入刷新链时估值维整体降级并在 `sample_note` 明示
- `rebalance_rx`（持仓再平衡处方）：组合体检四项（单一标的/前3集中/行业集中/股债暴露），超标项出处方「若降至上限约释放 X 元 + 按当前温度方向（低温补买档/高温留现金/中性回归网格中枢）」；`max_single` 取组合快照与持仓自算较大者双口径防漏；只处方不执行，实际调整由用户手动完成

**factors 打分口径**（@22）：PE/PB 取乐咕乐股历史序列（akshare `stock_a_indicator_lg`，免费源免登录，JSL_COOKIE 只用于转债不用于因子），各自计算「当前值在自身历史中的分位」，分位越低估值越低、得分越高：`legs = [(1-pe_pct_self)×100, (1-pb_pct_self)×100]`，`score = round(mean(legs))`，双因子缺一按单因子；`grade`：S≥80 / A≥65 / B≥50 / C≥35 / D<35。拉不到序列的标的记入 warnings，不参评。

## 4.4 备份与恢复（backup/ + 页面导出导入）

四份 JSON 都有三重保险：写回前自动留档、一键导出、一键导入恢复。

| 能力 | 触发点 | 行为 |
|:---|:---|:---|
| 自动备份 | 页面表单写回 config/holdings（serve.py PUT） | 覆写前旧档滚动存 `<看板>/backup/` |
| 自动备份 | refresh.py 落 signals.json | 覆写前旧档滚动存 `<看板>/backup/` |
| 导出 | 页面右下角「⇩」 | 四份 JSON 合成 `mentor-backup-<时间戳>.json` 下载（signals 尚未生成时为 null，presets 同理） |
| 导入 | 页面右下角「⇧」 | 选备份文件 → 契约校验 → 逐份 PUT 写回 → 页面自动刷新 |

- 备份命名：`<原名>.bak-YYYYMMDD-HHMMSS`（同秒多次写回追加 `-1`/`-2`）；滚动上限：每文件只留最近 3 份，超出自动删旧
- backup/ 目录不对 HTTP 暴露（serve.py 一律 404），历史数据只在本地磁盘
- 导出文件结构：`{exported_at, config, holdings, signals, presets, watchlist, simulations, risk_presets, trades}`（signals/presets/watchlist/simulations/risk_presets/trades 可空，旧备份缺段时导入跳过）
- 导入本身就是写回，写回前旧档同样自动留档——导入前状态永远可找回，可反悔

## 4.5 data/presets.json —— 方案匣（多套参数快照的保存/切换/删除）

初始化模板：内置四套预置方案（default 兜底 + 新手稳健/均衡成长/进取积极，各为完整 config 快照，字段边界与 4.1 同表）：

> 页面兜底：reference.html 内置同款四套种子（与本节模板同源同值），presets.json 缺失/损坏时方案匣仍显示四套预置方案。

```json
{
  "active": "default",
  "presets": {
    "default": {
      "capital": 50000,
      "grid": {
        "grid_step": 0.025, "base_ratio": 0.4, "levels": 5, "level_amount": 4000,
        "max_position_ratio": 0.2, "stop_loss_ratio": 0.1, "floor_buffer": 0.1, "lookback_days": 120,
        "targets": [
          {"symbol": "510888", "name": "示例ETF", "type": "etf"},
          {"symbol": "600000", "name": "示例银行", "type": "stock", "level_amount": 3000}
        ]
      },
      "risk": {"reserve_liquidity": 0.12, "max_total_position": 0.88, "single_side_down_days": 3},
      "convertible_bond": {
        "max_holdings": 7, "per_amount": 3500, "max_position_ratio": 0.15,
        "double_low_top": 7, "buy_price_max": 124.0, "buy_premium_max": 20.0,
        "sell_price_gt": 130.0, "sell_premium_gt": 30.0,
        "sell_double_low_pct": 0.2, "combo_stop_loss": 0.08
      }
    },
    "新手稳健": {
      "capital": 50000,
      "grid": {
        "grid_step": 0.03, "base_ratio": 0.5, "levels": 5, "level_amount": 3000,
        "max_position_ratio": 0.15, "stop_loss_ratio": 0.08, "floor_buffer": 0.15, "lookback_days": 120,
        "targets": []
      },
      "risk": {"reserve_liquidity": 0.25, "max_total_position": 0.6, "single_side_down_days": 3},
      "convertible_bond": {
        "max_holdings": 3, "per_amount": 3000, "max_position_ratio": 0.12,
        "double_low_top": 5, "buy_price_max": 115.0, "buy_premium_max": 15.0,
        "sell_price_gt": 125.0, "sell_premium_gt": 25.0,
        "sell_double_low_pct": 0.25, "combo_stop_loss": 0.06
      }
    },
    "均衡成长": {
      "capital": 50000,
      "grid": {
        "grid_step": 0.025, "base_ratio": 0.45, "levels": 5, "level_amount": 4000,
        "max_position_ratio": 0.2, "stop_loss_ratio": 0.1, "floor_buffer": 0.1, "lookback_days": 120,
        "targets": []
      },
      "risk": {"reserve_liquidity": 0.15, "max_total_position": 0.75, "single_side_down_days": 3},
      "convertible_bond": {
        "max_holdings": 5, "per_amount": 3500, "max_position_ratio": 0.15,
        "double_low_top": 6, "buy_price_max": 120.0, "buy_premium_max": 18.0,
        "sell_price_gt": 128.0, "sell_premium_gt": 28.0,
        "sell_double_low_pct": 0.2, "combo_stop_loss": 0.08
      }
    },
    "进取积极": {
      "capital": 50000,
      "grid": {
        "grid_step": 0.02, "base_ratio": 0.35, "levels": 6, "level_amount": 5000,
        "max_position_ratio": 0.25, "stop_loss_ratio": 0.12, "floor_buffer": 0.08, "lookback_days": 120,
        "targets": []
      },
      "risk": {"reserve_liquidity": 0.08, "max_total_position": 0.9, "single_side_down_days": 2},
      "convertible_bond": {
        "max_holdings": 7, "per_amount": 3500, "max_position_ratio": 0.18,
        "double_low_top": 7, "buy_price_max": 124.0, "buy_premium_max": 20.0,
        "sell_price_gt": 130.0, "sell_premium_gt": 30.0,
        "sell_double_low_pct": 0.18, "combo_stop_loss": 0.1
      }
    }
  }
}
```

预置方案选型表（普通投资者按阶段与行情选；全部字段取值都在 4.1 边界内）：

| 方案 | 适合谁 / 什么行情 | 核心差异（vs default） |
|:---|:---|:---|
| default | 内置兜底，与 config.json 默认同源 | 中性均衡 |
| 新手稳健 | 刚入门 / 熊市防守 | 留 25% 现金、仓位上限 60%、3% 大网格少折腾、单标的 15%、止损 8%；转债 3 只且买价 115/溢价 15 更严 |
| 均衡成长 | 有一定经验 / 震荡市 | 留 15% 现金、仓位 75%；转债 5 只，买价 120/溢价 18 |
| 进取积极 | 经验丰富 / 牛市主升 | 留 8% 现金、仓位 90%、2% 小网格高频、6 档、单标的 25%、止损 12%；转债 7 只、组合止损 10% |

切换提醒（切换 = 用快照整体覆盖 config.json）：
- **capital 是占位值 50000**——切完在参数配置里改回实际资金（所有预置方案同款占位）
- **targets 为空**（default 是示例标的）——切完填自己的标的池
- 改完对助手说「刷新信号」才生效

| 字段 | 含义 | 取值边界 |
|:---|:---|:---|
| active | 当前生效方案名 | 必须指向 presets 中存在的键（可为空 = 未激活） |
| presets | 方案名 → 完整 config 快照 | 每个快照与 config.json 同契约（serve.py 复用同一校验）；方案名非空字符串；「default」不可删除（页面与助手都拦） |

语义：

- **切换** = 用 `presets[name]` 整体覆写 config.json（写前自动备份）→ active 指向该方案 → 需重新刷新信号才生效
- **另存为** = 把当前已生效 config.json 快照进 presets（同名覆盖）
- **删除** = 只删快照，不影响 config.json；删除的是 active 时 active 指回 default
- presets.json 不参与 refresh.py 计算链——引擎永远只读当前生效的 config.json
- 页面写回走 serve.py PUT（白名单第四文件），备份/导出导入与其他三份同规则

## 4.6 data/watchlist.json —— 关注池（页面表单 ↔ 行情/因子/阶梯预览）

@22 新增：关注池 = 盯着还没买的标的，refresh.py 把它们并入行情快照 / 因子打分卡 / 网格阶梯（可预览）但**不触发买入提醒**（信号只在标的池内出）。想动手时把标的加进 config.grid.targets 即可。初始化模板 `watch: []`。

@113 起**关注与持仓可并存**（不再是「持仓 ⊂ 关注池」的包含关系）：同一标的可以同时挂在两边，页面互打标记——关注卡显示「💼 已在持仓」、持仓表单行显示「👁 已关注」。联动交互：关注行「➕ 持仓」预填持仓表单，持仓保存后询问「从关注移除 / 两边都保留」；持仓清仓保存后逐个询问「是否转入关注池（可填分组名）」；关注/持仓均支持 `group` 分组字段，关注池弹框顶部分组 chips 筛选。

```json
{
  "version": 1,
  "watch": [
    {"symbol": "600519", "name": "示例白酒", "type": "stock", "note": "等回调到 1500 再看"}
  ],
  "history": [
    {"symbol": "601318", "name": "示例保险", "type": "stock", "note": "短期不 看",
     "removed_at": "2026-12-23T10:30:00+08:00"}
  ],
  "updated_at": "2026-12-16T10:00:00+08:00"
}
```

| 字段 | 含义 | 说明 |
|:---|:---|:---|
| version | 契约版本 | 恒为 1（升级时 +1 并做迁移） |
| watch[].symbol | 6 位代码 | 必填；serve.py 校验 6 位数字 |
| watch[].name | 显示名 | 必填；页面行情快照用它显示 |
| watch[].type | 类型 ∈ stock/etf/index/cb | 因子打分只评 stock；cb 走转债引擎预览 |
| watch[].note | 备注（为什么关注/什么价位想买） | 可选 |
| watch[].group | 分组（如「科技组」「资源组」，弹框分组筛选用） | 可选（@113） |
| history[] | 移除留档（@114 起） | 保存时对比前后 watch，被移除的条目自动写入；滚动保留 20 条；历史中心「👁 关注历史」可「↩ 重新关注」恢复或「删除」清除 |
| history[].symbol/name/type/note | 原关注快照 | 与 watch[] 同构 |
| history[].removed_at | 移除时间（ISO 8601） | 页面写回时自动填；恢复/删除的定位键（含 symbol） |
| updated_at | 最近修改时间 | 页面写回时自动刷新 |

语义：

- **去重**：refresh.py 拉数时 fetch_list = targets ∪ watch（同 symbol 去重，以 targets 为准）；@113 起关注与持仓可并存——已在持仓的标的仍可留在关注池（页面互打标记），已进标的池的标的无需再进关注池
- **不产生信号**：关注池标的只出现在 quotes/levels/factors 里，signals[] 不含它们
- **页面入口**：右下角「关注」按钮；行情快照表格对关注池标的打「👁 关注」徽章
- 页面写回走 serve.py PUT（白名单第五文件），备份/导出导入同规则

## 4.7 outputs/history.json + history/ —— 信号历史与复盘（@22）

每次「刷新信号」成功后，serve.py 自动把 signals.json 快照滚动留档 `outputs/history/signals-<YYYYMMDD-HHMMSS>.json`（HISTORY_KEEP=20 份，超出删最旧），并更新清单 `outputs/history.json`。同一次刷新（generated_at 相同）不重复留档。

```json
{
  "list": [
    {"file": "signals-20261210-153500.json", "at": "2026-12-10T15:35:00+08:00"}
  ]
}
```

| 字段 | 含义 |
|:---|:---|
| list[] | 快照清单（新在前或后不保证，页面按 at 排序展示） |
| list[].file | 快照文件名（outputs/history/ 下） |
| list[].at | 留档时间 |

**快照结构**：signals.json 全量副本（signals + quotes + levels 等），页面复盘助手直接 fetch 对比。

**复盘命中率口径**（页面「信号复盘」弹窗 + 助手对话复盘同源）：

- 取每份快照 signals[] 里 action=buy 的信号，参考价 = 快照 quotes[target_code].price
- 与当前最新 quotes[target_code].price 对比：现价 > 参考价 = 赚、< = 亏、= = 平（不计入分母）
- 命中率 = 赚 / (赚 + 亏)；按标的与全局两层汇总
- 网格策略赚的是波动档差，命中率只反映「跟买点有没有跟对方向」，非收益预测

## 4.8 data/simulations.json —— 试算快照（@23，情景试算器「存为快照」留档）

情景试算器底部「💾 存为快照」把本次试算（买入价/每档金额/间距/档位 + 推导出的止损价与往返均值）留档一份，快照对比工具里横向看历史试算、可删除。纯本地计算产物，不参与 refresh.py 计算链。无种子文件：缺失/损坏时页面用空清单兜底（`{version: 1, list: []}`）。

```json
{
  "version": 1,
  "list": [
    {
      "at": "2026-12-16 10:30:00",
      "symbol": "510888",
      "price": 3.25,
      "amount": 4000,
      "stepPct": 0.025,
      "levels": 5,
      "stop": 2.925,
      "avgRt": 3.4
    }
  ]
}
```

| 字段 | 含义 | 说明 |
|:---|:---|:---|
| version | 契约版本 | 恒为 1 |
| list[] | 试算快照清单（新存追加在末尾） | 页面快照对比工具按序展示 |
| list[].at | 存快照时间 | 本地时间 YYYY-MM-DD HH:mm:ss |
| list[].symbol | 标的代码 | 试算时选的标的 |
| list[].price | 买入价 | 元 |
| list[].amount | 每档金额 | 元 |
| list[].stepPct | 网格间距 | 小数（0.025 = 2.5%） |
| list[].levels | 档位数 | 整数 |
| list[].stop | 止损价（price × (1 − stop_loss_ratio)，取当前 config.grid） | 元 |
| list[].avgRt | 档位往返收益均值（%） | 存时快照值，非实时 |

语义：

- 页面写回走 serve.py PUT（白名单第六文件），写前自动备份（规则同其余 data/ 文件）
- 快照删除只从 list 中移除条目；导出/导入备份时 simulations 随包导出（可空）

## 4.9 data/ai.json —— AI 会话（多模型清单 + 会话历史，@24）

页面右下角悬浮球 → AI 会话抽屉的数据文件；PUT 白名单第七文件（校验 + 写前备份同其余 data/ 文件）。首次打开页面不存在时由前端创建（版本 1 空结构）。

```json
{
  "version": 1,
  "models": [
    {
      "id": "uuid",
      "name": "显示名（如 DeepSeek 主力）",
      "baseUrl": "http(s)://…（OpenAI 兼容 Base URL）",
      "model": "模型名（如 deepseek-chat）",
      "apiKey": "可选，本机明文存储",
      "enabled": true
    }
  ],
  "activeModelId": "auto | 模型 id",
  "chats": [
    {
      "id": "uuid",
      "title": "会话名（首条消息前 24 字自动命名，可手动改名）",
      "createdAt": 1730000000000,
      "messages": [
        { "role": "user | assistant", "content": "正文（Markdown）", "at": "HH:mm",
          "modelName": "可选，assistant 消息的模型名", "fallback": false }
      ]
    }
  ]
}
```

语义：

- **models 数组顺序 = 自动降级顺序**：`activeModelId: "auto"` 时服务端按序尝试 enabled 模型，某模型不可用（连接失败/HTTP 错误/超时）自动切下一个，全部失败返回 error 事件；`activeModelId` 指向某模型 id 时只试该模型。
- apiKey 只存本机 data/ai.json，仅在对话时经本机 serve.py 转发到上游，不出本机；模型管理弹框可一键套用常用预设（OpenAI/DeepSeek/Kimi/通义千问/智谱/Ollama 本地/硅基流动）。
- chats 为会话历史（多会话）；消息内容为 Markdown 原文（前端渲染后展示），上下文注入（持仓/信号/行情摘要）由前端拼装、不出本机。
- /api/chat 为 POST 接口：请求 `{modelId:"auto"|id, messages:[{role,content}], temperature?}`，响应为 SSE（text/event-stream）：`event: start {model,modelName,fallback}` → 多条 `event: delta {text}` → `event: done {modelName,fallback}`；失败 `event: error {msg,tried,last}`（tried=已试模型名列表）。

## 4.10 data/risk-presets.json —— 风控模板库（@35，页面表单 ↔ 风控中心）

风控参数模板库：多套 risk 段快照（只含风控三参数），与方案匣（4.5 完整参数快照）相互独立。切换模板只覆盖 config.risk 段，不动 grid/convertible_bond；切方案仍会带方案内 risk 段，与任一风控模板都对不上时顶部徽章显示「自定义风控」。

```json
{
  "version": 1,
  "active": "均衡",
  "presets": {
    "保守": { "reserve_liquidity": 0.30, "max_total_position": 0.50, "single_side_down_days": 4 },
    "稳健": { "reserve_liquidity": 0.25, "max_total_position": 0.60, "single_side_down_days": 3 },
    "均衡": { "reserve_liquidity": 0.12, "max_total_position": 0.88, "single_side_down_days": 3 },
    "进取": { "reserve_liquidity": 0.08, "max_total_position": 0.90, "single_side_down_days": 2 }
  }
}
```

| 字段 | 说明 |
|:---|:---|
| version | 恒为 1 |
| active | 最近应用过的模板名（展示用，可空） |
| presets | 模板名 → risk 段快照（三个字段语义与 config.risk 完全一致，见 4.1） |

语义：

- **内置四套**（保守/稳健/均衡/进取，选中样式与 config.risk 匹配时标记「当前」），不可删除；用户「另存当前风控为模板」追加到 presets（同名覆盖）。
- **应用模板** = 深拷贝模板 → 覆盖 config.json 的 risk 段（serve.py 写前自动备份）→ 写回本文件 active；切换后需重新刷新信号才生效。
- 文件缺失时页面用内置种子兜底展示（不自动落盘），首次应用/另存时才 PUT 写回；删除只删模板不影响当前生效参数。
- 导出导入：包含在 mentor-backup JSON 的 `risk_presets` 段（可空，旧备份缺段跳过）。

## 4.11 config.json 的 push 推送段（@123）

参数配置弹框「推送」页签 ↔ refresh.py 推送环节（`_push_alerts`）：刷新信号完成后按通道推送「⏰ 到价提醒」与「⚠️ 计划偏离」（命中才推、静默周期内同项不重复，未配置静默跳过）。

```json
"push": {
  "channel": "none",        // 通道：none 不推送 / telegram / smtp
  "alert_pct": 2.0,         // 到价提醒阈值 %（现价距最近买/卖档 < 此值触发，0.5~10）
  "requiet_hours": 12,      // 同项静默周期小时（周期内同 key 不重复推，1~168）
  "report_daily": false,   // @148 每日复盘推送：true 时每天最多推一次当日复盘摘要
  "tg": {                   // channel=telegram 时生效
    "token": "",            // Bot Token（@BotFather 创建）
    "chat_id": ""           // 接收人 Chat ID（@userinfobot 获取）
  },
  "sm": {                   // channel=smtp 时生效
    "host": "",             // SMTP 服务器（如 smtp.qq.com）
    "port": 465,            // 端口（QQ：SSL 465 / STARTTLS 587）
    "mode": "ssl",          // 加密：ssl / starttls
    "from": "",             // 发件邮箱
    "password": "",         // SMTP 授权码（非登录密码）
    "to": ""                // 收件邮箱
  }
}
```

- **静默去重**：`outputs/push-state.json` 记各提醒项上次推送时刻（key 如 `lv:510888` 到价、`pf:total` 总仓位），静默周期内同项不重复；条件解除即清项、再次命中重新提醒。
- **降级纪律**：未配置通道（channel=none 或 push 段缺失）静默跳过；推送失败（网络/凭据错）只打日志不阻塞刷新链。
- **每日复盘推送**（@148，`_push_report`）：report_daily=true 时刷新完成后推当日复盘摘要（市场风控 / 今日信号买卖计数 / 总仓位与单一标的占比 / 本月已实现盈亏与胜率 / 数据健康），push-state.json 记 `report:YYYY-MM-DD` 键当天去重，`_push_alerts` 的条件解除清理不会误删 report: 键。
- **方案快照隔离**：切换方案（applyPreset）保留当前 push 配置——方案快照（presets.json）不含 push 段，方案覆盖只动 config 其余段。

## 4.12 data/trades.json —— 交易流水账本（@148，页面表单 ↔ FIFO 配对）

流水账本弹窗（右下角「流水」）：逐笔记录买卖（手动添加 + CSV 导入），页面按 code 分组、按 at 排序做 FIFO 配对，算出逐笔已实现盈亏 / 累计盈亏 / 胜率 / 近 12 个月盈亏日历热力图；AI 会话上下文自动注入最近流水摘要；复盘报告弹窗引用本月盈亏与胜率。**本文件只做记录与统计，不参与网格计算。**

```json
{
  "version": 1,                 // 契约版本（固定 1）
  "trades": [
    {
      "at": "2026-12-10",       // 交易日期 YYYY-MM-DD（FIFO 排序键）
      "code": "510888",         // 6 位数字代码
      "name": "沪深300ETF",      // 标的名称（展示用，可空字符串）
      "dir": "buy",             // 方向：buy 买入 / sell 卖出
      "price": 3.985,           // 成交单价（>0）
      "qty": 1000,              // 成交数量（>0，基金份额 / 股票股数）
      "fee": 5.0,               // 手续费（>=0，含佣金过户费等）
      "note": ""                // 备注（可选，如「网格买入第 3 档」）
    }
  ]
}
```

- **FIFO 配对口径**：同 code 的买入按时间入队（含费单价 = price + fee/qty），卖出从队首配对（净得单价 = price - fee/qty），逐笔盈亏 = (净得 - 含费成本) × 配对数量；盈亏归属卖出笔的 at 所在月份。胜率 = 盈亏 > 0 的卖出笔 / 卖出笔总数（无卖出时显示「暂无卖出」）。
- **CSV 导入向导**：UTF-8/GBK 编码自动检测 + 分隔符检测（逗号/制表符）+ 表头检测 + 8 字段列映射自动猜测（date/code/name/dir/price/qty/fee/note 按表头关键字 + 值正则比例 ≥0.7），日期归一（2024/5/6、2024.05.06、20240506 → YYYY-MM-DD），方向归一（买/申购/buy → buy，卖/赎回/sell → sell），按 `at|code|dir|price|qty` 去重后追加。
- **写回通道**：页面保存经 serve.py 白名单 PUT（`data/trades.json`，写前自动留档），契约校验同 4.2 级——version==1、trades 数组、at 格式、code 6 位数字、dir∈buy/sell、price/qty>0、fee>=0。
- **权限分组**：流水挂「持仓」权限组（data-mod="pos"），只读访客（CLOUD_RO）不可见写操作；本地 file:// 模式全功能。

## 兼容承诺

- 新增字段一律加在末尾且带默认值（旧页面读新 JSON 不崩）；删除字段必须模板版本 bump + 深升级。
- signals.json 由 refresh.py 全量覆写（原子写），页面/助手都不允许手改；唯一例外是「⇧ 导入恢复」（经 serve.py 白名单 PUT，写前同样留档）。
