@echo off
echo ============================
echo  Starting Workbench (DEBUG)
echo ============================
echo Server log will appear in this window.
echo Press CTRL+C in this window to stop.
echo.

cd /d %~dp0

rem 启动 Uvicorn 服务器 (使用 cmd /k)
rem 它会保持此窗口打开以显示日志
start "Workbench Server (Debug)" cmd /k "uvicorn app.main:app --host 127.0.0.1 --port 8000"

rem 等待服务器启动 (3秒)
timeout /t 3 /nobreak > nul

rem 启动浏览器
echo Opening browser at http://127.0.0.1:8000
start http://127.0.0.1:8000

exit