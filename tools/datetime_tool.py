"""
日期时间工具 — 获取当前日期和时间。
LLM 训练数据有截止日期，不知道"现在"是什么时候，所以需要这个工具。
"""

from datetime import datetime
from typing import Any, Dict
from .base import Tool


class DateTimeTool(Tool):
    """获取当前日期和时间"""

    @property
    def name(self) -> str:
        return "get_datetime"

    @property
    def description(self) -> str:
        return (
            "获取当前日期和时间。"
            "不需要任何参数。"
            "返回当前的日期、时间、星期几。"
            "当用户问'今天几号'、'现在几点'、'今天星期几'时使用。"
        )

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {},
            "required": [],
        }

    def execute(self, **kwargs) -> str:
        now = datetime.now()
        weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
        return (
            f"当前日期时间:\n"
            f"  日期: {now.strftime('%Y年%m月%d日')}\n"
            f"  时间: {now.strftime('%H:%M:%S')}\n"
            f"  星期: {weekdays[now.weekday()]}"
        )
