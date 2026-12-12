@echo off
chcp 65001 >nul
REM ────────────────────────────────────────────────────────────
REM 星港 · Windows 一键安装器
REM 作用：探测技能部署目录 → 生成 launchpad.local.json →
REM        创建收藏架 %USERPROFILE%\forge-pages → 生成桌面 Launchpad.bat
REM 用法：双击本文件
REM ────────────────────────────────────────────────────────────
setlocal enabledelayedexpansion
set "LP_DIR=%~dp0.."
echo ==== 星港安装器 ====
echo 星港目录: %LP_DIR%

REM 0. Python 3 检测（星港要求 Python 3.8 及以上；不只检测「有没有」，还检测「版本够不够」）
set "PYCMD="
for %%C in (python py) do (
  if not defined PYCMD (
    where %%C >nul 2>nul
    if not errorlevel 1 (
      REM 取版本号：python -c "import sys; print('%d.%d' % sys.version_info[:2])"
      for /f "delims=" %%V in ('%%C -c "import sys; print('%d.%d' %% sys.version_info[:2])" 2^>nul') do set "PYVER=%%V"
      if defined PYVER (
        for /f "tokens=1,2 delims=." %%A in ("!PYVER!") do (
          if %%A GEQ 3 if %%B GEQ 8 set "PYCMD=%%C"
          REM py 启动器：必须同时校验 minor 版本，否则 Python 3.7 会绕过 3.8 门禁
          if "%%C"=="py" if %%A GEQ 3 if %%B GEQ 8 set "PYCMD=py -3"
        )
      )
    )
  )
)
if not defined PYCMD (
  echo.
  echo [X] 未检测到合适的 Python 3.8+（星港需要 Python 3.8 及以上才能运行）
  echo.
  echo 星港发射台服务端仅 Python 实现（纯标准库零依赖，无 Node 版本）
  where node >nul 2>nul && echo 检测到本机有 Node.js——星港不使用 Node，仍需安装 Python 后使用
  echo.
  echo Windows 安装方法（任选其一）：
  echo   1^) 命令行运行：winget install Python.Python.3.12（安装时勾选 Add python.exe to PATH）
  echo   2^) 打开 python.org 下载安装包
  echo.
  REM 弹窗（双击 .bat 时黑色窗口一闪而过，必须弹窗让用户看到）
  start "" mshta "javascript:alert('星港需要 Python 3.8 及以上才能运行。\n\n你的电脑上没找到合适版本。\n\n任选一种安装方式：\n  1) 命令行运行：winget install Python.Python.3.12\n  2) 打开 python.org 下载安装包（勾选 Add python.exe to PATH）\n\n装好后重新双击本安装器即可。');close()"
  start "" "https://www.python.org/downloads/windows/"
  pause
  exit /b 1
)
echo Python 检测: %PYCMD%

REM ── 首次安装自动弹框引导 ──
REM 检测：部署目录里还没有 launchpad.py（还没落过盘）
REM 是 → 首次安装，弹框让用户选目录；否 → 已配置过，直接用配置落盘
set "SERVER_DIR=%USERPROFILE%\starport"
set "SVAL="
for /f "usebackq tokens=1,* delims=:" %%a in (`findstr /b "SERVER_DIR:" "%LP_DIR%\user-config.md" 2^>nul`) do set "SVAL=%%b"
if defined SVAL (
  for /f "tokens=1 delims=#" %%a in ("%SVAL%") do set "SVAL=%%a"
  call set "SVAL=%%SVAL: =%%"
)
if defined SVAL (
  call set "SVAL=%%SVAL:~/=%%"
  set "SERVER_DIR=%USERPROFILE%\%SVAL%"
)

if not exist "%SERVER_DIR%\launchpad.py" (
  echo   [i] 检测到首次安装，请选择目录：
  echo.

  REM PowerShell 输入框：服务目录
  for /f "delims=" %%I in ('powershell -Command "$x=Read-Host '服务代码落盘目录（默认 %SERVER_DIR%）'; if([string]::IsNullOrWhiteSpace($x)){'%SERVER_DIR%'}else{$x}"') do set "NEW_SERVER=%%I"
  if not defined NEW_SERVER set "NEW_SERVER=%SERVER_DIR%"

  REM PowerShell 输入框：收藏架目录
  set "PAGES_DIR=%USERPROFILE%\forge-pages"
  for /f "delims=" %%I in ('powershell -Command "$x=Read-Host '收藏架目录（默认 %PAGES_DIR%）'; if([string]::IsNullOrWhiteSpace($x)){'%PAGES_DIR%'}else{$x}"') do set "NEW_PAGES=%%I"
  if not defined NEW_PAGES set "NEW_PAGES=%PAGES_DIR%"

  REM PowerShell 输入框：页面文件位置（默认跟随服务目录）
  set "DEFAULT_HTML=%NEW_SERVER%\launch.html"
  for /f "delims=" %%I in ('powershell -Command "$x=Read-Host '页面文件位置（默认 %DEFAULT_HTML%）'; if([string]::IsNullOrWhiteSpace($x)){'%DEFAULT_HTML%'}else{$x}"') do set "NEW_HTML=%%I"
  if not defined NEW_HTML set "NEW_HTML=%DEFAULT_HTML%"

  REM 写入 user-config.md
  powershell -Command "(Get-Content '%LP_DIR%\user-config.md') -replace '^SERVER_DIR:.*', 'SERVER_DIR: %NEW_SERVER%  # 服务代码落盘目录（首次安装引导）' | Set-Content '%LP_DIR%\user-config.md'"
  powershell -Command "(Get-Content '%LP_DIR%\user-config.md') -replace '^PAGES_DIR:.*', 'PAGES_DIR: %NEW_PAGES%  # 收藏架目录（首次安装引导）' | Set-Content '%LP_DIR%\user-config.md'"
  powershell -Command "(Get-Content '%LP_DIR%\user-config.md') -replace '^HTML_DIR:.*', 'HTML_DIR: %NEW_HTML%  # 页面文件落盘目录（首次安装引导）' | Set-Content '%LP_DIR%\user-config.md'"

  echo   [OK] 已按你的选择更新配置：
  echo       服务目录: %NEW_SERVER%
  echo       收藏架:   %NEW_PAGES%
  echo       页面文件: %NEW_HTML%
  echo.
  set "SERVER_DIR=%NEW_SERVER%"
)

REM 1. 服务代码落盘（锦囊式）：解析 SERVER_DIR（默认 %%USERPROFILE%%\starport），把 launchpad.py 复制到部署目录
REM   （目录自动创建；已有文件不覆盖——用户改过的服务代码归用户所有；改了 SERVER_DIR 重跑本安装器）
if not exist "%SERVER_DIR%" mkdir "%SERVER_DIR%"
if not exist "%SERVER_DIR%\launchpad.py" (
  copy "%LP_DIR%\scripts\launchpad.py" "%SERVER_DIR%\launchpad.py" >nul
  echo   [OK] 服务代码已落盘: %SERVER_DIR%\launchpad.py
) else (
  echo   [i] 保留你改过的 %SERVER_DIR%\launchpad.py（技能包新模板在 %LP_DIR%\scripts\launchpad.py）
)

REM 1.1 探测技能部署目录并生成配置（部署目录模式：配置写 %SERVER_DIR%\launchpad.local.json；
REM     旧版配置在技能包内 → 首次迁移；重跑安装器幂等，保留用户浏览器顺序/自定义实例）
if not exist "%SERVER_DIR%\launchpad.local.json" if exist "%LP_DIR%\launchpad.local.json" copy "%LP_DIR%\launchpad.local.json" "%SERVER_DIR%\launchpad.local.json" >nul
set "LP_SKILL_DIR=%LP_DIR%"
set "LP_DEPLOY_DIR=%SERVER_DIR%"
%PYCMD% "%SERVER_DIR%\launchpad.py" --init-local

REM 2. 创建收藏架
if not exist "%USERPROFILE%\forge-pages" mkdir "%USERPROFILE%\forge-pages"

REM 3. 生成桌面启动器（服务代码已落盘到 %SERVER_DIR%，启动器从部署目录启动）
set "LAUNCHER=%USERPROFILE%\Desktop\Launchpad.bat"
(
echo @echo off
echo REM 星港启动器（双击即启动服务，关闭本窗口即全部停止）
echo REM 需要局域网共享或鉴权时，去掉下行注释并改成你的令牌：
echo REM set DOCK_TOKEN=请改成你的令牌
echo set "LP_SKILL_DIR=%LP_DIR%"
echo set "LP_DEPLOY_DIR=%SERVER_DIR%"
echo cd /d "%SERVER_DIR%"
echo %PYCMD% launchpad.py --open
echo echo.
echo echo 关闭本窗口即可停止星港。
echo pause
) > "%LAUNCHER%"

echo.
echo ==== 安装完成 ====
echo   [OK] 桌面已生成 Launchpad.bat —— 以后双击它启动服务，不必找 AI
echo   [OK] 收藏架目录已就绪：把任意 HTML 丢进 %USERPROFILE%\forge-pages 即可统一打开
echo   [OK] 服务代码落盘目录：%SERVER_DIR%（想改服务改 launchpad.py，升级技能包不覆盖你改过的）
echo.
echo 现在启动一次试试？
echo   "%LAUNCHER%"
pause
