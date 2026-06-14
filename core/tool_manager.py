"""
工具管理器 — 负责工具的注册、查找和调度（A负责）。
这是 Agent 核心循环的关键组件：Agent 解析 LLM 输出后，
通过 ToolManager 找到对应工具并执行。
"""

from typing import Any, Dict, List, Optional
from tools.base import Tool


class ToolManager:
    """
    工具注册与调度中心。

    职责：
    1. 注册/注销工具
    2. 根据名称查找工具
    3. 生成工具的 JSON Schema 列表（供 Prompt 使用）
    4. 安全地执行工具调用
    5. 记录工具调用日志（方便调试和实验报告截图）
    """

    def __init__(self):
        self._tools: Dict[str, Tool] = {}
        self._call_log: List[Dict[str, Any]] = []

    # ---- 注册与查找 ----

    def register(self, tool: Tool) -> None:
        """注册一个工具"""
        if tool.name in self._tools:
            raise ValueError(f"工具 '{tool.name}' 已注册，不能重复注册")
        self._tools[tool.name] = tool

    def unregister(self, name: str) -> None:
        """注销一个工具"""
        self._tools.pop(name, None)

    def get(self, name: str) -> Optional[Tool]:
        """根据名称获取工具"""
        return self._tools.get(name)

    def list_tools(self) -> List[str]:
        """列出所有已注册工具的名称"""
        return list(self._tools.keys())

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """
        生成所有工具的 JSON Schema 列表。
        这个列表会被嵌入到 ReAct 系统提示词中，
        让 LLM 知道有哪些工具可用、每个工具的参数格式。
        """
        return [tool.to_dict() for tool in self._tools.values()]

    # ---- 执行与调度 ----

    def execute(self, tool_name: str, tool_args: Dict[str, Any]) -> str:
        """
        根据工具名称和参数执行工具。

        Args:
            tool_name: 工具名称（LLM 输出的）
            tool_args: 工具参数字典（LLM 输出的）

        Returns:
            工具执行结果字符串

        Raises:
            ValueError: 工具不存在
        """
        tool = self.get(tool_name)
        if tool is None:
            available = ", ".join(self.list_tools())
            error_msg = (
                f"错误: 工具 '{tool_name}' 不存在。"
                f"可用工具: {available}"
            )
            self._log_call(tool_name, tool_args, error_msg, success=False)
            return error_msg

        try:
            result = tool.execute(**tool_args)
            self._log_call(tool_name, tool_args, result, success=True)
            return result
        except Exception as e:
            error_msg = f"工具 '{tool_name}' 执行出错: {str(e)}"
            self._log_call(tool_name, tool_args, error_msg, success=False)
            return error_msg

    def _log_call(self, tool_name: str, args: Dict, result: str, success: bool):
        """记录工具调用日志"""
        self._call_log.append({
            "tool": tool_name,
            "args": args,
            "result": result[:500],  # 截断过长结果
            "success": success,
        })

    def get_call_log(self) -> List[Dict[str, Any]]:
        """获取工具调用日志（供调试和实验报告用）"""
        return self._call_log

    def clear_log(self):
        """清空调用日志"""
        self._call_log.clear()
