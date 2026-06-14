@echo off
title AI Agent 框架
echo ========================================
echo   AI Agent 框架
echo   基于 ReAct 范式的智能代理
echo ========================================
echo.

:: 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.10+
    echo 下载地址: https://www.python.org/downloads/
    echo 安装时务必勾选 "Add Python to PATH"
    pause
    exit /b
)

:: 检查 .env
if not exist .env (
    echo [提示] 首次运行，正在创建配置文件...
    copy .env.example .env >nul
    echo.
    echo 请在弹出的记事本中填入你的 API Key，保存后关闭即可。
    echo DeepSeek 注册地址: https://platform.deepseek.com
    echo.
    pause
    start notepad .env
    exit /b
)

:: 安装依赖（首次/更新时）
echo [1/2] 检查依赖...
pip install -r requirements.txt -q 2>nul
echo [2/2] 启动中...
echo.

:: 启动 Gradio 网页界面
echo 正在启动 Web 界面...
echo 浏览器将自动打开 http://127.0.0.1:7860
echo 按 Ctrl+C 可停止
echo.
python ui/gradio_app.py
pause
