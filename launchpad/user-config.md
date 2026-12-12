# ⚙️ 星港发射台用户配置（升级技能时本文件不会被覆盖，你的修改永久保留）

> 官方随升级发布的新配置会另存为 `user-config.upstream.md` 供对照，不会动你的这份。
> 本文件头部 yaml 块为机器读取字段（CONFIG_VERSION 是配置版本钥匙，请勿删除）；
> 下方「📝 自定义说明」节是**升级保护区**——迁移只动 yaml 块字段，此节原样保留一字不碰。

```yaml
LAUNCH: none
CONFIG_VERSION: 2
PORT: 8765              # 星港发射台端口（占用自动顺延）
HOST: 127.0.0.1         # 仅本机；局域网共享改 0.0.0.0（建议配合 DOCK_TOKEN）
AUTO_OPEN: true         # 起服务后自动打开浏览器（false 则 AI 手动开）
PAGES_DIR: ~/forge-pages  # 收藏架目录：macOS/Linux 写 ~/forge-pages（$HOME 亦可），Windows 写 %USERPROFILE%\forge-pages（~ 亦可）；绝对路径均可；改完重跑 --init-local 生效
SERVER_DIR: ~/starport  # 服务代码落盘目录（锦囊式）：安装器把 launchpad.py 与 launchpad.local.json 落盘到这里，桌面启动器从这启动（技能包只是默认模板——你改过的服务代码升级不覆盖、没改过则模板升级自动同步）；留空 = 默认 ~/starport；Windows 写 %USERPROFILE%\starport 亦可；macOS 改路径后桌面启动器自动跟随（新目录缺 launchpad.py 时自动复制），Windows 改后重跑安装器
HTML_DIR: ~/starport/launch.html  # 页面文件落盘目录（锦囊式）：默认落盘到用户目录，目录不存在时自动创建并从技能包复制页面（升级技能包不覆盖，页面归你所有，随便改）；留空 = 用技能包自带页面；Windows 写 %USERPROFILE%\starport\launch.html 亦可。页面与 API 解耦，技能台/产物架/收藏架/自定义目录等多前端托管能力不变；AI 启动时以 LAUNCHPAD_HTML 环境变量传给服务，桌面启动器每次启动自动读取本配置
```

## 📝 自定义说明

（此节留给你写任何备注——启动器位置、常用目录清单、局域网令牌提示等；升级技能时此节原样保留。）

> 提示：令牌不写在本文件——启动服务时设环境变量 `DOCK_TOKEN=<令牌>`（桌面启动器文件内 `export DOCK_TOKEN=…` 固化最省事），与船坞/谋定共用同一令牌。
