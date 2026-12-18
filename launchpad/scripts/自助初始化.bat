@echo off
REM ────────────────────────────────────────────────────────────
REM 星港发射台 · 自助初始化（Windows）
REM 作用：弹 PowerShell 输入框，让用户自己填服务目录/收藏架目录，
REM       然后自动修改 user-config.md + 跑安装器
REM 用法：双击本文件
REM ────────────────────────────────────────────────────────────
setlocal enabledelayedexpansion
chcp 65001 >nul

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

REM 写入 user-config.md（@1.3.65 与安装器同款：写前备份滚动留 3 + [IO.File] UTF-8 无 BOM，
REM 旧版 Get-Content|Set-Content 默认 ANSI 会把中文注释写成乱码）
powershell -Command "$f='!CONFIG!'; Copy-Item $f "$f.bak-$(Get-Date -Format 'yyyyMMdd-HHmmss-fff')"; Get-ChildItem "$f.bak-*" | Sort-Object Name -Descending | Select-Object -Skip 3 | Remove-Item -Force"
powershell -Command "$f='!CONFIG!'; $t=[IO.File]::ReadAllText($f,[Text.Encoding]::UTF8); $t=$t -replace '^SERVER_DIR:.*', 'SERVER_DIR: !NEW_SERVER!  # 服务代码落盘目录（自助初始化）'; [IO.File]::WriteAllText($f,$t,(New-Object Text.UTF8Encoding($false)))"
powershell -Command "$f='!CONFIG!'; $t=[IO.File]::ReadAllText($f,[Text.Encoding]::UTF8); $t=$t -replace '^PAGES_DIR:.*', 'PAGES_DIR: !NEW_PAGES!  # 收藏架目录（自助初始化）'; [IO.File]::WriteAllText($f,$t,(New-Object Text.UTF8Encoding($false)))"
powershell -Command "$f='!CONFIG!'; $t=[IO.File]::ReadAllText($f,[Text.Encoding]::UTF8); $t=$t -replace '^HTML_DIR:.*', 'HTML_DIR: !NEW_HTML!  # 页面文件落盘目录（自助初始化）'; [IO.File]::WriteAllText($f,$t,(New-Object Text.UTF8Encoding($false)))"

echo ✅ 已更新 !CONFIG!
echo.

REM 跑安装器（@1.3.65 --yes：目录刚填过并已写进 user-config，安装器跟随已配置值、不再重复弹三次框）
call "%~dp0install.bat" --yes
