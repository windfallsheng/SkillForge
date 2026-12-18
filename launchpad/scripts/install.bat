@echo off
chcp 65001 >nul
REM ────────────────────────────────────────────────────────────
REM 星港 · Windows 一键安装器
REM 作用：探测技能部署目录 → 生成 launchpad.local.json →
REM        创建收藏架 → 生成桌面 Launchpad.bat（后台常驻）+「星港发射台」快捷方式（带图标）+ 开机自启
REM 用法：双击本文件（install.bat --yes 一键默认安装，跳过交互）
REM ────────────────────────────────────────────────────────────
setlocal enabledelayedexpansion
set "LP_DIR=%~dp0.."
echo ==== 星港安装器 ====
echo 星港目录: %LP_DIR%

REM 0. Python 3 检测（星港要求 Python 3.8 及以上；不只检测「有没有」，还检测「版本够不够」）
set "PYCMD="
for %%C in (python python3 py) do (
  if not defined PYCMD (
    REM @1.3.64 排除 Microsoft Store 空壳（WindowsApps 下的 python/python3 双击会跳商店而非运行）
    for /f "delims=" %%P in ('where %%C 2^>nul') do (
      if not defined PYCMD (
        echo %%P | findstr /i /c:"WindowsApps" >nul
        if errorlevel 1 (
          REM 取版本号：python -c "import sys; print('%d.%d' % sys.version_info[:2])"
          for /f "delims=" %%V in ('"%%P" -c "import sys; print('%d.%d' %% sys.version_info[:2])" 2^>nul') do set "PYVER=%%V"
          if defined PYVER (
            for /f "tokens=1,2 delims=." %%A in ("!PYVER!") do (
              if %%A GEQ 3 if %%B GEQ 8 (
                REM py 启动器：必须同时校验 minor 版本，否则 Python 3.7 会绕过 3.8 门禁
                REM @1.3.64 PYCMD 只存完整路径（引号包裹不碎），-3 参数放 PYARGS 单独引用
                if "%%C"=="py" (set "PYCMD=%%P" & set "PYARGS=-3") else (set "PYCMD=%%P" & set "PYARGS=")
              )
            )
          )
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
  set "SVAL=%SVAL:/=\%"
  call set "SVAL=%%SVAL:~\=%%"
  set "DRV=!SVAL:~1,2!"
  if "!DRV!"==":\" (
    REM @1.3.64 修复：SVAL 是绝对路径（盘符开头，如 D:\starport）时直接使用，
    REM 不再拼 %USERPROFILE% 前缀（旧逻辑会把 D:\starport 拼坏成 C:\Users\xxx\D:\starport）
    set "SERVER_DIR=!SVAL!"
  ) else (
    set "SERVER_DIR=%USERPROFILE%\!SVAL!"
  )
)

REM @1.3.65 块外解析 PAGES_DIR/HTML_DIR：user-config 已填的值作为首次安装默认，
REM --yes 与交互默认均跟随（自助初始化.bat 填过的目录不被安装器冲掉）
set "PVAL="
for /f "usebackq tokens=1,* delims=:" %%a in (`findstr /b "PAGES_DIR:" "%LP_DIR%\user-config.md" 2^>nul`) do set "PVAL=%%b"
if defined PVAL for /f "tokens=1 delims=#" %%a in ("%PVAL%") do set "PVAL=%%a"
if defined PVAL call set "PVAL=%%PVAL: =%%"
if defined PVAL call set "PVAL=%%PVAL:/=\%%"
if defined PVAL call set "PVAL=%%PVAL:~\=%%"
if defined PVAL (
  set "PDRV=!PVAL:~1,2!"
  if not "!PDRV!"==":\" set "PVAL=%USERPROFILE%\!PVAL!"
)
set "HVAL="
for /f "usebackq tokens=1,* delims=:" %%a in (`findstr /b "HTML_DIR:" "%LP_DIR%\user-config.md" 2^>nul`) do set "HVAL=%%b"
if defined HVAL for /f "tokens=1 delims=#" %%a in ("%HVAL%") do set "HVAL=%%a"
if defined HVAL call set "HVAL=%%HVAL: =%%"
if defined HVAL call set "HVAL=%%HVAL:/=\%%"
if defined HVAL call set "HVAL=%%HVAL:~\=%%"
if defined HVAL (
  set "HDRV=!HVAL:~1,2!"
  if not "!HDRV!"==":\" set "HVAL=%USERPROFILE%\!HVAL!"
)

if not exist "%SERVER_DIR%\launchpad.py" (
  echo   [i] 检测到首次安装，请选择目录：
  echo.

  REM @1.3.64 支持 install.bat --yes 一键默认安装（跳过三次交互，CI/自动装机用）
  REM @1.3.65 块内变量一律延迟展开（!VAR!）——旧代码用 %VAR% 解析时展开拿到空值，
  REM 导致写回 user-config 全空、SERVER_DIR 被清空（这是「永远进首次安装弹框」的另一半根因）
  set "NEW_SERVER=%SERVER_DIR%"
  set "PAGES_DIR=%USERPROFILE%\forge-pages"
  if defined PVAL set "PAGES_DIR=%PVAL%"
  set "NEW_PAGES=!PAGES_DIR!"
  set "DEFAULT_HTML=!NEW_SERVER!\launch.html"
  if defined HVAL set "DEFAULT_HTML=%HVAL%"
  set "NEW_HTML=!DEFAULT_HTML!"
  if /i not "%~1"=="--yes" (
    REM PowerShell 输入框：服务目录
    for /f "delims=" %%I in ('powershell -Command "$x=Read-Host '服务代码落盘目录（默认 %SERVER_DIR%）'; if([string]::IsNullOrWhiteSpace($x)){'%SERVER_DIR%'}else{$x}"') do set "NEW_SERVER=%%I"
    if not defined NEW_SERVER set "NEW_SERVER=%SERVER_DIR%"

    REM PowerShell 输入框：收藏架目录
    for /f "delims=" %%I in ('powershell -Command "$x=Read-Host '收藏架目录（默认 !PAGES_DIR!）'; if([string]::IsNullOrWhiteSpace($x)){'!PAGES_DIR!'}else{$x}"') do set "NEW_PAGES=%%I"
    if not defined NEW_PAGES set "NEW_PAGES=!PAGES_DIR!"

    REM PowerShell 输入框：页面文件位置（默认跟随服务目录）
    for /f "delims=" %%I in ('powershell -Command "$x=Read-Host '页面文件位置（默认 !DEFAULT_HTML!）'; if([string]::IsNullOrWhiteSpace($x)){'!DEFAULT_HTML!'}else{$x}"') do set "NEW_HTML=%%I"
    if not defined NEW_HTML set "NEW_HTML=!DEFAULT_HTML!"
  ) else (
    echo   [i] --yes 模式：使用默认目录
  )

  REM 写入 user-config.md：
  REM ① 写前备份 + 滚动只留最近 3 份（时间戳排序字典序=时间序）
  REM ② 用 [IO.File] 显式 UTF-8 读写——PowerShell 5.1 的 Get-Content/Set-Content 默认 ANSI，
  REM   会把手写中文注释全写成乱码；UTF8Encoding($false) 写无 BOM 文件，Python/JS 读取无残留
  powershell -Command "$f='%LP_DIR%\user-config.md'; Copy-Item $f "$f.bak-$(Get-Date -Format 'yyyyMMdd-HHmmss-fff')"; Get-ChildItem "$f.bak-*" | Sort-Object Name -Descending | Select-Object -Skip 3 | Remove-Item -Force"
  powershell -Command "$f='%LP_DIR%\user-config.md'; $t=[IO.File]::ReadAllText($f,[Text.Encoding]::UTF8); $t=$t -replace '^SERVER_DIR:.*', 'SERVER_DIR: !NEW_SERVER!  # 服务代码落盘目录（首次安装引导）'; [IO.File]::WriteAllText($f,$t,(New-Object Text.UTF8Encoding($false)))"
  powershell -Command "$f='%LP_DIR%\user-config.md'; $t=[IO.File]::ReadAllText($f,[Text.Encoding]::UTF8); $t=$t -replace '^PAGES_DIR:.*', 'PAGES_DIR: !NEW_PAGES!  # 收藏架目录（首次安装引导）'; [IO.File]::WriteAllText($f,$t,(New-Object Text.UTF8Encoding($false)))"
  powershell -Command "$f='%LP_DIR%\user-config.md'; $t=[IO.File]::ReadAllText($f,[Text.Encoding]::UTF8); $t=$t -replace '^HTML_DIR:.*', 'HTML_DIR: !NEW_HTML!  # 页面文件落盘目录（首次安装引导）'; [IO.File]::WriteAllText($f,$t,(New-Object Text.UTF8Encoding($false)))"

  echo   [OK] 已按你的选择更新配置：
  echo       服务目录: !NEW_SERVER!
  echo       收藏架:   !NEW_PAGES!
  echo       页面文件: !NEW_HTML!
  echo.
  set "SERVER_DIR=!NEW_SERVER!"
  set "PAGES_DIR=!NEW_PAGES!"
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
"%PYCMD%" %PYARGS% "%SERVER_DIR%\launchpad.py" --init-local

REM 1.5 页面落盘（锦囊式）：解析 HTML_DIR（HVAL，93-102 行已解析为绝对路径），
REM     落盘 + 模板戳同步（官方未改自动升级、改过保留，@1.3.66）
if defined HVAL (
  "%PYCMD%" %PYARGS% "%LP_DIR%\scripts\launchpad.py" --sync-page "%HVAL%"
)

REM 1.6 推荐截图落盘（docs/images → 部署目录，幂等）：部署目录自包含，
REM     LP_SKILL_DIR 指向的技能包路径失效时推荐卡片截图也不 404（@1.3.66）
if exist "%LP_DIR%\docs\images" (
  if not exist "%SERVER_DIR%\docs\images" mkdir "%SERVER_DIR%\docs\images"
  copy /y "%LP_DIR%\docs\images\*.png" "%SERVER_DIR%\docs\images\" >nul
  echo   [OK] 推荐截图已就位: %SERVER_DIR%\docs\images
)

REM 2. 创建收藏架
if not defined PAGES_DIR set "PAGES_DIR=%USERPROFILE%\forge-pages"
if not exist "%PAGES_DIR%" mkdir "%PAGES_DIR%"

REM 3. 生成桌面启动器（服务代码已落盘到 %SERVER_DIR%，启动器从部署目录启动）
REM @1.3.64 取真实桌面路径（OneDrive 重定向时 Desktop 不在 USERPROFILE 下）
for /f "delims=" %%D in ('powershell -Command "[Environment]::GetFolderPath('Desktop')"') do set "DESK_DIR=%%D"
if not defined DESK_DIR set "DESK_DIR=%USERPROFILE%\Desktop"
if not exist "%DESK_DIR%" mkdir "%DESK_DIR%"
set "LAUNCHER=%DESK_DIR%\Launchpad.bat"
(
echo @echo off
echo chcp 65001 ^>nul
echo REM 星港启动器（@1.3.69 后台常驻版）：服务在最小化窗口独立运行，日志写 starport.log；
echo REM   本窗口 2 秒后自动退出——关掉本窗口不会停止服务。
echo REM   停止服务：打开星港页面 → 右上角「⏻ 停止」；或任务管理器结束 python 进程。
echo REM 需要局域网共享或鉴权时，去掉下行注释并改成你的令牌：
echo REM set DOCK_TOKEN=请改成你的令牌
echo set "LP_SKILL_DIR=%LP_DIR%"
echo set "LP_DEPLOY_DIR=%SERVER_DIR%"
echo REM @1.3.67：双击启动标记 → 服务端检测页面升级并弹框确认
echo set "LP_LAUNCHED=1"
echo if /i "%%~1"=="--bg" goto bg
echo start "星港发射台服务" /min cmd /c ""%%~f0" --bg"
echo REM 等 2 秒让服务完成启动（首次启动提示与日志写 starport.log）
echo ping -n 3 127.0.0.1 ^>nul
echo exit /b
echo :bg
echo cd /d "%SERVER_DIR%"
echo "%PYCMD%" %PYARGS% launchpad.py --open ^>^> starport.log 2^>^&1
) > "%LAUNCHER%"

REM 3.1 桌面图标（@1.3.64）：生成 starport.ico 并创建带图标的「星港发射台.lnk」快捷方式
"%PYCMD%" %PYARGS% "%SERVER_DIR%\launchpad.py" --desktop-icon "%LAUNCHER%"

REM 3.2 开机自启（@1.3.69）：启动文件夹放「星港发射台.lnk」→ 指向桌面 Launchpad.bat，
REM     开机自动拉起星港（最小化运行），Windows 更新重启后服务自动回来；
REM     不想要自启 → 删除「启动」文件夹里的「星港发射台.lnk」即可
set "START_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
if exist "%START_DIR%" (
  powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%START_DIR%\星港发射台.lnk'); $s.TargetPath = '%LAUNCHER%'; $s.WorkingDirectory = '%SERVER_DIR%'; $s.IconLocation = '%SERVER_DIR%\starport.ico'; $s.WindowStyle = 7; $s.Save()"
  if exist "%START_DIR%\星港发射台.lnk" (
    echo   [OK] 开机自启已就位: %START_DIR%\星港发射台.lnk
  ) else (
    echo   [i] 开机自启快捷方式创建失败，可手动把桌面「星港发射台」快捷方式复制到启动文件夹: %START_DIR%
  )
) else (
  echo   [i] 未找到启动文件夹，跳过开机自启（可手动把桌面「星港发射台」快捷方式复制进「启动」文件夹）
)

echo.
echo ==== 安装完成 ====
echo   [OK] 桌面已生成 Launchpad.bat + 「星港发射台」快捷方式 —— 以后双击启动服务，不必找 AI
echo   [OK] 服务改为后台常驻：关掉启动窗口不会停止服务，停止请用页面右上角「⏻ 停止」
echo   [OK] 收藏架目录已就绪：把任意 HTML 丢进 %PAGES_DIR% 即可统一打开
echo   [OK] 服务代码落盘目录：%SERVER_DIR%（想改服务改 launchpad.py，升级技能包不覆盖你改过的）
echo.
echo 现在启动一次试试？
echo   "%LAUNCHER%"
pause
