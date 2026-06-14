"""
天气查询工具 — 模拟天气 API 调用。
实际应用中可以替换为真实的天气 API（如 OpenWeatherMap）。
这里用模拟数据演示 Agent 调用外部 API 的能力。
"""

import random
from typing import Any, Dict
from .base import Tool


class WeatherTool(Tool):
    """查询指定城市的天气信息（模拟数据）"""

    # 模拟天气数据库
    _weather_data = {
        "北京": {"temp": 28, "humidity": 45, "condition": "晴", "wind": "北风3级"},
        "上海": {"temp": 32, "humidity": 70, "condition": "多云转阴", "wind": "东南风4级"},
        "广州": {"temp": 35, "humidity": 85, "condition": "雷阵雨", "wind": "南风2级"},
        "杭州": {"temp": 30, "humidity": 65, "condition": "小雨", "wind": "东风3级"},
        "成都": {"temp": 26, "humidity": 55, "condition": "阴", "wind": "北风2级"},
        "哈尔滨": {"temp": 18, "humidity": 40, "condition": "晴", "wind": "西北风5级"},
        "深圳": {"temp": 33, "humidity": 80, "condition": "阵雨", "wind": "东南风3级"},
        "西安": {"temp": 29, "humidity": 50, "condition": "多云", "wind": "东风2级"},
        "武汉": {"temp": 31, "humidity": 72, "condition": "阴转小雨", "wind": "北风3级"},
        "南京": {"temp": 30, "humidity": 68, "condition": "多云", "wind": "东风4级"},
    }

    @property
    def name(self) -> str:
        return "get_weather"

    @property
    def description(self) -> str:
        return (
            "查询指定城市的实时天气信息。"
            "返回温度、湿度、天气状况和风力信息。"
            "参数 city 为中文城市名，如 '北京'、'上海'。"
        )

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "要查询的城市名称（中文），如 '北京'、'上海'",
                }
            },
            "required": ["city"],
        }

    def execute(self, city: str = "", **kwargs) -> str:
        if city in self._weather_data:
            w = self._weather_data[city]
            return (
                f"{city}天气: {w['condition']}\n"
                f"温度: {w['temp']}°C\n"
                f"湿度: {w['humidity']}%\n"
                f"风力: {w['wind']}"
            )
        else:
            # 模拟随机天气
            conditions = ["晴", "多云", "阴", "小雨", "中雨", "阵雨", "晴转多云"]
            temp = random.randint(15, 35)
            hum = random.randint(30, 90)
            wind = f"{random.choice(['北','南','东','西','东南','东北','西南','西北'])}风{random.randint(1,5)}级"
            return (
                f"{city}天气: {random.choice(conditions)}\n"
                f"温度: {temp}°C\n"
                f"湿度: {hum}%\n"
                f"风力: {wind}\n"
                f"(注: 该城市无精准数据，以上为模拟结果)"
            )
