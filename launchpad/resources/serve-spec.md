# 星港发射台 · 服务规格（serve-spec）

launchpad.py 的完整行为契约。本文件是服务实现的真相源；AI 维护服务时先读本文件。

## 启动方式

```bash
python3 launchpad.py [PORT] [HOST] [--open] [--init-local]
```

| 参数 | 默认 | 说明 |
|:---|:---|:---|
| PORT | 8765 | 占用自动顺延 +1 至 +19 |
| HOST | 127.0.0.1 | 局域网共享传 0.0.0.0 |
| --open | 无 | 起服务 0.4s 后自动开浏览器 |
| --init-local | 无 | 探测技能部署目录并生成 launchpad.local.json（安装器调用） |

零 pip 依赖：仅 Python 标准库，要求 Python 3.8+（Path.unlink missing_ok 等特性）；main() 入口内置版本门禁，版本过低直接报出升级指引退出（macOS `xcode-select --install` / Windows python.org），不让用户面对莫名语法错误。鉴权：环境变量 `DOCK_TOKEN`（空 = 不鉴权；设了 = 与船坞/谋定共用令牌）。

## 运行时状态文件（星港发射台优先检测协议第一探测点）

服务启动成功后写 `<pages_dir>/.lp-running.json`：`{"instances": [{port, host, pid, skill_dir, started_at}]}`——多份星港发射台共存时各写一条（端口顺延各占各的），`skill_dir` 标记归属（桌面图标 launcher 只认自己目录的实例，不串台）；写入时顺带清理死进程残留条目。正常退出（Ctrl+C）/ SIGTERM / SIGHUP（关终端窗口）/ 页面「⏻ 停止」（/api/shutdown）时只清自己 pid 的条目，其他实例条目保留、数组空则删文件；兼容旧版单对象格式（读时按单条目处理）。其他技能「打开页面」时的标准检测协议：

1. 读状态文件 → 存在且 `http://127.0.0.1:<port>/api/services` 返回 200 → 星港发射台在运行 → 从返回 JSON 找目标技能 entry 直接 open；
2. 状态文件缺失/端口不通 → 探测星港发射台是否已安装（存在 launchpad/SKILL.md）→ 已装则 `python3 launchpad.py --open` 起之（/api/services 实时扫描，技能已部署即自动列出）→ open 目标 entry；
3. 未安装 → 各技能原有降级路径（自己起服务），收尾轻提示一次「说『装星港发射台』即可统一入口」。

## 技能清单与目录解析

三类技能源（顺序：launchpad.local.json 固化 → 内置候选路径探测 → 缺失）：

| 类型 | 技能 | 命中条件 | 挂载 |
|:---|:---|:---|:---|
| 静态类 STATIC | pouch 锦囊 | 目录下存在 prompt-pouch.html | `/static/pouch/` |
| 委派类 DELEGATES | dock 船坞（默认端口 8777）、mentor 谋定（8933） | 目录下存在 scripts/serve.py | 子进程拉起，不走挂载 |
| 产物类 ARTIFACTS | articles / reports / slides | 目录存在（扫描 html） | `/artifact/<key>/` |

配置结构 `launchpad.local.json`：

```json
{
  "version": 1,
  "skills": { "pouch": "/abs/path", "dock": "/abs/path", "mentor": "/abs/path", "articles": "/abs/path" },
  "pages_dir": "~/forge-pages",
  "extra_dirs": ["/abs/custom-dir"]
}
```

收藏架 `pages_dir` 挂载 `/pages/`；自定义目录按序挂载 `/external-1/`、`/external-2/`…（目录缺失自动跳过，编号随序）。html 扫描为**递归**：目录 + 多级子目录（限 4 级），跳过噪声目录（node_modules/.git/backup/隐藏目录等）——用户把整个前端工程目录（html + css/js/图片资源）托管进来即可，相对路径资源正常加载。每个**自定义目录**条目带 `entry` 入口页：用户配置（ext_entry）优先 → 默认根 index.html/index.htm → 无则空（前端回退列表第一个）；另带 `display` 显示名（绝对路径主目录前缀缩写为 `~`，页面展示用，完整路径留 title）。

## HTTP 端点

| 方法 | 路径 | 说明 |
|:---|:---|:---|
| GET | `/` `/launch.html` | 发射台首页（resources/launch.html）；旧名 `/dashboard.html` 301 兼容 |
| GET | `/api/services` | 服务清单 JSON（实时扫描，目录变化即时反映）：`extra_dirs` 条目带 `entry`（入口页，未配置时默认 index.html）、递归扫描的 `pages` 与 `display` 显示名（主目录前缀 `~` 缩写） |
| GET/POST | `/login` | 鉴权登录：GET 带 `?token=` 302 跳 launch.html；POST JSON `{token}` 返回 ok；均 Set-Cookie `dock_auth=<TOKEN>` |
| POST | `/api/start/<key>` | 拉起委派服务：探测空闲端口（默认端口起 +20 内）→ 子进程 `python serve.py <dir> <port> 127.0.0.1` → 就绪探测（TCP 连接，最多 5s）→ 返回 `{ok, url}`；失败返回 500 + `{ok:false, error}`（@1.3.63 由 404 改 500，语义对齐「启动失败」）。日志显示端口冲突（`Address already in use` / `Errno 48/98`）时自动换下一个端口重试，最多 3 次；仍失败则附日志尾部返回 |
| POST | `/api/stop/<key>` | 停止委派子进程（terminate）；同时清除该 key 的失败记录 |
| GET | `/api/logs?key=<key>&tail=<N>` | 读委派服务日志：key 须在委派清单内（否则 404），`tail` 默认 40、夹在 1..200 → `{ok, key, path, log, archives}`（archives 为该 key 的归档日志，最近 5 份，按 mtime 倒序） |
| GET | `/api/backup-all` | 全量备份打包下载：配置 + 全部托管目录（技能 data/**、自定义目录）打成 zip（多目录整体迁移用）；文件数超 4000 时截断并附 `_INCOMPLETE_BACKUP.txt` + 响应头 `X-Truncated: 1`（@1.3.63 不再静默截断） |
| GET | `/api/delegate-log/<key>` | 兼容接口（页面「日志」按钮在用）：返回该委派/自定义卡片的 `{ok, key, log(尾部 64KB 全文), running}`；新代码与 AI 排障优先用 `/api/logs`（带行数控制与归档清单） |
| GET | `/api/card-browsers` | 卡片级浏览器映射 `{mapping: {卡片key: 浏览器id}}`（页面渲染卡片徽标用） |
| GET | `/api/recommended` | 推荐未安装的技能清单（页面「推荐安装」区数据源） |
| GET | `/api/page-upgrade` | 页面升级检测（@1.3.67）：落盘页面 vs 技能包模板 → `{current, latest, modified, upgradable, changes, prompt, skipped}`。`upgradable` = 有新版可升；`modified` = 用户改过页面（检测时对未改过的旧版静默自愈同步）；`changes` 汇总 `PAGE_CHANGELOG` 里 `current+1..latest` 的变更要点；`skipped` = 该版本被「不再提示」记住 |
| POST | `/api/page-upgrade` | 按确认升级页面（横幅「立即升级」/ 启动器弹框选「立即升级」）：旧页自动备份 `.bak-<时间戳>` → 以技能包 `resources/launch.html` 覆盖落盘页面 → `{ok, current}` |
| POST | `/api/recent-del` | 最近打开移除：`{url}` 删单条 / `{all:true}` 清空 |
| GET | `/screenshot/<file>` | 技能截图静态服务：优先 `<部署目录>/docs/images/`，回退技能包目录 |
| GET | `/api/open-pages` | 系统文件管理器打开收藏架目录（macOS `open` / Windows `explorer` / Linux `xdg-open`） |
| POST | `/api/dirs` | 添加自定义目录 `{path}`：校验存在且为目录 → 去重（已存在返回 409）→ 写 extra_dirs |
| POST | `/api/dirs/remove` | 移除自定义目录 `{path}`（只取消收录，不删目录） |
| POST | `/api/pages-dir` | 更换收藏架托管目录 `{path}`：校验存在且为目录 → 写 pages_dir → 运行时状态文件迁移（先清旧位置、再写新位置，保持检测协议不断） |
| POST | `/api/pages-put` | 收藏架拖放上架 `{name, content}`：文件名合法校验（拒绝路径分隔符/`.` 开头、仅 .html/.htm）→ 单文件 ≤8MB → 写 pages_dir（目录自动创建）→ 返回 `{ok, existed}`（existed 表示是否同名覆盖） |
| POST | `/api/ext-entry` | 自定义目录入口页配置 `{path, entry}`：path 需已在 extra_dirs；entry 为该目录内相对路径（可带子目录，拒绝 `/`/`..` 开头与穿越）→  校验文件存在 → 写 local.json `ext_entry`；空 entry = 清除配置恢复自动默认 |
| GET | `/api/browsers` | 浏览器清单 `{available:[{id,name}], order:[ids]}`：available 为探测表实时检测到的已装浏览器；order 为用户在页面配置的打开优先级（local.json `browsers` 字段，未配置时默认返回探测表全部已装浏览器即 Chrome 打头，页面可直接排序；打开兜底仍按探测表顺序） |
| POST | `/api/browsers` | 保存打开顺序 `{order:[ids]}`（需为字符串数组）→ 写 local.json `browsers` |
| POST | `/api/open-url` | 按优先级打开 `{url}`：仅接受相对路径（拼 127.0.0.1:当前端口）或 127.0.0.1/localhost 绝对地址，其余 400 拒绝 → 逐个尝试 `open -a < 浏览器>`（macOS）/ 浏览器 exe（Windows）/ 命令（Linux），全失败回退系统默认浏览器。响应 `{ok: bool, url, error}`：ok=true 已打开；ok=false 表示这台机器没有可用浏览器，前端把 `url` 复制到剪贴板并提示用户手动粘贴（不再懒装 Playwright 内核） |
| POST | `/api/items` | 添加自定义实例 `{base, dir, name?, desc?}`：base 需为内置模板 key（pouch/dock/mentor/articles/reports/slides）、dir 必填且为目录（已被其他卡片/收藏架/自定义目录占用 → 409，一个目录只能对应一张卡片）、name ≤30 字、desc ≤80 字（留空用模板默认描述）→ key 服务端生成 `<base>-N` 递增防撞（唯一 ID）→ 写 local.json `custom`；写回后立即生效（挂载路由每请求动态读配置，无需重启服务） |
| POST | `/api/items/dir` | 改目录 `{key, path}`：内置 key → 写 skills 固化；custom key → 改 custom[].dir；均校验目录存在且不被他人占用（409，排除自身） |
| POST | `/api/items/name` | 改名 `{key, name}`：key 是唯一 ID 不变，name 只是展示用——内置 key 写 local.json `names` 覆盖；custom key 改 custom[].name；name 为空恢复默认名 |
| POST | `/api/items/remove` | 移除 `{key}`：内置 key → 写 hidden（软删除，可恢复）；custom key → 从 custom 真删 |
| POST | `/api/items/restore` | 清空 hidden，恢复全部移除的默认项 |
| POST | `/api/order` | 卡片手动排序 `{group: skills|artifacts, order: [key…]}` → 写 local.json `order` 字段（只保留当前存在的 key，group 非法 400） |
| GET | `/api/backup` | 配置备份导出：`{format: "starport-config", version: 1, exported_at, config: <local.json 快照>}`，Content-Disposition 附件下载（多实例/换机器迁移用） |
| POST | `/api/backup/restore` | 配置恢复：接受导出快照（`{config:{…}}`）或裸配置对象，或 `{name}` 指定 `backup/` 内已有备份文件名（仅允许 `launchpad.local.json.*` 无路径分隔，不存在 404）；结构校验（skills/names 对象、extra_dirs/browsers/custom/hidden 数组、pages_dir 字符串，非法 400）→ 覆盖写回（写前自动备份当前配置，同 `_save_local`）；pages_dir 变化时状态文件迁移（先清旧位置、再写新位置，保持检测协议不断） |
| POST | `/api/backup/now` | @88 手动立即备份：当前 `launchpad.local.json` 存档到 `backup/`（@91 滚动留最近 10 份，时间戳毫秒 3 位防同秒覆盖，与写回自动备份同池）→ `{ok, name, count}`（无配置文件时 name 空） |
| GET | `/api/backup/list` | @88 备份清单：`backup/` 下 `launchpad.local.json.*` 按时间倒序 → `{ok, list:[{name, time, size, summary, current}]}`（time 取自文件名时间戳（@91 毫秒后缀剥离）；summary 含技能/自定义实例/自定义目录数；@91 最新一份 current=true，前端「当前备份」组） |
| POST | `/api/shutdown` | 一键停止（.app 无终端窗口的停止方式）：0.6s 后停靠全部委派进程 → 清理状态文件 → 进程退出（供页面「⏻ 停止」调用） |
| GET | `/static/<key>/<rel>` | 静态类技能文件（防目录穿越） |
| GET | `/artifact/<key>/<rel>` `/pages/<rel>` `/external-N/<rel>` | 产物目录 / 收藏架 / 自定义目录文件 |
| PUT | 上述挂载下 `data/*.json` | 写回：JSON 校验 → 写前备份 `backup/<name>.<ts>`（@91 毫秒 3 位后缀）→ 滚动留 10 份（@1.3.63 排序改文件名时间戳——copy2 保留 mtime，st_mtime 排序会错乱）→ 原子写 |

## 鉴权规则

- 未设 DOCK_TOKEN：全放行。
- 设了：cookie `dock_auth=<TOKEN>`（解析后**全等**比较）/ header `X-Dock-Token` / query `?token=` 三通道任一匹配即放行；否则 401。
- `/login` 端点本身免鉴权（token 校验在端点内）。
- 委派服务（船坞/谋定）的鉴权独立：子进程继承环境变量 DOCK_TOKEN，令牌一致；发射台页面通过 login_hint（`/login?token=<TOKEN>`）引导用户在各委派服务登录一次。

## 写入请求守卫（防跨站驱动 / DNS rebinding）

`POST` 与 `PUT` 在鉴权之前先过守卫，任一不符直接拒绝：

| 检查 | 规则 | 不通过 |
|:---|:---|:---|
| Content-Type | 必须是 `application/json`（`/login` 例外） | 400 |
| Host 主机名 | 必须 ∈ `127.0.0.1` / `localhost` / `::1` / 本机局域网 IP | 403 |
| Origin 主机名（若带） | 同上集合 | 403 |

本机局域网 IP 由 `_lan_ip()` 提供并缓存 60 秒——`HOST=0.0.0.0` 的局域网用法不受影响；以外部域名访问（DNS rebinding）一律 403。

## 缓存与版本

- 静态文件按 `st_mtime_ns + st_size` 生成弱 `ETag` 并回 `Last-Modified`，命中 `If-None-Match` 返回 `304`（`Cache-Control: no-cache` 保留：文件变即换新）。
- 目录扫描（`_scan_html` / 产物扫描）带 2 秒 TTL 缓存，避免一次页面加载触发数十次遍历。
- `/api/services` 额外返回 `server_version`（服务代码版本）、`code_fp`（服务代码指纹，sha256 前 8 位——`server_version` 手写易漏 bump，升级后看它确认部署目录代码是否真的更新，@1.3.63）与 `page_stamp`（当前页面 `sf-template` 版本戳），每条委派另带 `failed_at`（失败时间戳或 null）与 `last_error`（失败原因，无则空串）——排障先看这四个字段。

## 委派声明（service.json，加技能不改代码）

委派技能在自己根目录放一份 `service.json`，星港启动/请求时扫描全部助手技能目录（`~/.trae-cn/skills`、`~/.qoder-cn/skills` 等）与 `DEPLOY_DIR.parent` 下每个子目录读取它：

```json
{"key": "dock", "name": "船坞 · 个人工作台", "script": "scripts/serve.py",
 "port": 8777, "entry": "dock.html", "desc": "多工作台标签页 + 模块市场 + 数据备份", "icon": "⚓"}
```

- 校验：`key` 匹配 `[a-z0-9_-]{1,32}`、`port` 为 1..65535、`script` 是该技能目录内真实存在的文件；不合法的声明被忽略（不报错、不噪音）
- 优先级：`service.json` 覆盖内置默认；没有声明的技能仍按内置列表工作（向后兼容）
- 扫描结果带 2 秒 TTL 缓存；新增/删除技能目录后最多 2 秒生效
- 好处：接入一个新委派技能 = 放一个 `service.json` + 一个 `serve.py`，不用改星港源码

## 单实例保护

启动时先读运行时状态文件，对每个候选实例请求 `http://127.0.0.1:<port>/api/services`（0.8s 超时），若其 `pages_dir` 与当前配置相同 → 判定「同源实例已在跑」：

- 打印已有实例地址并退出 0（带 `--open` 时顺便打开它），避免两个实例各拉一套委派进程、同时写同一份数据
- 不同 `pages_dir` 的实例互不影响（多套配置并存属正常用法）
- 需要强制再开一个：加 `--force` 或设 `LP_ALLOW_MULTI=1`

## 委派进程生命周期

- 发射台页面点击启动 → 子进程（stdout/stderr 落 `logs/<key>.log`，每次启动前归档旧日志、只留最近 5 份）→ 星港退出（Ctrl+C / 页面「⏻ 停止」）→ terminate 全部子进程后停靠。
- 就绪探测失败（进程早退/端口不通）→ 清理进程记录，返回启动失败原因（附日志尾部 400 字）。
- 失败状态持久化在 `.lp-failed.json`：星港重启后 `/api/services` 仍带 `failed_at` 与 `last_error`，不会退化成「未启动」；该 key 再次启动成功后自动清除。
- 委派服务端口由星港探测分配（默认端口被占则顺延），探测到日志里的端口冲突会换端口重试（最多 3 次）。

## 数据纪律

- 星港发射台是入口不是容器：不复制、不搬家各技能数据；PUT 写回只发生在挂载目录自身的 `data/*.json`。
- 写回前备份：`<挂载根>/backup/<文件名>.<YYYYMMDD-HHMMSS-毫秒>`（@91 毫秒后缀防同秒覆盖），同名滚动只留最近 10 份（@91 3→10）。
- 配置写回同样自动备份：`_save_local` 每次覆盖 `launchpad.local.json` 前（改卡片/目录/浏览器顺序/导入恢复等）自动备份旧配置到 `<skill目录>/backup/`，同名滚动留最近 10 份（@91 3→10，单份几 KB，10 份≈一周回滚窗口；同锦囊数据处理机制）；页面菜单「💾 立即备份」调 `/api/backup/now` 手动存档进同一备份池。
- 防穿越：所有挂载读取与写回均 resolve 后校验根目录前缀。
