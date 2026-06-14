"""
文件操作工具 — 读取和写入本地文件。
演示 Agent 与本地文件系统交互的能力。
"""

import os
from typing import Any, Dict
from .base import Tool


class FileOpsTool(Tool):
    """读取和写入本地文本文件"""

    @property
    def name(self) -> str:
        return "file_operation"

    @property
    def description(self) -> str:
        return (
            "读取或写入本地文件。"
            "支持两个操作: 'read' 读取文件内容, 'write' 写入内容到文件。"
            "参数: operation 为 'read' 或 'write', "
            "filepath 为文件路径, content 为写入内容(仅 write 时需要)。"
            "例如: 读取文件 operation='read' filepath='./test.txt'"
        )

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "enum": ["read", "write"],
                    "description": "操作类型: 'read' 读取文件, 'write' 写入文件",
                },
                "filepath": {
                    "type": "string",
                    "description": "文件路径（相对或绝对路径）",
                },
                "content": {
                    "type": "string",
                    "description": "要写入的内容（仅 operation='write' 时需要）",
                },
            },
            "required": ["operation", "filepath"],
        }

    # 安全工作目录，防止 Agent 访问系统敏感文件
    SAFE_DIR = os.path.join(os.path.dirname(__file__), "..", "workspace")

    def execute(self, operation: str = "", filepath: str = "", content: str = "", **kwargs) -> str:
        # 确保安全目录存在
        os.makedirs(self.SAFE_DIR, exist_ok=True)

        # 路径安全检查：限制在 workspace 目录内
        full_path = os.path.join(self.SAFE_DIR, os.path.basename(filepath))

        try:
            if operation == "read":
                if not os.path.exists(full_path):
                    return f"错误: 文件 '{filepath}' 不存在。"
                with open(full_path, "r", encoding="utf-8") as f:
                    data = f.read()
                return f"文件 '{filepath}' 内容:\n{data}"

            elif operation == "write":
                with open(full_path, "w", encoding="utf-8") as f:
                    f.write(content)
                return f"成功写入文件 '{filepath}' ({len(content)} 字符)"

            else:
                return f"错误: 不支持的操作 '{operation}'。仅支持 'read' 和 'write'。"

        except Exception as e:
            return f"文件操作出错: {str(e)}"
