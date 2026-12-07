# prompt-pouch（锦囊 · 提示词管理台）· 设计文档

> 妙计入囊、随取随用：纯 HTML 本地提示词管理台，页面与数据严格分离、双笔协作。本技能实现入口为 [SKILL.md](../prompt-pouch/SKILL.md) 的「执行流程」，样式真相源为 [resources/reference.html](../prompt-pouch/resources/reference.html)。

## 1. 定位

生成并维护一个本地 HTML 提示词管理页面（锦囊管理台）：分组侧栏 + 搜索 + 卡片网格 + 四种排序 + 标签交互 + 导入导出 + 使用统计 + 收藏 + {变量} 插值填充 + 一键复制 + 详情弹窗。数据存 `<DIR>/<DATA_DIR>/prompts.json`（DATA_DIR 可配），页面与数据严格分离，双笔协作——页面经授权目录直写，AI 代笔维护。

## 2. 设计理念

1. **页面与数据严格分离**：HTML 不内嵌用户数据——一切用户数据只进 prompts.json；HTML 内置只读示例种子（DEFAULT_POUCH 五组 15 条）仅当数据读不到时兜底展示；样式升级只改 reference.html 后重新复制，数据不受影响
2. **双笔协作**：页面（授权目录时）与 AI 都可写 prompts.json；AI 落盘前必须重读最新文件再合并写回——严禁基于会话早期读入的旧内容覆盖写回
3. **先查后用（取用纪律）**：日常任务（写日报/周报/复盘/邮件等）动手前先查锦囊匹配模板，有则套用执行、无则完成后轻问是否入囊
4. **全时机版本自检**：每次调用先静默比对页面版本戳与 reference.html 当前版（读两行 meta、零网络、不碰数据），结果只影响提示不影响执行，按场景分级提示（打开主动问/维护取用一句轻提示）
5. **交付前自检硬门禁**：json 机器校验（schema 自查）+ Playwright 零报错 + 卡片数断言等于 prompts.json 条数

## 3. 架构

```
prompt-pouch/
├── SKILL.md              # 薄入口（四类任务 + 默认示例数据五组）
├── user-config.md        # 用户配置（DIR/PORT/DATA_DIR/BACKUP_DIR/INIT_DATA/CONFIRM/THEME，CONFIG_VERSION: 4）
└── resources/
    ├── reference.html    # 样式真相源（五主题 + 四层科技氛围）
    ├── data-format.md    # schema/id 雪花规则/createdAt/updatedAt/排序落盘/插值语法
    └── usage-guide.md    # 咨询应答原样输出源
```

**产物契约**：`<DIR>/prompt-pouch.html`（原样复制 reference.html，仅改 data-theme 与 pouch-id 两处）+ `<DIR>/<DATA_DIR>/prompts.json`（默认 data/，v4 语义正名）+ `<DIR>/<BACKUP_DIR>/`（默认 backup/，滚动双备份）；pouch-id 为 UUID v4（查重），换 ID = IndexedDB 数据失联；`<meta name="sf-template" content="prompt-pouch@17">`。

**五套主题**：gold 暖棕金（默认）/ tech 深蓝科技 / mono IDEA 黑亮 / light IDEA 白亮 / mint 薄荷绿；四层科技氛围（网格/星点/扫描线/光带）与日报/周报/年报同源、卡片带细纹。

## 4. 工作流

0 读配置 → 0.1 版本自检（静默前置，全时机）→ 0.5 意图识别（明确入囊/模糊意图确认/取用意图）→ 1 初始化（目录确认 + 复制 reference.html + 生成 prompts.json 示例五组）→ 2 维护（读写 prompts.json，写回前备份 + 重读合并 + 落盘确认）→ 2.5 自检（json 机器校验 + 页面零报错验证）→ 3 取用（先查后用，候选清单 + 插值填充）→ 4 打开（起服务 + 版本旧询问升级）→ 5 结构规则 → 6 批量整理入囊（两段确认）→ 7 使用咨询。

## 5. 关键文件与真相源

| 文件 | 角色 | 升级策略 |
|:---|:---|:---|
| `resources/reference.html` | 样式真相源（五主题 + 组件令牌纪律） | 随升级更新，与 CHANGELOG 对齐 |
| `resources/data-format.md` | schema 与 id 规范真相源 | 随升级更新 |
| `<DIR>/<DATA_DIR>/prompts.json` | 用户数据真相源 | 绝不覆盖，写回前备份 |
| `user-config.md` | 用户配置唯一落点 | 永不覆盖 |

## 6. 升级保护

- **CONFIG_VERSION=4**：v3→v4 特例——用户配置 DATA_DIR: cache（v3 旧默认）→ 目录改名 cache→data 并同步配置值；用户显式自定义过的目录尊重其选择
- **产物回炉**：sf-template@17，浅升级（替换 style+脚本）/深升级（reference.html 重建），**必须沿用原页 pouch-id**（换 ID = IndexedDB 用户数据失联）；prompts.json 数据文件一概不动
- **写回前备份**：破坏性操作必做 `.bak-时间戳`，滚动上限只留最近 3 份；恢复前再备份当前版（双保险）
- **报修流程**：立标准 → 分诊（数据问题修 json / 页面问题对照 reference）→ 修复 → 自证 → 汇报
- **主题令牌纪律**：组件样式一律引用 CSS 变量，禁止硬编码暖棕金色值

## 7. 后续路线

- 多锦囊实例管理（当前单实例，pouch-id 机制已支持多实例隔离）
- 模板分享社区（prompts.json 导出即分享格式）
- 使用统计智能推荐（按使用频率与场景自动推荐模板）
