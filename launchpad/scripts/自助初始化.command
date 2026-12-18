#!/bin/bash
# ────────────────────────────────────────────────────────────
# 星港发射台 · 自助初始化（macOS）
# 作用：弹原生输入框，让用户自己填服务目录/收藏架目录，
#       然后自动修改 user-config.md + 跑安装器
# 用法：双击本文件
# ────────────────────────────────────────────────────────────
set -e

LP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
CONFIG="$LP_DIR/user-config.md"

echo "══ 星港发射台 · 自助初始化 ══"
echo ""

# 读取当前配置
CUR_SERVER=$(grep -m1 '^SERVER_DIR:' "$CONFIG" | sed -E 's/^SERVER_DIR:[[:space:]]*//' | sed 's/[[:space:]]*#.*$//' | tr -d \' | tr -d \" | xargs)
CUR_PAGES=$(grep -m1 '^PAGES_DIR:' "$CONFIG" | sed -E 's/^PAGES_DIR:[[:space:]]*//' | sed 's/[[:space:]]*#.*$//' | tr -d \' | tr -d \" | xargs)
CUR_HTML=$(grep -m1 '^HTML_DIR:' "$CONFIG" | sed -E 's/^HTML_DIR:[[:space:]]*//' | sed 's/[[:space:]]*#.*$//' | tr -d \' | tr -d \" | xargs)

[ -z "$CUR_SERVER" ] && CUR_SERVER="~/starport"
[ -z "$CUR_PAGES" ] && CUR_PAGES="~/forge-pages"
[ -z "$CUR_HTML" ] && CUR_HTML="$CUR_SERVER/launch.html"

# 弹窗：服务目录
NEW_SERVER=$(osascript <<OSA
tell application "System Events"
  activate
  set serverDir to text returned of (display dialog "星港服务代码落盘目录（launchpad.py / 配置文件放这里）：" default answer "$CUR_SERVER" buttons {"取消", "下一步"} default button "下一步" with icon note)
  return serverDir
end tell
OSA
) || { echo "已取消"; exit 0; }

# 弹窗：收藏架目录
NEW_PAGES=$(osascript <<OSA
tell application "System Events"
  activate
  set pagesDir to text returned of (display dialog "收藏架目录（把任意 HTML 丢进去统一打开）：" default answer "$CUR_PAGES" buttons {"上一步", "下一步", "取消"} default button "下一步" with icon note)
  return pagesDir
end tell
OSA
) || { echo "已取消"; exit 0; }

# 弹栈：页面文件目录（默认跟随服务目录）
DEFAULT_HTML="$NEW_SERVER/launch.html"
NEW_HTML=$(osascript <<OSA
tell application "System Events"
  activate
  set htmlDir to text returned of (display dialog "星港页面文件位置（launch.html，可改可不改）：" default answer "$DEFAULT_HTML" buttons {"上一步", "完成", "取消"} default button "完成" with icon note)
  return htmlDir
end tell
OSA
) || { echo "已取消"; exit 0; }

echo ""
echo "══ 确认配置 ══"
echo "  服务目录: $NEW_SERVER"
echo "  收藏架:   $NEW_PAGES"
echo "  页面文件: $NEW_HTML"
echo ""

# 写入 user-config.md（只替换 yaml 块里的 SERVER_DIR/PAGES_DIR/HTML_DIR 行）
# @1.3.65 写前备份 + 滚动只留最近 3 份（密集重装不堆积），与安装器一致
cp "$CONFIG" "$CONFIG.bak-$(date +%Y%m%d-%H%M%S)-$$"
ls -1 "$CONFIG.bak-"* 2>/dev/null | sort -r | tail -n +4 | xargs -I{} rm -f "{}"
sed -i '' -E "s|^SERVER_DIR:.*|SERVER_DIR: $NEW_SERVER  # 服务代码落盘目录（自助初始化）|" "$CONFIG"
sed -i '' -E "s|^PAGES_DIR:.*|PAGES_DIR: $NEW_PAGES  # 收藏架目录（自助初始化）|" "$CONFIG"
sed -i '' -E "s|^HTML_DIR:.*|HTML_DIR: $NEW_HTML  # 页面文件落盘目录（自助初始化）|" "$CONFIG"

echo "✅ 已更新 $CONFIG"
echo ""

# 跑安装器（@1.3.65 --yes：目录刚填过并已写进 user-config，安装器跟随已配置值、不再重复弹三次框）
exec "$LP_DIR/scripts/install.command" --yes
