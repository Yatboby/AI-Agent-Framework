"""
Gradio Web 界面 — 为 Agent 提供可视化聊天界面。
启动: python ui/gradio_app.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import gradio as gr
from core.llm_client import LLMClient
from core.tool_manager import ToolManager
from core.agent import Agent
from tools.calculator import CalculatorTool
from tools.weather import WeatherTool
from tools.datetime_tool import DateTimeTool
from tools.web_search import WebSearchTool
from tools.file_ops import FileOpsTool
from config import config


def create_agent(api_key, base_url, model, max_loops):
    """根据用户输入的参数创建 Agent"""
    if not api_key or api_key == "sk-your-api-key-here":
        return None, "请先填写 API Key"

    llm = LLMClient(
        api_key=api_key,
        base_url=base_url or config.OPENAI_BASE_URL,
        model=model or config.MODEL_NAME,
        timeout=30,
        max_retries=2,
    )

    tm = ToolManager()
    tm.register(CalculatorTool())
    tm.register(WeatherTool())
    tm.register(DateTimeTool())
    tm.register(WebSearchTool())
    tm.register(FileOpsTool())

    agent = Agent(llm, tm, max_loops=max_loops or 10, verbose=False)
    return agent, f"已连接 {model}，5 个工具就绪"


def chat(message, history, api_key, base_url, model, max_loops):
    """流式处理用户消息。每收到一个新 token 就 yield 更新 chatbot。"""
    if not message.strip():
        yield "", history
        return

    agent, status = create_agent(api_key, base_url, model, max_loops)
    if agent is None:
        history.append({"role": "user", "content": message})
        history.append({"role": "assistant", "content": f"\u26a0\ufe0f {status}"})
        yield "", history
        return

    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": "\u23f3 思考中..."})
    yield "", history

    try:
        response = ""
        for partial in agent.run_stream(message):
            response = partial
            history[-1] = {"role": "assistant", "content": response}
            yield "", history

        # 流式完成后附加工具调用日志
        tool_log = agent.get_tool_call_log()
        if tool_log:
            log_text = "\n\n### \U0001f50d 工具调用详情\n"
            for i, call in enumerate(tool_log[-5:], 1):
                status_icon = "\u2705" if call["success"] else "\u274c"
                log_text += f"{status_icon} **{call['tool']}**\n"
                log_text += f"   参数: `{call['args']}`\n"
                log_text += f"   结果: {call['result'][:200]}\n\n"
            response = response + log_text
            history[-1] = {"role": "assistant", "content": response}
            yield "", history

    except Exception as e:
        history[-1] = {"role": "assistant", "content": f"\u274c 运行出错: {str(e)}"}
        yield "", history


def clear_chat():
    """清空对话"""
    return []


def create_ui():
    """创建 Gradio 界面"""
    with gr.Blocks(title="AI Agent 框架") as demo:
        gr.Markdown("""
        # 🤖 AI Agent 框架
        **基于 ReAct 范式** — 让它帮你查资料、算数学、搜百科！
        """)

        with gr.Row():
            # 左侧：聊天区
            with gr.Column(scale=3):
                chatbot = gr.Chatbot(
                    value=[],
                    height=500,
                    label="对话",
                )

                msg = gr.Textbox(
                    placeholder="输入你的问题，如 '帮我查维基百科上的机器学习，然后写一首相关的诗'",
                    scale=8,
                    show_label=False,
                    container=False,
                )

                with gr.Row():
                    send_btn = gr.Button("🚀 发送", variant="primary", scale=2)
                    clear_btn = gr.Button("🗑️ 清空对话", scale=1)

            # 右侧：配置面板
            with gr.Column(scale=1):
                gr.Markdown("### ⚙️ 配置")

                api_key = gr.Textbox(
                    label="API Key",
                    value=os.getenv("OPENAI_API_KEY", config.OPENAI_API_KEY),
                    placeholder="sk-...",
                    type="password",
                )

                base_url = gr.Textbox(
                    label="API 地址",
                    value=os.getenv("OPENAI_BASE_URL", config.OPENAI_BASE_URL),
                    placeholder="https://api.deepseek.com/v1",
                )

                model = gr.Dropdown(
                    label="模型",
                    choices=["deepseek-chat", "deepseek-reasoner", "gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"],
                    value=os.getenv("AGENT_MODEL", config.MODEL_NAME),
                )

                max_loops = gr.Slider(
                    label="最大思考轮数",
                    minimum=1,
                    maximum=20,
                    value=10,
                    step=1,
                )

                status = gr.Textbox(label="状态", value="就绪", interactive=False)

                gr.Markdown("""
                ---
                ### 💡 试试这些
                - 帮我算 123*456-789
                - 查一下北京天气
                - 搜索维基百科上的 Python
                - 今天几号？星期几？
                - 查北京天气，然后写诗
                """)

        # 绑定事件
        send_btn.click(
            chat,
            inputs=[msg, chatbot, api_key, base_url, model, max_loops],
            outputs=[msg, chatbot],
        ).then(
            lambda: None, None, None
        )

        msg.submit(
            chat,
            inputs=[msg, chatbot, api_key, base_url, model, max_loops],
            outputs=[msg, chatbot],
        )

        clear_btn.click(clear_chat, outputs=[chatbot])

    return demo


if __name__ == "__main__":
    demo = create_ui()
    demo.launch(
        server_name="127.0.0.1",
        server_port=7861,
        share=False,
        inbrowser=True,
    )
