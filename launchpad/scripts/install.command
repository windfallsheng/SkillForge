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
if ! command -v python3 >/dev/null 2>&1; then
  echo ""
  echo "❌ 未检测到 Python 3（星港需要 Python 3.8 及以上）"
  echo ""
  echo "星港发射台服务端仅 Python 实现（纯标准库零依赖，无 Node 版本）"
  if command -v node >/dev/null 2>&1; then
    echo "检测到本机有 Node.js——星港不使用 Node，仍需安装 Python 后使用"
  fi
  echo ""
  echo "macOS 安装方法（任选其一）："
  echo "  ① 终端运行 xcode-select --install（Apple 官方命令行工具，弹窗引导，含 Python 3）"
  echo "  ② 打开 python.org 下载 macOS 安装包"
  echo ""
  echo "装好后重新双击本安装器即可。"
  read -p "按回车键退出…" _
  exit 1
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
LP_SKILL_DIR="$LP_DIR" LP_DEPLOY_DIR="$SERVER_EXP" python3 "$SERVER_EXP/launchpad.py" --init-local

# 1.5 页面落盘（锦囊式）：user-config.md 配置了 HTML_DIR 时，把技能包自带页面复制到落盘目录
#（目录自动创建；已有文件不覆盖——用户改过的页面归用户所有）
HTML_LINE=$(grep -m1 '^HTML_DIR:' "$LP_DIR/user-config.md" 2>/dev/null || true)
HTML_VAL=$(printf '%s' "$HTML_LINE" | sed -E 's/^HTML_DIR:[[:space:]]*//' | sed 's/[[:space:]]*#.*$//' | tr -d \' | tr -d \" | xargs)
if [ -n "$HTML_VAL" ]; then
  HTML_EXP=$(printf '%s' "$HTML_VAL" | sed "s|^~/|$HOME/|")
  if [ ! -f "$HTML_EXP" ]; then
    mkdir -p "$(dirname "$HTML_EXP")" && cp "$LP_DIR/resources/launch.html" "$HTML_EXP"
    echo "  📄 页面已落盘: ${HTML_EXP}（以后改这里，升级技能包不覆盖）"
  fi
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
  OLD_LP=$(grep -m1 -o '"[^"]*/scripts/launchpad\.py"' "$APP/Contents/MacOS/launcher" 2>/dev/null | head -1)
  OLD_LP="${OLD_LP%\"}"
  OLD_LP="${OLD_LP%/scripts/launchpad.py}"
  OLD_LP="${OLD_LP#\"}"
  if [ -n "$OLD_LP" ] && [ "$OLD_LP" != "$LP_DIR" ]; then
    N=2
    while [ -e "$HOME/Desktop/星港发射台 $N.app" ]; do N=$((N + 1)); done
    APP="$HOME/Desktop/星港发射台 $N.app"
    echo "  检测到另一份星港发射台的 .app → 本次生成「星港发射台 $N.app」（多实例共存）"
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
  mkdir -p "\$SERVE_DIR" && cp "$LP_DIR/scripts/launchpad.py" "\$SERVE_DIR/launchpad.py"
fi
export LP_SKILL_DIR="$LP_DIR"
export LP_DEPLOY_DIR="\$SERVE_DIR"

# 幂等：本目录这份实例已在运行 → 直接打开页面（复用浏览器偏好）；
# 多份星港发射台共存时只认自己的实例（skill_dir 匹配），不串台
FOUND=""
if [ -f "\$HOME/forge-pages/.lp-running.json" ]; then
  PORTS=\$(LP_SKILL_DIR="$LP_DIR" python3 -c "
import json, os
own = os.path.realpath(os.environ.get('LP_SKILL_DIR', ''))
try:
    d = json.load(open('\$HOME/forge-pages/.lp-running.json'))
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
  PY_URL="http://127.0.0.1:\${FOUND}/launch.html" python3 - <<'PY'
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
nohup python3 "\$SERVE_DIR/launchpad.py" --open >> "\$HOME/.starport-launch.log" 2>&1 &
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
echo "  ✅ 收藏架目录已就绪：把任意 HTML 丢进 ~/forge-pages 即可统一打开"
if [ -n "$HTML_VAL" ]; then
  echo "  ✅ 页面落盘目录已就绪：${HTML_VAL}（想改页面改这份，升级技能包不覆盖）"
fi
echo "  ✅ 服务代码落盘目录已就绪：${SERVER_EXP}（想改服务改 launchpad.py，升级技能包不覆盖你改过的）"
echo ""
echo "点火升空：双击桌面火箭图标即可；停止方式：页面右上角「⏻ 停止」一键全部停止。"
echo "如果桌面图标未显示火箭，注销重登或运行 killall Dock 刷新即可。"
