@echo off
echo ========================================
echo   AI Agent 框架
echo   基于 ReAct 范式的智能代理
echo ========================================
echo.

:: 检查 .env 文件是否存在且已配置
if not exist .env (
    echo [提示] 未找到 .env 文件，正在从 .env.example 创建...
    copy .env.example .env >nul
    echo 请编辑 .env 文件，填入你的 API Key，然后重新运行此脚本。
    notepad .env
    exit /b
)

:: 安装依赖（首次运行）
pip install -r requirements.txt -q 2>nul

:: 启动 Agent
python main.py
pause
