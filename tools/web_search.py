"""
网页搜索工具 — 模拟搜索引擎查询。
演示 Agent 获取外部信息的能力。
"""

from typing import Any, Dict, List
from .base import Tool


class WebSearchTool(Tool):
    """模拟搜索引擎查询"""

    # 模拟搜索结果数据库
    _knowledge_base: Dict[str, List[str]] = {
        "python": [
            "Python 3.13 发布，性能提升显著，新增多项语言特性",
            "Python 在 AI/ML 领域持续领跑，PyTorch 和 TensorFlow 是最热门框架",
            "Python 之父 Guido van Rossum 谈语言未来发展方向",
        ],
        "人工智能": [
            "2024年AI Agent成为行业热点，多家科技巨头布局智能体赛道",
            "大语言模型(LLM)正在改变人机交互方式，ReAct范式成为Agent主流架构",
            "OpenAI发布GPT-5，推理能力大幅提升，支持多模态输入输出",
        ],
        "天气": [
            "中央气象台发布全国天气预报，南方多地持续高温",
            "台风'海燕'预计明天在广东沿海登陆，请做好防范",
        ],
        "default": [
            "找到 3 条相关结果",
            "(模拟搜索) 该主题暂无详细数据，建议优化搜索词",
            "搜索完成，共找到有限信息",
        ],
    }

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return (
            "在互联网上搜索信息。输入关键词，返回相关搜索结果摘要。"
            "适用于获取实时信息、百科知识等。"
            "参数 query 为搜索关键词。"
        )

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词，如 'Python 最新版本' 或 '北京天气'",
                }
            },
            "required": ["query"],
        }

    def execute(self, query: str = "", **kwargs) -> str:
        # 关键词匹配
        results = []
        for key, vals in self._knowledge_base.items():
            if key != "default" and key in query.lower():
                results.extend(vals)

        if not results:
            results = self._knowledge_base["default"]

        output = f"搜索结果 (关键词: '{query}'):\n"
        for i, r in enumerate(results, 1):
            output += f"  {i}. {r}\n"
        output += "\n(提示: 以上为模拟搜索结果，实际应用可接入真实搜索API)"
        return output
