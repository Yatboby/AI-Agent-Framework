'''
对话历史管理器 -- 维护 messages 列表，处理上下文长度限制。

B 负责实现：
1. 精准的 token 计数（优先 tiktoken，回退至启发式估算）
2. 滑动窗口裁剪策略（保留 system prompt + 最近 N 轮对话）
3. 自动裁剪集成：get_messages() 返回裁剪后的列表
4. 单条消息截断：过长的 tool result 自动截断
'''

from typing import Any, Dict, List, Optional
from config import config


# ---- 尝试加载 tiktoken ----
try:
    import tiktoken
    _TIKTOKEN_AVAILABLE = True
except ImportError:
    _TIKTOKEN_AVAILABLE = False


# ---- CJK 字符范围 ----
_CJK_RANGES = [
    (0x4E00, 0x9FFF),
    (0x3400, 0x4DBF),
    (0x20000, 0x2A6DF),
    (0x2A700, 0x2B73F),
    (0x2B740, 0x2B81F),
    (0x2B820, 0x2CEAF),
    (0xF900, 0xFAFF),
    (0x2F800, 0x2FA1F),
    (0x3000, 0x303F),
    (0xFF00, 0xFFEF),
    (0x3040, 0x309F),
    (0x30A0, 0x30FF),
    (0xAC00, 0xD7AF),
]


def _is_cjk(char: str) -> bool:
    cp = ord(char)
    return any(lo <= cp <= hi for lo, hi in _CJK_RANGES)


class HistoryManager:
    '''对话历史管理器。

    策略：
    - 添加消息时自动截断过长的单条内容
    - get_messages() 自动执行滑动窗口裁剪
    - 裁剪时始终保留第一条 system 消息
    - 从后向前选取最近的、能容纳的消息；过大消息被跳过而非阻塞
    - token 计数优先使用 tiktoken，不可用时回退至启发式估算
    '''

    def __init__(
        self,
        max_tokens: Optional[int] = None,
        max_message_tokens: Optional[int] = None,
    ):
        self.max_tokens = max_tokens or config.MAX_CONTEXT_TOKENS
        self.max_message_tokens = max_message_tokens or config.MAX_MESSAGE_TOKENS
        self.messages: List[Dict[str, str]] = []

        # tiktoken 编码器（懒加载）
        self._encoder = None
        if _TIKTOKEN_AVAILABLE:
            try:
                self._encoder = tiktoken.get_encoding('cl100k_base')
            except Exception:
                pass

    # ========== 消息管理 ==========

    def add(self, role: str, content: str) -> None:
        truncated = content
        if len(content) > self.max_message_tokens * 4:
            truncated = content[:self.max_message_tokens * 4]
        self.messages.append({'role': role, 'content': truncated})

    def get_messages(self) -> List[Dict[str, str]]:
        return self.trim()

    def clear(self) -> None:
        self.messages.clear()

    # ========== Token 计数 ==========

    def estimate_tokens(self, text: str) -> int:
        if self._encoder is not None:
            try:
                return len(self._encoder.encode(text))
            except Exception:
                pass

        cjk_count = sum(1 for c in text if _is_cjk(c))
        other_count = len(text) - cjk_count
        return int(cjk_count / 1.5 + other_count / 4)

    def total_tokens(self) -> int:
        return sum(self.estimate_tokens(m['content']) for m in self.messages)

    # ========== 滑动窗口裁剪 ==========

    def trim(self, max_tokens: Optional[int] = None) -> List[Dict[str, str]]:
        limit = max_tokens or self.max_tokens

        if not self.messages:
            return []

        # 始终保留 system prompt
        system_msg = self.messages[0] if self.messages[0]['role'] == 'system' else None
        system_tokens = self.estimate_tokens(system_msg['content']) if system_msg else 0

        if system_msg and system_tokens >= limit:
            self.messages = [system_msg]
            return self.messages

        remaining_budget = limit - system_tokens

        # 从后向前选取非 system 消息（过大消息被跳过而不阻塞后续消息）
        kept = []
        used = 0
        for msg in reversed(self.messages[1:] if system_msg else self.messages):
            tokens = self.estimate_tokens(msg['content'])
            if used + tokens <= remaining_budget:
                kept.append(msg)
                used += tokens
            # 过大消息直接跳过，继续尝试更早的消息

        kept.reverse()

        if system_msg:
            result = [system_msg] + kept
        else:
            result = kept

        self.messages = result
        return result
