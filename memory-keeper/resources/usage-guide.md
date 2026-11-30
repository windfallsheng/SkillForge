# 记忆保管（memory-keeper）使用指南（v1）

记忆保管（memory-keeper）帮你把「该长期记住的东西」从对话里沉淀到本地 Markdown 文件，纯脚本、零 LLM 依赖。

## 能干什么

- **记住**：你说「记住：我偏好长期价值投资」→ 写入 MEMORY.md（active）。
- **回忆**：每轮自动注入 active 条目到上下文。
- **淘汰**：条目太多时，自动把低优先级、久未引用的降级为 archived（不删）。
- **轨迹**：每轮追加一条 episode，记录你在做什么。

## 三个文件

| 文件 | 装什么 |
|:---|:---|
| MEMORY.md | 所有记忆条目（按节：关键约束 / 偏好 / 事实） |
| episodes.md | 会话轨迹，每轮一条 |
| hot-changelog.md | MEMORY.md 的变更记录 |

## 四种状态

```
active（生效，注入） → archived（淘汰，保留）
       ↘ superseded（被取代，保留）
pending（候选，未确认，不注入）
```

只注入 active，其余保留不删。

## 常用命令

```
# 读 active（+ 刷新引用时间）
python3 scripts/mem.py read --touch

# 记住一条
python3 scripts/mem.py write --section 偏好 --text "偏好长期价值投资" --priority 4

# 淘汰（超出阈值时）
python3 scripts/mem.py evict

# 追加轨迹
python3 scripts/mem.py episode --text "调整了投资策略"
```

## 常见问法

- 「记住我的偏好：…」→ write
- 「打开记忆 / 看记忆」→ `read --all` 查看全部
- 「这条过时了 / 不用记了」→ `write --section <节> --text "原文" --status archived`（只降级不删）
