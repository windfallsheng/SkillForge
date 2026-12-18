#!/bin/bash
# ────────────────────────────────────────────────────────────
# 星港发射台 · macOS 一键安装器
# 作用：探测技能部署目录 → 生成 launchpad.local.json →
#       创建收藏架 ~/forge-pages → 生成桌面「星港发射台.app」（火箭图标）
# 用法：双击本文件（首次可能需右键 → 打开）
# ────────────────────────────────────────────────────────────
set -e

LP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
echo "══ 星港发射台安装器 ══"
echo "星港发射台目录: $LP_DIR"

# 0. Python 3 检测（星港要求 Python 3.8 及以上；服务端仅 Python 实现，无 Node 版本）
#    不只检测「有没有」，还检测「版本够不够」——macOS 自带 /usr/bin/python3 是 3.9 通常够用，
#    但老系统或精简环境可能是 3.7，必须拦下并给出引导（避免静默崩）。
PY_OK=""
for py in python3 /Library/Frameworks/Python.framework/Versions/*/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  if command -v "$py" >/dev/null 2>&1 || [ -x "$py" ]; then
    ver=$("$py" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || echo "0.0")
    major=${ver%%.*}; minor=${ver##*.}
    if [ "$major" -ge 3 ] && [ "$minor" -ge 8 ]; then
      PY_OK="$py"
      break
    fi
  fi
done
if [ -z "$PY_OK" ]; then
  MSG="星港需要 Python 3.8 及以上才能运行（纯标准库零依赖）。\n\n你的 Mac 上没找到合适版本。\n\n任选一种安装方式：\n  ① 终端运行：xcode-select --install（Apple 官方，含 Python 3）\n  ② 打开 python.org 下载 macOS 安装包\n\n装好后重新双击本安装器即可。"
  echo ""; echo "$MSG"; echo ""
  # 弹窗（双击 .command 时用户看不到终端输出，必须弹窗）
  osascript -e "display dialog \"$(echo -e "$MSG" | sed 's/"/\\"/g')\" buttons {\"知道了\"} default button \"知道了\" with icon caution" >/dev/null 2>&1 || true
  # 同时打开 python.org 方便用户
  open "https://www.python.org/downloads/macos/" >/dev/null 2>&1 || true
  read -p "按回车键退出…" _
  exit 1
fi
echo "Python 检测: $PY_OK ($("$PY_OK" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 2>/dev/null))"

# ── 首次安装自动弹框引导 ──
# 检测：user-config.md 里的 SERVER_DIR 是不是默认值（~/starport），且部署目录里还没有 launchpad.py
# 是 → 首次安装，弹框让用户选目录；否 → 已配置过，直接用配置落盘
SERVER_LINE=$(grep -m1 '^SERVER_DIR:' "$LP_DIR/user-config.md" 2>/dev/null || true)
SERVER_VAL=$(printf '%s' "$SERVER_LINE" | sed -E 's/^SERVER_DIR:[[:space:]]*//' | sed 's/[[:space:]]*#.*$//' | tr -d \' | tr -d \" | xargs)
SERVER_EXP_NOW=$(printf '%s' "$SERVER_VAL" | sed "s|^~/|$HOME/|")
[ -n "$SERVER_EXP_NOW" ] || SERVER_EXP_NOW="$HOME/starport"

# 判断是否首次安装：部署目录里没有 launchpad.py（还没落过盘）
# @1.3.65 支持 --yes（自助初始化.command 已引导填过目录时，跳过三弹框直接用 user-config.md 的值）
if [ ! -f "$SERVER_EXP_NOW/launchpad.py" ] && [ "$1" != "--yes" ]; then
  echo "  🎯 检测到首次安装，弹出目录选择引导…"

  # 弹窗：服务目录
  NEW_SERVER=$(osascript <<OSA
tell application "System Events"
  activate
  set ans to display dialog "欢迎使用星港发射台！\n\n请选择服务代码落盘目录（launchpad.py / 配置文件放这里）：" default answer "$SERVER_EXP_NOW" buttons {"取消", "下一步"} default button "下一步" with icon note
  return text returned of ans
end tell
OSA
) || { echo "已取消首次安装引导"; exit 0; }
  [ -n "$NEW_SERVER" ] || NEW_SERVER="$SERVER_EXP_NOW"

  # 弹窗：收藏架目录
  PAGES_LINE=$(grep -m1 '^PAGES_DIR:' "$LP_DIR/user-config.md" 2>/dev/null || true)
  PAGES_VAL=$(printf '%s' "$PAGES_LINE" | sed -E 's/^PAGES_DIR:[[:space:]]*//' | sed 's/[[:space:]]*#.*$//' | tr -d \' | tr -d \" | xargs)
  [ -n "$PAGES_VAL" ] || PAGES_VAL="$HOME/forge-pages"
  NEW_PAGES=$(osascript <<OSA
tell application "System Events"
  activate
  set ans to display dialog "收藏架目录（把任意 HTML 丢进去统一打开）：" default answer "$PAGES_VAL" buttons {"上一步", "下一步", "取消"} default button "下一步" with icon note
  return text returned of ans
end tell
OSA
) || { echo "已取消首次安装引导"; exit 0; }
  [ -n "$NEW_PAGES" ] || NEW_PAGES="$PAGES_VAL"

  # 弹栈：页面文件目录（默认跟随服务目录）
  DEFAULT_HTML="$NEW_SERVER/launch.html"
  NEW_HTML=$(osascript <<OSA
tell application "System Events"
  activate
  set ans to display dialog "星港页面文件位置（launch.html，可改可不改）：" default answer "$DEFAULT_HTML" buttons {"上一步", "完成", "取消"} default button "完成" with icon note
  return text returned of ans
end tell
OSA
) || { echo "已取消首次安装引导"; exit 0; }
  [ -n "$NEW_HTML" ] || NEW_HTML="$DEFAULT_HTML"

  # 写入 user-config.md（写前备份 + 滚动只留最近 3 份，密集重装不堆积）
  CFG="$LP_DIR/user-config.md"
  cp "$CFG" "$CFG.bak-$(date +%Y%m%d-%H%M%S)-$$"
  ls -1 "$CFG.bak-"* 2>/dev/null | sort -r | tail -n +4 | xargs -I{} rm -f "{}"
  sed -i '' -E "s|^SERVER_DIR:.*|SERVER_DIR: $NEW_SERVER  # 服务代码落盘目录（首次安装引导）|" "$CFG"
  sed -i '' -E "s|^PAGES_DIR:.*|PAGES_DIR: $NEW_PAGES  # 收藏架目录（首次安装引导）|" "$CFG"
  sed -i '' -E "s|^HTML_DIR:.*|HTML_DIR: $NEW_HTML  # 页面文件落盘目录（首次安装引导）|" "$CFG"

  echo "  ✅ 已按你的选择更新配置："
  echo "     服务目录: $NEW_SERVER"
  echo "     收藏架:   $NEW_PAGES"
  echo "     页面文件: $NEW_HTML"
fi

# 1. 服务代码落盘（锦囊式）：user-config.md 配置了 SERVER_DIR 时，把 launchpad.py 复制到部署目录
#（目录自动创建；已有文件且与模板一致 → 同步新模板；不一致 → 用户改过，不覆盖，归用户所有）
SERVER_LINE=$(grep -m1 '^SERVER_DIR:' "$LP_DIR/user-config.md" 2>/dev/null || true)
SERVER_VAL=$(printf '%s' "$SERVER_LINE" | sed -E 's/^SERVER_DIR:[[:space:]]*//' | sed 's/[[:space:]]*#.*$//' | tr -d \' | tr -d \" | xargs)
SERVER_EXP=$(printf '%s' "$SERVER_VAL" | sed "s|^~/|$HOME/|")
[ -n "$SERVER_EXP" ] || SERVER_EXP="$HOME/starport"
mkdir -p "$SERVER_EXP"
STAMP="$SERVER_EXP/.launchpad-template.sha256"
NEW_HASH=$(shasum -a 256 "$LP_DIR/scripts/launchpad.py" | cut -d' ' -f1)
if [ -f "$SERVER_EXP/launchpad.py" ]; then
  OLD_HASH=$(shasum -a 256 "$SERVER_EXP/launchpad.py" | cut -d' ' -f1)
  REC_HASH=$(cat "$STAMP" 2>/dev/null || true)
  if [ "$OLD_HASH" = "$REC_HASH" ] && [ -n "$REC_HASH" ] && [ "$OLD_HASH" != "$NEW_HASH" ]; then
    cp "$LP_DIR/scripts/launchpad.py" "$SERVER_EXP/launchpad.py"
    echo "  🚀 服务代码已同步新模板: $SERVER_EXP/launchpad.py"
  elif [ "$OLD_HASH" != "$NEW_HASH" ]; then
    echo "  📝 检测到你改过 $SERVER_EXP/launchpad.py → 保留你的版本（技能包新模板在 $LP_DIR/scripts/launchpad.py）"
  fi
else
  cp "$LP_DIR/scripts/launchpad.py" "$SERVER_EXP/launchpad.py"
  echo "  🚀 服务代码已落盘: $SERVER_EXP/launchpad.py（以后改这里，升级技能包不覆盖你改过的）"
fi
printf '%s' "$NEW_HASH" > "$STAMP"

# 1.1 探测技能部署目录并生成配置（部署目录模式：配置写 $SERVER_EXP/launchpad.local.json；
# 旧版配置在技能包内 → 首次迁移到部署目录；重跑安装器幂等，保留用户浏览器顺序/自定义实例）
if [ ! -f "$SERVER_EXP/launchpad.local.json" ] && [ -f "$LP_DIR/launchpad.local.json" ]; then
  cp "$LP_DIR/launchpad.local.json" "$SERVER_EXP/launchpad.local.json"
  echo "  📦 旧配置已迁移: $SERVER_EXP/launchpad.local.json"
fi
PAGES_LINE=$(grep -m1 '^PAGES_DIR:' "$LP_DIR/user-config.md" 2>/dev/null || true)
PAGES_VAL=$(printf '%s' "$PAGES_LINE" | sed -E 's/^PAGES_DIR:[[:space:]]*//' | sed 's/[[:space:]]*#.*$//' | tr -d \' | tr -d \" | xargs)
LP_SKILL_DIR="$LP_DIR" LP_DEPLOY_DIR="$SERVER_EXP" LAUNCHPAD_PAGES="$PAGES_VAL" "$PY_OK" "$SERVER_EXP/launchpad.py" --init-local  # @1.3.63 用探测好的 PY_OK，防 PATH 里 python3 版本不足

# 1.5 页面落盘（锦囊式）：user-config.md 配置了 HTML_DIR 时，把技能包自带页面复制到落盘目录
#（目录自动创建；模板戳同步 @1.3.66：官方未改 → 升级自动换新版；用户改过 → 保留不覆盖）
HTML_LINE=$(grep -m1 '^HTML_DIR:' "$LP_DIR/user-config.md" 2>/dev/null || true)
HTML_VAL=$(printf '%s' "$HTML_LINE" | sed -E 's/^HTML_DIR:[[:space:]]*//' | sed 's/[[:space:]]*#.*$//' | tr -d \' | tr -d \" | xargs)
if [ -n "$HTML_VAL" ]; then
  HTML_EXP=$(printf '%s' "$HTML_VAL" | sed "s|^~/|$HOME/|")
  "$PY_OK" "$LP_DIR/scripts/launchpad.py" --sync-page "$HTML_EXP" || {
    # 兜底：技能包 launchpad.py 不可用时按旧逻辑（不存在才落盘，已有不覆盖）
    if [ ! -f "$HTML_EXP" ]; then
      mkdir -p "$(dirname "$HTML_EXP")" && cp "$LP_DIR/resources/launch.html" "$HTML_EXP"
      echo "  📄 页面已落盘: ${HTML_EXP}（以后改这里，升级技能包不覆盖）"
    fi
  }
fi

# 1.6 推荐截图落盘（docs/images → 部署目录，幂等）：部署目录自包含——
# 即使 LP_SKILL_DIR 指向的技能包路径失效，推荐卡片截图也不 404（@1.3.66）
if [ -d "$LP_DIR/docs/images" ]; then
  mkdir -p "$SERVER_EXP/docs/images"
  cp -f "$LP_DIR/docs/images/"*.png "$SERVER_EXP/docs/images/" 2>/dev/null || true
  SHOT_N=$(ls -1 "$SERVER_EXP/docs/images"/*.png 2>/dev/null | wc -l | tr -d ' ')
  echo "  🖼️ 推荐截图已就位: $SERVER_EXP/docs/images/（共 ${SHOT_N} 张）"
fi

# 2. 生成桌面「星港发射台.app」（火箭图标，双击即启动服务，无终端窗口）
#    多实例共存：桌面已存在指向其他星港目录的 .app 时，生成带编号的副本（推荐一份，多份不反对）
APP="$HOME/Desktop/星港发射台.app"
# 旧长名图标迁移（@58 图标改名「启动星港发射台」→「星港发射台」）：旧名存在且新名空缺时 mv 为短名，
# 后续多实例检测与重建逻辑照常（mv 后 [ -e "$APP" ] 成立会 rm 重建为短名 plist）
if [ -e "$HOME/Desktop/启动星港发射台.app" ] && [ ! -e "$APP" ]; then
  mv "$HOME/Desktop/启动星港发射台.app" "$APP"
  echo "  📛 桌面图标改名：「启动星港发射台」→「星港发射台」"
fi
if [ -f "$APP/Contents/MacOS/launcher" ]; then
  # 检测已有 launcher 的 SERVE_DIR（新 launcher 用 grep 动态读 user-config.md，不再硬编码路径）
  OLD_SERVE=$(grep -m1 '^SERVE_DIR=' "$APP/Contents/MacOS/launcher" 2>/dev/null | sed 's/^SERVE_DIR=//; s/^"//; s/"$//')
  if [ -n "$OLD_SERVE" ] && [ "$OLD_SERVE" != "$SERVE_DIR" ]; then
    N=2
    while [ -e "$HOME/Desktop/星港发射台 $N.app" ]; do N=$((N + 1)); done
    APP="$HOME/Desktop/星港发射台 $N.app"
    echo "  检测到另一份星港发射台的 .app（指向 $OLD_SERVE）→ 本次生成「星港发射台 $N.app」（多实例共存）"
  fi
fi
if [ -e "$APP" ]; then
  rm -rf "$APP"
fi
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"

cat > "$APP/Contents/Info.plist" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>CFBundleName</key>
	<string>星港发射台</string>
	<key>CFBundleDisplayName</key>
	<string>星港发射台</string>
	<key>CFBundleIdentifier</key>
	<string>local.skillforge.starport.launcher</string>
	<key>CFBundleVersion</key>
	<string>1.0.0</string>
	<key>CFBundleShortVersionString</key>
	<string>1.0.0</string>
	<key>CFBundleExecutable</key>
	<string>launcher</string>
	<key>CFBundleIconFile</key>
	<string>starport</string>
	<key>CFBundlePackageType</key>
	<string>APPL</string>
	<key>LSUIElement</key>
	<true/>
</dict>
</plist>
EOF

cat > "$APP/Contents/MacOS/launcher" <<EOF
#!/bin/bash
# 星港发射台启动器（双击即启动服务；服务后台运行，页面「⏻ 停止」一键全部停止）
# 需要局域网共享或鉴权时，去掉下行注释并改成你的令牌：
# export DOCK_TOKEN=请改成你的令牌

# 服务代码目录（锦囊式落盘）：user-config.md 配置了 SERVER_DIR 时每次启动动态跟随，
# 否则回退安装器落盘的部署目录；服务代码缺失时自愈从技能包复制（目录自动创建）
LP_SERVER_LINE=\$(grep -m1 '^SERVER_DIR:' "$LP_DIR/user-config.md" 2>/dev/null || true)
LP_SERVER_VAL=\$(printf '%s' "\$LP_SERVER_LINE" | sed -E 's/^SERVER_DIR:[[:space:]]*//' | sed 's/[[:space:]]*#.*$//' | tr -d \' | tr -d \" | xargs)
SERVE_DIR="$SERVER_EXP"
if [ -n "\$LP_SERVER_VAL" ]; then
  SERVE_DIR=\$(printf '%s' "\$LP_SERVER_VAL" | sed "s|^~/|\$HOME/|")
fi
if [ ! -f "\$SERVE_DIR/launchpad.py" ]; then
  # 服务目录不存在（用户移动了文件夹/删了目录）→ 弹窗引导重新指定位置
  osascript <<OSA >/dev/null 2>&1 || true
tell application "System Events"
  activate
  display dialog "星港服务目录未找到：\n\$SERVE_DIR\n\n文件夹可能被移动或删除了。\n\n点「重新初始化」自助选择新目录，或点「取消」退出。" buttons {"取消", "重新初始化"} default button "重新初始化" with icon caution
end tell
OSA
  if [ \$? -eq 0 ]; then
    open "$LP_DIR/scripts/自助初始化.command"
  fi
  exit 1
fi
export LP_SKILL_DIR="$LP_DIR"
export LP_DEPLOY_DIR="\$SERVE_DIR"
export LP_LAUNCHED=1   # @1.3.67：双击启动标记 → 服务端检测页面升级并弹框确认

# 幂等：本目录这份实例已在运行 → 直接打开页面（复用浏览器偏好）；
# 多份星港发射台共存时只认自己的实例（skill_dir 匹配），不串台
# 状态文件路径 = PAGES_DIR/.lp-running.json（运行时实时解析 user-config.md 的 PAGES_DIR，
# 跟随用户自定义目录——之前硬编码 $HOME/forge-pages，PAGES_DIR 一改幂等检测就失效）
LP_PAGES_LINE=\$(grep -m1 '^PAGES_DIR:' "$LP_DIR/user-config.md" 2>/dev/null || true)
LP_PAGES_VAL=\$(printf '%s' "\$LP_PAGES_LINE" | sed -E 's/^PAGES_DIR:[[:space:]]*//' | sed 's/[[:space:]]*#.*$//' | tr -d \' | tr -d \" | xargs)
PAGES_PATH="\$HOME/forge-pages"
if [ -n "\$LP_PAGES_VAL" ]; then
  PAGES_PATH=\$(printf '%s' "\$LP_PAGES_VAL" | sed "s|^~/|\$HOME/|")
fi
RUNNING_JSON="\$PAGES_PATH/.lp-running.json"
FOUND=""
# 先探测 python3 绝对路径（双击 .app 时 launchd PATH 极简，/usr/bin/python3 可能是老版本；
# 代码已用 from __future__ import annotations 兼容 3.8+，优先探测已知好路径再 fallback PATH）
PY_BIN=""
for c in /Library/Frameworks/Python.framework/Versions/*/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
  if [ -x "\$c" ]; then
    ver=\$("\$c" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || echo "0.0")
    major=\${ver%%.*}; minor=\${ver##*.}
    if [ "\$major" -ge 3 ] && [ "\$minor" -ge 8 ]; then
      PY_BIN="\$c"
      break
    fi
  fi
done
[ -z "\$PY_BIN" ] && PY_BIN=\$(command -v python3 || true)
[ -z "\$PY_BIN" ] && PY_BIN="python3"
if [ -f "\$RUNNING_JSON" ]; then
  PORTS=\$(LP_SKILL_DIR="$LP_DIR" LP_RUNNING_JSON="\$RUNNING_JSON" "\$PY_BIN" -c "
import json, os
own = os.path.realpath(os.environ.get('LP_SKILL_DIR', ''))
try:
    d = json.load(open(os.environ.get('LP_RUNNING_JSON', '')))
    ins = d.get('instances') or ([d] if isinstance(d, dict) and 'port' in d else [])
    print(' '.join(str(i.get('port', '')) for i in ins
                   if isinstance(i, dict) and os.path.realpath(i.get('skill_dir', '')) == own))
except Exception:
    pass" 2>/dev/null)
  for PORT in \$PORTS; do
    if curl -s -o /dev/null --max-time 2 "http://127.0.0.1:\${PORT}/launch.html"; then
      FOUND="\$PORT"
      break
    fi
  done
fi
if [ -n "\$FOUND" ]; then
  PY_URL="http://127.0.0.1:\${FOUND}/launch.html" LP_DEPLOY_DIR="\$SERVE_DIR" "\$PY_BIN" - <<'PY'
import os, sys
sys.path.insert(0, os.path.expanduser(os.environ.get('LP_DEPLOY_DIR', '.')))
import launchpad as lp
lp._open_url(os.environ["PY_URL"])
PY
  exit 0
fi

# 页面落盘目录（锦囊式）：user-config.md 配置了 HTML_DIR 时，每次启动自动读取并传给服务；
# 目标文件不存在时服务会自动从技能包复制一份过去（目录自动创建），无需手动处理
LP_HTML_LINE=\$(grep -m1 '^HTML_DIR:' "$LP_DIR/user-config.md" 2>/dev/null || true)
LP_HTML_VAL=\$(printf '%s' "\$LP_HTML_LINE" | sed -E 's/^HTML_DIR:[[:space:]]*//' | sed 's/[[:space:]]*#.*$//' | tr -d \' | tr -d \" | xargs)
if [ -n "\$LP_HTML_VAL" ]; then
  export LAUNCHPAD_HTML="\$LP_HTML_VAL"
fi

# 未运行 → 后台启动（服务就绪后自动打开页面；端口占用自动顺延）
# 关键：launchd 双击 .app 时 PATH 极简；代码已用 from __future__ import annotations 兼容 3.8+。
PY_BIN=""
for c in /Library/Frameworks/Python.framework/Versions/*/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
  if [ -x "\$c" ]; then
    ver=\$("\$c" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || echo "0.0")
    major=\${ver%%.*}; minor=\${ver##*.}
    if [ "\$major" -ge 3 ] && [ "\$minor" -ge 8 ]; then
      PY_BIN="\$c"
      break
    fi
  fi
done
[ -z "\$PY_BIN" ] && PY_BIN=\$(command -v python3 || true)
[ -z "\$PY_BIN" ] && PY_BIN="python3"
# @1.3.63 启动日志旋转：超过 1MB 留一份 .old（双击多年不堆积）
LAUNCH_LOG="\$HOME/.starport-launch.log"
if [ -f "\$LAUNCH_LOG" ] && [ "\$(wc -c < "\$LAUNCH_LOG" | tr -d ' ')" -gt 1048576 ]; then
  mv -f "\$LAUNCH_LOG" "\$LAUNCH_LOG.old"
fi
nohup "\$PY_BIN" "\$SERVE_DIR/launchpad.py" --open >> "\$LAUNCH_LOG" 2>&1 &
exit 0
EOF
chmod +x "$APP/Contents/MacOS/launcher"

cp "$LP_DIR/resources/starport.icns" "$APP/Contents/Resources/starport.icns"

# 3. 清理旧版启动器（升级为 .app 图标）
OLD_CMD="$HOME/Desktop/启动星港.command"
if [ -f "$OLD_CMD" ]; then
  rm -f "$OLD_CMD"
  echo "  🗑️ 已移除旧版「启动星港.command」（升级为 .app 图标）"
fi

# 4. 收尾提示
echo ""
echo "══ 安装完成 ══"
echo "  ✅ 桌面已生成「星港发射台」火箭图标——以后双击它启动服务，不必找 AI"
if [ -n "$PAGES_VAL" ]; then
  echo "  ✅ 收藏架目录已就绪：把任意 HTML 丢进 ${PAGES_VAL} 即可统一打开"
else
  echo "  ✅ 收藏架目录已就绪：把任意 HTML 丢进 ~/forge-pages 即可统一打开"
fi
if [ -n "$HTML_VAL" ]; then
  echo "  ✅ 页面落盘目录已就绪：${HTML_VAL}（想改页面改这份，升级技能包不覆盖）"
fi
echo "  ✅ 服务代码落盘目录已就绪：${SERVER_EXP}（想改服务改 launchpad.py，升级技能包不覆盖你改过的）"
echo ""
echo "点火升空：双击桌面火箭图标即可；停止方式：页面右上角「⏻ 停止」一键全部停止。"
echo "如果桌面图标未显示火箭，注销重登或运行 killall Dock 刷新即可。"
