"""
对话历史管理器 — 维护 messages 列表，处理上下文长度限制（B负责）。

接口约定（A 定义，B 实现）：
- add(role, content): 添加一条消息
- get_messages(): 获取裁剪后的消息列表
- estimate_tokens(text): 估算 token 数
- trim(max_tokens): 裁剪到指定 token 数
"""

# ============================================================
# 接口骨架 — B 来实现具体逻辑
# ============================================================

from typing import Any, Dict, List, Optional
from config import config


class HistoryManager:
    """
    对话历史管理器（B 负责实现）。

    A 已经在 Agent 核心循环中预留了集成点：
    - Agent.messages 列表由 HistoryManager 维护
    - 每次追加消息后，HistoryManager 自动检查是否超出上下文限制
    - 超出限制时自动裁剪最早的消息

    B 需要实现的细节：
    1. 精确的 token 计数（推荐 tiktoken 库）
    2. 滑动窗口裁剪策略（保留 system prompt + 最近 N 轮对话）
    3. 消息去重与压缩
    """

    def __init__(
        self,
        max_tokens: Optional[int] = None,
        max_message_tokens: Optional[int] = None,
    ):
        """
        Args:
            max_tokens: 上下文窗口最大 token 数
            max_message_tokens: 单条 tool result 最大保留 token 数
        """
        self.max_tokens = max_tokens or config.MAX_CONTEXT_TOKENS
        self.max_message_tokens = max_message_tokens or config.MAX_MESSAGE_TOKENS
        self.messages: List[Dict[str, str]] = []

    def add(self, role: str, content: str) -> None:
        """添加一条消息"""
        # B: 实现时建议对过长的 tool result 做截断
        truncated = content[:self.max_message_tokens] if len(content) > self.max_message_tokens else content
        self.messages.append({"role": role, "content": truncated})

    def get_messages(self) -> List[Dict[str, str]]:
        """获取消息列表（自动裁剪到上下文限制）"""
        # B: 需要实现 token 估算和滑动窗口裁剪
        return self.messages

    def estimate_tokens(self, text: str) -> int:
        """估算文本的 token 数"""
        # B: 简单估算（中文约1.5字/token，英文约4字/token）
        #    更好的方案是用 tiktoken 精确计数
        chinese_chars = sum(1 for c in text if '一' <= c <= '鿿')
        other_chars = len(text) - chinese_chars
        return int(chinese_chars / 1.5 + other_chars / 4)

    def total_tokens(self) -> int:
        """估算全部消息的总 token 数"""
        return sum(self.estimate_tokens(m["content"]) for m in self.messages)

    def trim(self, max_tokens: Optional[int] = None) -> List[Dict[str, str]]:
        """
        裁剪消息列表到指定 token 限制。

        策略（B 实现）：
        1. 始终保留 system prompt（第一条消息）
        2. 从后往前保留最近的消息
        3. 丢弃最早的对话轮次
        """
        limit = max_tokens or self.max_tokens
        # TODO: B 实现滑动窗口裁剪逻辑
        return self.messages

    def clear(self) -> None:
        """清空历史"""
        self.messages.clear()
