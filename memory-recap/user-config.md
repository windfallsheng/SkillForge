# memory-recap 用户配置

执行本技能前先读本文件。升级技能时本文件不会被覆盖，你的修改永久保留。

```yaml
CONFIG_VERSION: 3
LAUNCH: artifact        # skill / artifact / none（星港挂载方式）

# —— 落盘 ——
DIR: ~/.skill-forge/recap   # 快照落盘目录（每次执行一个子目录 <slug>-<日期>-v<N>/）
INDEX: true                 # 是否维护 DIR/INDEX.md（按项目 → 主题 → 时间线聚合，读取前先看索引）；false = 只列目录

# —— 产出规格 ——
LAYER1_MAX: 300             # 第 1 层摘要字数上限（新会话只读这一层）
BUCKET_MAX: 8               # 第 2 层每个分类桶最多条数，超出合并成「其他 N 条」
GEN_HTML: true              # 是否生成 HANDOFF.html 观感版（false = 只写 md）

# —— 生命周期 ——
EXPIRE_DAYS: 7              # 快照有效期（天）：过期读取时提醒并移入 DIR/history/
KEEP_VERSIONS: 0            # 同主题保留最近 N 个版本（0 = 全部保留，不自动清理）

# —— 交互 ——
CONFIRM: true               # 落盘前先给初稿确认（三段式）；false = 直接落盘
AUTO_DISTRIBUTE: ask        # 分发提示词 / 决策：ask = 问用户 / never = 只存指针 / always = 直接写入兄弟技能

# —— 隐私 ——
REDACT: true                # 写入前脱敏：令牌密钥、绝对用户路径（/Users/<name>、C:\Users\<name>）替换为占位符
```

> 临时口头要求（仅当次生效，不改本文件）：说「不要 HTML」→ 当次 `GEN_HTML=false`；说「短一点」→ 当次 `LAYER1_MAX=150`；说「不用问直接存」→ 当次 `AUTO_DISTRIBUTE=always`；说「别记路径」→ 当次 `REDACT=true` 并对本次内容统一脱敏；说「只留最近 5 个版本」→ 当次 `KEEP_VERSIONS=5`。
