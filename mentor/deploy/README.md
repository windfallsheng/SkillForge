# 谋定 · 云部署工程包（deploy/）

本目录是谋定的**云部署版完整工程**（认证外壳 + 页面 + 计算链），随 skill 一起发布。
版本戳见 `VERSION`（`deploy@X.Y.Z`），升级提示与部署档案由 skill 维护（见 SKILL.md「云部署」任务分支）。

## 目录结构

```
deploy/
├── VERSION               # 部署版版本戳（deploy@X.Y.Z）
├── serve.py              # 入口：认证外壳 + 页面服务 + AI 会话 API（python3 serve.py [端口]，默认 8511）
├── config.yaml           # 权威配置（网格/风控参数 + ai.models 模型清单）
├── requirements.txt      # 依赖（服务器 venv 安装）
├── favicon.png
├── core/                # 计算链（auth 鉴权 / refresh 数据拉取 / ai_review 审查附注…）
├── web/mentor.html       # 页面（与本地版单文件同源，服务端注入 mentor-role 触发 CLOUD 分支；mentor-id meta 为占位符）
├── assets/vendor/        # AI 渲染五件套 + KaTeX fonts（页面静态资源）
├── scripts/refresh.py    # 刷新链（拉行情/算信号，页面「刷新信号」异步调用）
├── presets/              # 方案预设（default/均衡成长/新手稳健/进取积极 + _builtin 存档；targets 仅为示例标的）
└── data/
    ├── holdings.example.csv  # 持仓示例（首次部署复制为 holdings.csv 即可回填）
    └── ip2region.xdb         # IP 归属地离线库（登录历史显示地区，缺失则降级不报错）
```

> **打包纪律（隐私硬门禁）**：本包只含代码与示例配置，绝不携带任何运行时数据与个人信息——`.auth/`（密码哈希/会话）、运行时 `data/`（持仓/信号/会话/行情 parquet）、`logs/`、`outputs/`、`.venv/`、`.env`、`web/.mentor-id`（实例 ID 由服务器首跑自动生成）一律不在包内；config.yaml/presets 的 targets 只有 510300/000300 示例标的。打包前请自查，任何人不得把带个人持仓/云信息/密钥的文件放回本目录。

## 首次部署（SSH 直传 + systemd）

1. 打包上传：`tar czf deploy.tar.gz deploy/` → `scp` 到服务器 → 解压到部署目录（如 `/opt/mentor/`）
2. 建虚拟环境：`python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
3. 写环境文件（**密码只经环境变量，不落明文进任何配置文件/unit 文件**）：`printf 'MENTOR_ADMIN_PASSWORD=<你的主密码>\n' > /opt/mentor/.env && chmod 600 /opt/mentor/.env`（有 API Key 时追加 `DEEPSEEK_API_KEY=<key>` 一行）
4. 配置模型（可选）：编辑 `config.yaml` 的 `ai.models`（顺序 = 自动降级顺序），API Key 只走环境变量（如 `DEEPSEEK_API_KEY`），绝不写进 config.yaml
5. 首次持仓（可选）：`cp data/holdings.example.csv data/holdings.csv` 后按需编辑
6. systemd 单元（示例；密码走 EnvironmentFile，改密只改 .env 不碰 unit）：

```ini
[Unit]
Description=Mentor deploy
After=network.target

[Service]
WorkingDirectory=/opt/mentor
EnvironmentFile=/opt/mentor/.env
ExecStart=/opt/mentor/.venv/bin/python serve.py 8511
Restart=always

[Install]
WantedBy=multi-user.target
```

7. `systemctl enable --now mentor` → 本机 `curl http://<host>:8511/api/health` 应返回 `{"ok": true, ...}` → 浏览器访问登录页完成设置

## 升级（代码覆盖，数据一概不动）

升级 = 用新版 `deploy/` 覆盖服务器代码目录，**以下目录/文件永不覆盖**：

- `data/`（持仓/信号/会话/市场数据）
- `.auth/`（主密码哈希/会话/登录历史）
- `config.yaml`（用户已改的参数与模型清单；若新版有新增配置键，AI 需合并而非覆盖）
- `.env`（主密码与 API Key，改密/升级都不动）

覆盖后 `systemctl restart mentor`，访问页面确认版本戳与功能正常。

## 修改主密码（定期轮换，防被盗）

密码存在 `.env`（chmod 600），改密 = 改文件 + 重启，不碰任何数据：

1. 备份旧值（可回滚）：`cp /opt/mentor/.env /opt/mentor/.env.bak-<时间戳>`
2. 替换密码行（有 API Key 行时只改密码行）：`sed -i 's/^MENTOR_ADMIN_PASSWORD=.*/MENTOR_ADMIN_PASSWORD=<新密码>/' /opt/mentor/.env && chmod 600 /opt/mentor/.env`
3. `systemctl restart mentor` → curl 健康检查 → 用新密码登录验证（旧密码应失效）

建议每 3 个月轮换一次（skill 会在部署档案里记密码设置时间，临近时提醒）。

## 安全约定

- 主密码只存 PBKDF2 哈希（`.auth/admin.hash`），`MENTOR_ADMIN_PASSWORD` 环境变量是最终权威；部署时密码经 `.env`（chmod 600）进 systemd EnvironmentFile，改密只改 .env
- 访客通行码 30 分钟有效、只读（数据 PUT 403）；admin 单槽、guest 多槽
- API Key 只从环境变量读取，`api/ai/models` 接口永不下发 Key
- `data/ai_chats/` 会话文件不进静态服务（白名单外 404）

## 消息分享（admin）

- AI 会话中任意消息点「分享」→ 生成 `https://<host>/share/<id>` 匿名只读链接（仅该条消息快照，任何人无需登录可看）
- 快照存 `outputs/share/<id>.json`（运行时产物，随数据目录不覆盖/不打包）；管理页「分享链接」区可查看清单并一键撤销（撤销即删，链接立即 404）
- 正文以服务端会话存档为准；分享页独立渲染（无外部资源依赖、noindex），仅 admin 可创建/撤销，访客只读无此权限
