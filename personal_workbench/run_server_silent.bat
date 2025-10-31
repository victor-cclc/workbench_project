@echo off
rem 导航到脚本所在的目录
cd /d %~dp0

rem 使用 'pythonw.exe' (Windowless) 在后台启动服务器
rem 这不会产生任何 cmd 窗口
pythonw.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000