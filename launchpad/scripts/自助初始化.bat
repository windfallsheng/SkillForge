@echo off
REM ────────────────────────────────────────────────────────────
REM 星港发射台 · 自助初始化（Windows）
REM 作用：弹 PowerShell 输入框，让用户自己填服务目录/收藏架目录，
REM       然后自动修改 user-config.md + 跑安装器
REM 用法：双击本文件
REM ────────────────────────────────────────────────────────────
setlocal enabledelayedexpansion

set "LP_DIR=%~dp0.."
set "CONFIG=%LP_DIR%\user-config.md"

echo ══ 星港发射台 · 自助初始化 ══
echo.

REM 读取当前配置
for /f "delims=" %%V in ('findstr /b "SERVER_DIR:" "%CONFIG%" 2^>nul') do set "CUR_SERVER=%%V"
for /f "delims=" %%V in ('findstr /b "PAGES_DIR:" "%CONFIG%" 2^>nul') do set "CUR_PAGES=%%V"
for /f "delims=" %%V in ('findstr /b "HTML_DIR:" "%CONFIG%" 2^>nul') do set "CUR_HTML=%%V"

REM 去掉前缀和注释
set "CUR_SERVER=!CUR_SERVER:SERVER_DIR:=!"
set "CUR_PAGES=!CUR_PAGES:PAGES_DIR:=!"
set "CUR_HTML=!CUR_HTML:HTML_DIR:=!"

REM 去掉 # 注释部分
for /f "tokens=1 delims=#" %%A in ("!CUR_SERVER!") do set "CUR_SERVER=%%A"
for /f "tokens=1 delims=#" %%A in ("!CUR_PAGES!") do set "CUR_PAGES=%%A"
for /f "tokens=1 delims=#" %%A in ("!CUR_HTML!") do set "CUR_HTML=%%A"

REM 去掉首尾空格和引号
for /f "tokens=* delims= " %%A in ("!CUR_SERVER!") do set "CUR_SERVER=%%~A"
for /f "tokens=* delims= " %%A in ("!CUR_PAGES!") do set "CUR_PAGES=%%~A"
for /f "tokens=* delims= " %%A in ("!CUR_HTML!") do set "CUR_HTML=%%~A"

if "!CUR_SERVER!"=="" set "CUR_SERVER=%USERPROFILE%\starport"
if "!CUR_PAGES!"=="" set "CUR_PAGES=%USERPROFILE%\forge-pages"
if "!CUR_HTML!"=="" set "CUR_HTML=!CUR_SERVER!\launch.html"

echo 当前配置：
echo   服务目录: !CUR_SERVER!
echo   收藏架:   !CUR_PAGES!
echo   页面文件: !CUR_HTML!
echo.

REM 弹窗：服务目录
for /f "delims=" %%V in ('powershell -Command "$x=Read-Host '请输入服务目录（默认：!CUR_SERVER!）'; if([string]::IsNullOrWhiteSpace($x)){'!CUR_SERVER!'}else{$x}"') do set "NEW_SERVER=%%V"
if errorlevel 1 (
  echo 已取消
  pause
  exit /b 0
)

REM 弹窗：收藏架目录
for /f "delims=" %%V in ('powershell -Command "$x=Read-Host '请输入收藏架目录（默认：!CUR_PAGES!）'; if([string]::IsNullOrWhiteSpace($x)){'!CUR_PAGES!'}else{$x}"') do set "NEW_PAGES=%%V"
if errorlevel 1 (
  echo 已取消
  pause
  exit /b 0
)

REM 弹窗：页面文件目录
set "DEFAULT_HTML=!NEW_SERVER!\launch.html"
for /f "delims=" %%V in ('powershell -Command "$x=Read-Host '请输入页面文件位置（默认：!DEFAULT_HTML!）'; if([string]::IsNullOrWhiteSpace($x)){'!DEFAULT_HTML!'}else{$x}"') do set "NEW_HTML=%%V"
if errorlevel 1 (
  echo 已取消
  pause
  exit /b 0
)

echo.
echo ══ 确认配置 ══
echo   服务目录: !NEW_SERVER!
echo   收藏架:   !NEW_PAGES!
echo   页面文件: !NEW_HTML!
echo.

REM 写入 user-config.md（用 PowerShell 替换）
powershell -Command "(Get-Content '!CONFIG!') -replace '^SERVER_DIR:.*', 'SERVER_DIR: !NEW_SERVER!  # 服务代码落盘目录（自助初始化）' | Set-Content '!CONFIG!'"
powershell -Command "(Get-Content '!CONFIG!') -replace '^PAGES_DIR:.*', 'PAGES_DIR: !NEW_PAGES!  # 收藏架目录（自助初始化）' | Set-Content '!CONFIG!'"
powershell -Command "(Get-Content '!CONFIG!') -replace '^HTML_DIR:.*', 'HTML_DIR: !NEW_HTML!  # 页面文件落盘目录（自助初始化）' | Set-Content '!CONFIG!'"

echo ✅ 已更新 !CONFIG!
echo.

REM 跑安装器
call "%~dp0install.bat"
