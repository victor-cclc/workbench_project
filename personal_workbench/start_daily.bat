@echo off
cd /d %~dp0

echo Starting Personal Workbench (Silent Mode)...

rem 这是一个 VBScript 技巧，用于在后台无窗口地运行一个 .bat 文件
rem 它会创建一个临时的 .vbs 文件，执行它，然后删除它

>"%temp%\launch_silent.vbs" echo Set WshShell = CreateObject("WScript.Shell")
>>"%temp%\launch_silent.vbs" echo WshShell.Run "cmd /c ""%~dp0\run_server_silent.bat""", 0, False

rem 执行 VBS 脚本
cscript //nologo "%temp%\launch_silent.vbs"

rem 清理 VBS 脚本
del "%temp%\launch_silent.vbs"

rem 等待服务器启动 (3秒)
timeout /t 3 /nobreak > nul

rem 启动浏览器
echo Server is running silently in the background.
echo Opening browser...
start http://127.0.0.1:8000
exit