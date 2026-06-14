"""
工具基类 — 所有工具都继承这个类。
每个工具需要提供 name, description, parameters(JSON Schema) 和一个 execute 方法。
"""

from abc import ABC, abstractmethod
from typing import Any, Dict


class Tool(ABC):
    """工具抽象基类"""

    @property
    @abstractmethod
    def name(self) -> str:
        """工具名称，Agent 用这个名字来调用工具"""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """工具功能描述，会写进 Prompt 里让 LLM 知道这个工具是干什么的"""
        ...

    @property
    @abstractmethod
    def parameters(self) -> Dict[str, Any]:
        """
        工具参数的 JSON Schema 定义。
        例如: {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}
        """
        ...

    @abstractmethod
    def execute(self, **kwargs) -> str:
        """执行工具，接收参数，返回字符串结果"""
        ...

    def to_dict(self) -> Dict[str, Any]:
        """把工具信息序列化成字典，方便写入 Prompt"""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }
