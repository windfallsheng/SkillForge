# report-collector（通用数据采集器）· 设计文档

> 一个采集器，五种周期复用：git/文件/远程三通道聚合 → 标准 JSON + 人类可读摘要。本技能实现入口为 [SKILL.md](../report-collector/SKILL.md) 的「采集流程」。

## 1. 定位

报表五件套（日报/周报/月报/季报/年报）的**统一取数入口**：按 DATA_SOURCES 清单（git 仓库 / 本地文件 / 远程 URL 三通道，远程可带 token 鉴权）运行 `scripts/report-collect.py` 聚合数据，输出标准 JSON（提交数 / 增删行数 / 日周月分布 / 里程碑）与人类可读采集摘要。业内「数据聚合 → 趋势分析 → 报告生成」三环流水线的第一环。

## 2. 设计理念

1. **一个采集器、五种周期复用**：日报传当天窗口、周报传本周、月报传当月、季报传当季、年报传全年——采集逻辑零差异，五统计 skill 共享同一份口径
2. **静默跳过不编造**：路径不存在 / 非 git 仓库 / 二进制文件 / url 拉取失败 / 未知 type 一律静默跳过（记入 JSON 的 status=skipped 与 skip_reason），不报错、不中断、不编造
3. **透明剔除**：生成物（node_modules / dist / *.lock / .speccore 等内置剔除表 + EXCLUDE_EXTRA 追加）不计入增删行数，但按来源记入 excluded 字段，采集摘要同步展示「剔除生成物 +X/-Y」
4. **增量缓存**：同 git 源同窗口上次成功 → 直接复用（from_cache: true）；--full 忽略缓存全量重扫（年报用）；缓存文件 ~/.skillforge/report-state.json 可安全删除
5. **零依赖**：脚本仅用 Python 3.8+ 标准库（YAML 解析优先 PyYAML，缺失时内置 mini 解析器兜底）；环境无 Python 时按 collect.md 手工命令模板降级

## 3. 架构

```
report-collector/
├── SKILL.md              # 薄入口（DATA_SOURCES 意图路由规则）
├── user-config.md        # 用户配置（DATA_SOURCES 清单 + EXCLUDE_EXTRA，CONFIG_VERSION: 1）
├── scripts/
│   └── report-collect.py # 采集核心（纯标准库，三通道）
└── resources/
    ├── collect.md        # 命令模板与参数映射
    ├── json-contract.md  # 标准 JSON 字段契约（与脚本字段一一对应）
    └── usage-guide.md    # 咨询应答原样输出源
```

**数据契约**：DATA_SOURCES 是数据源唯一真相源（五统计技能收集数据时也先读本清单跑采集器）；git/file/remote 三类型含 mac/win 双平台字段；remote 通道带 token 鉴权（飞书 user_access_token 等用户 OAuth 授权，token 放 user-config.md 用户自填、脚本读取、不落记忆）。

## 4. 工作流

0 读配置（DATA_SOURCES + EXCLUDE_EXTRA）→ 1 运行采集器（三通道 + 参数映射 + 增量缓存）→ 2 解读标准 JSON（字段口径 / 状态枚举 / 剔除统计）→ 3 采集摘要反馈（脚本 stderr 引用，全失败时明确告知并退回纯口述模式）→ 4 使用咨询。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `scripts/report-collect.py` | 采集逻辑真相源 | 输出字段改动必须同步 json-contract.md |
| `resources/json-contract.md` | JSON 字段契约真相源 | 与脚本一一对应 |
| `user-config.md` 的 DATA_SOURCES | 数据源唯一真相源（五报共用） | 永不覆盖 |
| `~/.skillforge/report-state.json` | 增量缓存 | 可安全删除 |

## 6. 升级保护

- **CONFIG_VERSION=1**：发现版本不一致 → 备份 `.bak-时间戳` → 迁移 → 告知
- **文档同步自检纪律**：脚本字段与 json-contract.md 必须一一对应，改一处同步另一处；grep 全仓新旧词零残留
- 无 HTML 产物 → 无回炉机制；统计数字一律来自脚本输出，禁止手改

## 7. 后续路线

- 待落地通道：本地 iCal 日历导出文件
- 远程通道扩展：更多鉴权 API（Jira/TAPD/禅道已评估，remote + token 接入）
- 采集摘要可视化（表格化来源与剔除统计）
