"""
计算器工具 — 支持基本数学运算。
为什么需要这个工具？LLM 本身做复杂算术容易出错，工具调用保证精度。
"""

import math
from .base import Tool

from typing import Dict, Any
class CalculatorTool(Tool):
    """安全地执行数学表达式计算"""

    @property
    def name(self) -> str:
        return "calculator"

    @property
    def description(self) -> str:
        return (
            "执行数学计算。支持基本运算(+ - * / **)、"
            "三角函数(sin/cos/tan)、对数(log/log10)、平方根(sqrt)、"
            "圆周率(pi)和自然常数(e)。"
            "输入一个数学表达式字符串，返回计算结果。"
            "例如: 'sqrt(16) + sin(pi/2)'"
        )

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "要计算的数学表达式，如 '2 + 3 * 4' 或 'sqrt(144)'",
                }
            },
            "required": ["expression"],
        }

    def execute(self, expression: str = "", **kwargs) -> str:
        try:
            # 构建安全的命名空间，只暴露数学函数
            safe_dict = {
                "abs": abs, "round": round, "min": min, "max": max,
                "sin": math.sin, "cos": math.cos, "tan": math.tan,
                "asin": math.asin, "acos": math.acos, "atan": math.atan,
                "sqrt": math.sqrt, "log": math.log, "log10": math.log10,
                "log2": math.log2, "exp": math.exp, "pow": math.pow,
                "pi": math.pi, "e": math.e, "ceil": math.ceil,
                "floor": math.floor, "factorial": math.factorial,
            }
            result = eval(expression, {"__builtins__": {}}, safe_dict)
            return f"计算结果: {expression} = {result}"
        except Exception as e:
            return f"计算出错: {str(e)}。请检查表达式是否正确。"
