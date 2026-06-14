import gradio as gr
import sys
sys.path.append(".")

from tools.web_search import WebSearchTool
web_tool = WebSearchTool()

def chat(message, history):
    # 修正参数名：你的工具用的是 query，不是 expression
    return web_tool.execute(query=message)

demo = gr.ChatInterface(fn=chat, title="AI Agent 聊天助手", description="支持知识搜索功能")

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860)