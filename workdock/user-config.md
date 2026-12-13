LAUNCH: skill
CONFIG_VERSION: 2

# 船坞（workdock）· 用户配置

> 本文件是升级保护区：升级技能时不会被覆盖，你的修改永久保留。
> 改下面「基础配置」里的字段即可；「📝 自定义说明」节永远原样保留。

## 基础配置

- **DIR**：工作台落盘根目录（dock.html 与 data/ 生成在这里）。默认 `~/dock`。
- **PORT**：本地 HTTP 服务端口。默认 `8777`（占用则顺延 8778/8779）。
- **THEME**：默认主题。取值 `light / biz / ocean / mint / paper / nordic / coral / morandi / tech / classicblue / mono / jade / violet / rose / midnight / warm / night / ink / contrast`（浅色护眼 / 浅色商务 / 海蓝清亮 / 墨绿办公 / 暖纸阅读 / 北欧原木 / 珊瑚橙 / 莫兰迪灰 / 深蓝科技 / 经典蓝 / IDEA 黑亮 / 翡翠绿 / 霓虹紫 / 玫瑰金 / 午夜金 / 暖橙夜读 / 深色专注 / 减蓝光夜读 / 高对比无障碍），默认 `light`。
- **LOGO**：顶栏 Logo 方案。取值 `default / none / <自定义 SVG 路径>`，默认 `default`（小船靠岸动画）。① `default`：顶栏左侧显示「小船靠岸」动画（8s 循环，从远处波浪划向船坞）；② `none`：完全移除 Logo，只留文字「Dock 工作台」；③ `<自定义 SVG 路径>`：用户想用别的 Logo 时指一个本地 SVG 文件路径（如 `~/my-logo.svg`），壳页面启动时读取并内联到顶栏（要求 SVG 用 currentColor 跟随主题）。用户说「换个 Logo / 去掉 Logo / 我要自己的 Logo」时改本字段。

## 📝 自定义说明

（写在这里的内容升级时原样保留，永不覆盖）
