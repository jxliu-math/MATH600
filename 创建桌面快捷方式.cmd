@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
set "M600_TEST="
if /i "%~1"=="--test" set "M600_TEST=1"
powershell.exe -NoProfile -NonInteractive -Command ^
 "$ErrorActionPreference='Stop'; try {" ^
 "$root=(Get-Location).Path; $desktop=[Environment]::GetFolderPath('DesktopDirectory');" ^
 "if ($env:M600_TEST) { $desktop=Join-Path $root 'tests\shortcut-desktop' };" ^
 "if (!$desktop -or !(Test-Path -LiteralPath $desktop -PathType Container)) { throw '无法定位桌面目录。' };" ^
 "foreach ($file in @('math600.py','web\math600.ico','data\library.sqlite')) { if (!(Test-Path -LiteralPath (Join-Path $root $file) -PathType Leaf)) { throw ('项目文件缺失，请复制整个文件夹。缺少 '+$file) } };" ^
 "$apps=@(Get-Command py.exe,python.exe -CommandType Application -All -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source);" ^
 "foreach ($reg in @('HKCU:\Software\Python\PythonCore','HKLM:\Software\Python\PythonCore')) { foreach ($v in (Get-ChildItem -LiteralPath $reg -ErrorAction SilentlyContinue | Sort-Object PSChildName -Descending)) { $key=Get-Item -LiteralPath ($v.PSPath+'\InstallPath') -ErrorAction SilentlyContinue; if ($key -and $key.GetValue('')) { $apps+=Join-Path $key.GetValue('') 'python.exe' } } };" ^
 "$target=$null; foreach ($app in $apps) {" ^
 "if (!(Test-Path -LiteralPath $app) -or $app -like '*\Microsoft\WindowsApps\python.exe') { continue };" ^
 "$opts=@('-I','-B','-c','import sys,sqlite3,base64; assert sys.version_info >= (3,11); print(base64.b64encode(sys.executable.encode()).decode())');" ^
 "if ((Split-Path $app -Leaf) -eq 'py.exe') { $opts=@('-3')+$opts };" ^
 "try { $code= & $app @opts 2>$null; if ($LASTEXITCODE -ne 0) {continue}; $py=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($code)); $window=Join-Path (Split-Path $py) 'pythonw.exe'; if (Test-Path -LiteralPath $window -PathType Leaf) { $target=$window; break } } catch {continue} };" ^
 "if (!$target) {throw '找不到可用的 Python。请先安装 Windows 版 Python 3.14，再双击本文件。'};" ^
 "$shell=New-Object -ComObject WScript.Shell; $path=Join-Path $desktop 'MATH 600.lnk'; $link=$shell.CreateShortcut($path);" ^
 "if ((Test-Path -LiteralPath $path) -and ($link.Arguments -ne '-B math600.py open' -or (Split-Path $link.TargetPath -Leaf) -ne 'pythonw.exe')) {throw '已有其他同名快捷方式，已保留原文件。'};" ^
 "$link.TargetPath=$target; $link.Arguments='-B math600.py open'; $link.WorkingDirectory=$root; $link.IconLocation=(Join-Path $root 'web\math600.ico')+',0'; $link.Description='打开 MATH 600 主系统'; $link.Save();" ^
 "$saved=$shell.CreateShortcut($path); if ($saved.WorkingDirectory -ne $root -or $saved.TargetPath -ne $target -or $saved.Arguments -ne $link.Arguments -or $saved.IconLocation -ne $link.IconLocation) {throw '快捷方式校验失败。'};" ^
 "Write-Host '已创建或更新桌面图标 MATH 600。双击它即可打开主系统。' -ForegroundColor Green;" ^
 "} catch {Write-Host $_.Exception.Message -ForegroundColor Red; exit 1}"
set "result=%errorlevel%"
popd
if not defined M600_TEST pause
exit /b %result%
