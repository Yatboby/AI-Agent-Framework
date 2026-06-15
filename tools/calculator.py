"""
计算器工具 -- 支持基本数学运算。
为什么需要这个工具？LLM 本身做复杂算术容易出错，工具调用保证精度。
"""

import math
import ast
from typing import Any, Dict, Set
from .base import Tool


# ============================================================
# 安全的表达式求值器 -- 基于 AST 白名单校验，替代裸 eval()
# ============================================================

class _SafeMathVisitor(ast.NodeVisitor):
    """AST 节点白名单访问器：只放行合法的数学表达式节点类型。"""

    ALLOWED_NODES: Set[type] = {
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Call,
        ast.Name,
        ast.Constant,
        ast.Load,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.FloorDiv,
        ast.Mod,
        ast.Pow,
        ast.USub,
        ast.UAdd,
    }

    def __init__(self):
        self.allowed = True

    def generic_visit(self, node):
        if type(node) not in self.ALLOWED_NODES:
            self.allowed = False
            return
        super().generic_visit(node)

    def visit_Call(self, node):
        if type(node) not in self.ALLOWED_NODES:
            self.allowed = False
            return
        if not isinstance(node.func, ast.Name):
            self.allowed = False
            return
        for arg in node.args:
            self.visit(arg)
        for kw in node.keywords:
            self.visit(kw.value)


def _is_safe_expression(expression_str: str) -> bool:
    """通过 AST 解析 + 白名单遍历判断表达式是否安全。"""
    try:
        tree = ast.parse(expression_str, mode='eval')
    except SyntaxError:
        return False
    visitor = _SafeMathVisitor()
    visitor.visit(tree)
    return visitor.allowed


SAFE_MATH_DICT = {
    "abs": abs, "round": round, "min": min, "max": max,
    "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "asin": math.asin, "acos": math.acos, "atan": math.atan,
    "sqrt": math.sqrt, "log": math.log, "log10": math.log10,
    "log2": math.log2, "exp": math.exp, "pow": math.pow,
    "pi": math.pi, "e": math.e, "ceil": math.ceil,
    "floor": math.floor, "factorial": math.factorial,
}

MAX_EXPRESSION_LENGTH = 500


class CalculatorTool(Tool):
    """安全地执行数学表达式计算。

    实现要点：
    1. AST 白名单校验 -- 杜绝代码注入
    2. 表达式长度限制 -- 防止资源耗尽
    3. 结果类型校验 -- 确保返回数值类型
    4. 丰富错误提示 -- 区分语法错误、不支持的操作、计算错误
    """

    @property
    def name(self) -> str:
        return "calculator"

    @property
    def description(self) -> str:
        return (
            "执行数学计算。支持基本运算(+ - * / **)、"
            "三角函数(sin/cos/tan)、对数(log/log10/log2)、平方根(sqrt)、"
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
                    "description": "要计算的数学表达式，如'2 + 3 * 4'或'sqrt(144)'",
                }
            },
            "required": ["expression"],
        }

    def execute(self, expression: str = "", **kwargs) -> str:
        if not expression or not expression.strip():
            return "错误: 表达式不能为空。"

        expression = expression.strip()

        if len(expression) > MAX_EXPRESSION_LENGTH:
            return (
                f"错误: 表达式过长 ({len(expression)} 字符)，"
                f"最大允许 {MAX_EXPRESSION_LENGTH} 字符。"
                "请拆分为多个步骤计算。"
            )

        if not _is_safe_expression(expression):
            return (
                "错误: 表达式包含不被支持的操作。"
                "仅允许基本数学运算(+ - * / **)、函数调用(如 sin/sqrt)和常量(pi/e)。"
            )

        try:
            result = eval(expression, {"__builtins__": {}}, SAFE_MATH_DICT)
        except ZeroDivisionError:
            return f"错误: 除以零 -- {expression}"
        except OverflowError:
            return f"错误: 数值溢出 -- {expression}"
        except ValueError as e:
            return f"错误: 数学运算参数无效 -- {str(e)}"
        except TypeError as e:
            return f"错误: 类型错误 -- {str(e)}"
        except Exception as e:
            return f"计算出错: {str(e)}。请检查表达式是否正确。"

        if result is None:
            return "错误: 计算结果为 None，表达式可能不完整。"

        if isinstance(result, bool):
            return "错误: 表达式返回了布尔值 (True/False)，请使用数值表达式。"

        if not isinstance(result, (int, float)):
            return (
                f"错误: 计算结果类型为 {type(result).__name__}，"
                f"预期为数值(int/float)。"
            )

        if isinstance(result, float) and (math.isnan(result) or math.isinf(result)):
            return f"错误: 计算结果为 {result}，请检查表达式。"

        return f"计算结果: {expression} = {result}"
