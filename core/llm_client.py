"""
LLM 客户端封装 — 负责与大语言模型 API 通信（A负责）。

支持:
- OpenAI 官方 API
- OpenAI 兼容 API（如 DeepSeek、vLLM、Ollama 等）
- 自动重试（网络错误、超时等）
- 异常处理

用法:
    client = LLMClient(api_key="sk-xxx", model="gpt-4o-mini")
    response = client.chat(messages=[...])
"""

import time
import httpx
from typing import Any, Dict, List, Optional
from openai import OpenAI
from config import config


class LLMClient:
    """
    LLM API 调用封装。

    职责：
    1. 封装 OpenAI SDK 调用
    2. 错误分类处理（可重试 vs 不可重试）
    3. 指数退避重试
    4. 支持自定义 base_url（兼容 DeepSeek、Ollama 等）
    """

    # 可重试的 HTTP 状态码
    RETRYABLE_STATUS = {429, 500, 502, 503, 504}

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        timeout: Optional[int] = None,
        max_retries: Optional[int] = None,
        retry_delay: Optional[float] = None,
        proxy: Optional[str] = None,
    ):
        self.api_key = api_key or config.OPENAI_API_KEY
        self.base_url = base_url or config.OPENAI_BASE_URL
        self.model = model or config.MODEL_NAME
        self.temperature = temperature if temperature is not None else config.TEMPERATURE
        self.timeout = timeout or config.LLM_TIMEOUT
        self.max_retries = max_retries or config.MAX_RETRIES
        self.retry_delay = retry_delay or config.RETRY_DELAY
        self.proxy = proxy or config.HTTP_PROXY

        # 构建 httpx 客户端（支持代理）
        http_client_kwargs = {"timeout": self.timeout}
        if self.proxy:
            http_client_kwargs["proxy"] = self.proxy
        http_client = httpx.Client(**http_client_kwargs)

        self._client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            http_client=http_client,
        )

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        model: Optional[str] = None,
    ) -> str:
        """
        发送消息给 LLM 并返回文本响应。

        Args:
            messages: 消息列表 [{"role": "system/user/assistant", "content": "..."}]
            temperature: 温度参数（None 则使用默认值）
            model: 模型名（None 则使用默认值）

        Returns:
            LLM 的文本响应

        Raises:
            RuntimeError: 所有重试都失败后抛出
        """
        last_error = None

        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.chat.completions.create(
                    model=model or self.model,
                    messages=messages,
                    temperature=temperature if temperature is not None else self.temperature,
                )
                content = response.choices[0].message.content
                if content is None:
                    raise RuntimeError("LLM 返回空内容")
                return content.strip()

            except Exception as e:
                last_error = e
                error_type = type(e).__name__
                error_msg = str(e)

                # 判断是否可以重试
                retryable = self._is_retryable(e)

                if attempt < self.max_retries and retryable:
                    wait = self.retry_delay * (2 ** attempt)  # 指数退避
                    if config.VERBOSE:
                        print(f"  [LLM] {error_type}: {error_msg[:100]}, "
                              f"{wait:.1f}s 后重试 (第{attempt+1}次)...")
                    time.sleep(wait)
                else:
                    # 不可重试或达到最大重试次数
                    if config.VERBOSE:
                        print(f"  [LLM] 调用失败 ({error_type}): {error_msg[:200]}")
                    break

        raise RuntimeError(
            f"LLM 调用失败（已重试 {self.max_retries} 次）: {last_error}"
        )

    def chat_stream(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        model: Optional[str] = None,
    ):
        """
        流式调用 LLM，逐 token yield 文本内容。

        Args:
            同 chat()

        Yields:
            每个 content delta 文本段

        Raises:
            RuntimeError: 所有重试都失败后抛出（无任何 token 产出时）
        """
        last_error = None

        for attempt in range(self.max_retries + 1):
            try:
                stream = self._client.chat.completions.create(
                    model=model or self.model,
                    messages=messages,
                    temperature=temperature if temperature is not None else self.temperature,
                    stream=True,
                )
                for chunk in stream:
                    if chunk.choices and chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
                return  # 流式完成

            except Exception as e:
                last_error = e
                error_type = type(e).__name__
                error_msg = str(e)

                retryable = self._is_retryable(e)

                if attempt < self.max_retries and retryable:
                    wait = self.retry_delay * (2 ** attempt)
                    if config.VERBOSE:
                        print(f"  [LLM] Stream error {error_type}: {error_msg[:100]}, "
                              f"{wait:.1f}s 后重试 (第{attempt+1}次)...")
                    time.sleep(wait)
                else:
                    if config.VERBOSE:
                        print(f"  [LLM] Stream 调用失败 ({error_type}): {error_msg[:200]}")
                    break

        raise RuntimeError(
            f"LLM stream 调用失败（已重试 {self.max_retries} 次）: {last_error}"
        )


    def _is_retryable(self, error: Exception) -> bool:
        """判断错误是否可重试"""
        error_str = str(error).lower()

        # 网络相关错误
        network_keywords = [
            "timeout", "connection", "connect", "network",
            "reset", "refused", "unreachable", "socket",
        ]
        if any(kw in error_str for kw in network_keywords):
            return True

        # OpenAI SDK 状态码错误
        if hasattr(error, "status_code"):
            return getattr(error, "status_code") in self.RETRYABLE_STATUS

        # API 返回的 rate limit / server error
        if "429" in error_str or "rate" in error_str:
            return True
        if any(f" {code} " in error_str or error_str.startswith(str(code))
               for code in [500, 502, 503, 504]):
            return True

        return False
