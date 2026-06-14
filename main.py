"""
AI Agent 框架 — 主入口（A负责：代码整合与打包）。

用法:
    python main.py                          # 交互模式
    python main.py --query "帮我算 123*456"  # 单次查询
    python main.py --gradio                  # 启动 Gradio 界面（需 C 完成）
"""

import sys
import argparse
from config import config
from core.llm_client import LLMClient
from core.tool_manager import ToolManager
from core.agent import Agent

# ============ B 负责的工具 ============
from tools.calculator import CalculatorTool
from tools.file_ops import FileOpsTool

# ============ C 负责的工具 ============
from tools.web_search import WebSearchTool

# ============ A 额外提供的通用工具 ============
from tools.weather import WeatherTool
from tools.datetime_tool import DateTimeTool


def create_agent(verbose: bool = True) -> Agent:
    """
    创建并配置 Agent 实例（A负责：整合所有组件）。

    Returns:
        配置好的 Agent 实例
    """
    # 1. 初始化 LLM 客户端
    print(f"🔌 连接 LLM: {config.MODEL_NAME} ({config.OPENAI_BASE_URL})")
    llm = LLMClient()

    # 2. 初始化工具管理器
    tool_mgr = ToolManager()

    # 3. 注册工具
    # B 负责的工具
    tool_mgr.register(CalculatorTool())
    tool_mgr.register(FileOpsTool())

    # C 负责的工具
    tool_mgr.register(WebSearchTool())

    # A 提供的辅助工具
    tool_mgr.register(WeatherTool())
    tool_mgr.register(DateTimeTool())

    print(f"🔧 已注册 {len(tool_mgr.list_tools())} 个工具: {', '.join(tool_mgr.list_tools())}")

    # 4. 创建 Agent
    agent = Agent(llm, tool_mgr, verbose=verbose)
    return agent


def interactive_mode(agent: Agent):
    """交互式终端模式"""
    print("\n" + "=" * 60)
    print("  AI Agent 框架 — 交互模式")
    print("  输入 'exit' 或 'quit' 退出")
    print("  输入 'tools' 查看可用工具")
    print("  输入 'history' 查看对话记录")
    print("=" * 60 + "\n")

    while True:
        try:
            user_input = input("👤 你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 再见!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "q"):
            print("👋 再见!")
            break

        if user_input.lower() == "tools":
            print(f"🔧 可用工具: {', '.join(agent.tools.list_tools())}")
            continue

        if user_input.lower() == "history":
            msgs = agent.get_conversation_history()
            for i, msg in enumerate(msgs):
                role = msg["role"]
                content = msg["content"][:100].replace("\n", " ")
                print(f"  [{i}] {role}: {content}...")
            continue

        try:
            response = agent.run(user_input)
            print(f"\n🤖 Agent: {response}\n")
        except Exception as e:
            print(f"\n❌ 错误: {e}\n")


def single_query_mode(agent: Agent, query: str):
    """单次查询模式"""
    print(f"📝 查询: {query}\n")
    response = agent.run(query)
    print(f"\n🤖 回答:\n{response}")


def main():
    parser = argparse.ArgumentParser(
        description="AI Agent 框架 — 基于 ReAct 范式的智能代理",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py                             交互模式
  python main.py -q "帮我算 123*456-789"      单次查询
  python main.py -q "查北京天气然后写首诗"    多步推理
  python main.py --api-key sk-xxx             指定 API Key
        """,
    )
    parser.add_argument(
        "-q", "--query", type=str, default=None,
        help="单次查询模式（不指定则进入交互模式）",
    )
    parser.add_argument(
        "--api-key", type=str, default=None,
        help="OpenAI API Key（也可通过 OPENAI_API_KEY 环境变量设置）",
    )
    parser.add_argument(
        "--model", type=str, default=None,
        help=f"模型名称（默认: {config.MODEL_NAME}）",
    )
    parser.add_argument(
        "--base-url", type=str, default=None,
        help=f"API 基础 URL（默认: {config.OPENAI_BASE_URL}）",
    )
    parser.add_argument(
        "--max-loops", type=int, default=None,
        help=f"最大循环次数（默认: {config.MAX_LOOPS}）",
    )
    parser.add_argument(
        "--quiet", action="store_true",
        help="安静模式，不输出详细日志",
    )
    args = parser.parse_args()

    # 覆盖配置
    if args.api_key:
        config.OPENAI_API_KEY = args.api_key
    if args.model:
        config.MODEL_NAME = args.model
    if args.base_url:
        config.OPENAI_BASE_URL = args.base_url
    if args.max_loops:
        config.MAX_LOOPS = args.max_loops

    verbose = not args.quiet

    # 创建 Agent
    agent = create_agent(verbose=verbose)

    # 运行
    if args.query:
        single_query_mode(agent, args.query)
    else:
        interactive_mode(agent)


if __name__ == "__main__":
    main()
