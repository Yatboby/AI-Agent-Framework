"""
全局配置文件 — 集中管理所有配置项，方便修改和调试。

支持两种配置方式（优先级从高到低）：
1. 环境变量（命令行 set）
2. .env 文件（推荐，放在项目根目录）
"""

import os
from pathlib import Path

# 自动加载 .env 文件
_env_path = Path(__file__).parent / ".env"
if _env_path.exists():
    with open(_env_path, "r", encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _key, _, _val = _line.partition("=")
                _key, _val = _key.strip(), _val.strip().strip('"').strip("'")
                if _key not in os.environ:  # 不覆盖已有的环境变量
                    os.environ[_key] = _val


class Config:
    """Agent 框架全局配置"""

    # ====== LLM 配置 ======
    # API 类型: "openai" | "openai_compatible" (如 vLLM/Ollama 等兼容服务)
    LLM_API_TYPE = os.getenv("AGENT_API_TYPE", "openai")

    # OpenAI API Key（也支持通过环境变量设置）
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "sk-your-api-key-here")

    # API 基础 URL（使用 OpenAI 兼容代理时可修改）
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

    # 模型名称: gpt-4o / gpt-4o-mini / gpt-3.5-turbo / deepseek-chat 等
    MODEL_NAME = os.getenv("AGENT_MODEL", "gpt-4o-mini")

    # ====== Agent 循环配置 ======
    # 最大思考-行动循环次数（防止死循环）
    MAX_LOOPS = int(os.getenv("AGENT_MAX_LOOPS", "10"))

    # LLM 调用超时时间（秒）
    LLM_TIMEOUT = int(os.getenv("AGENT_LLM_TIMEOUT", "60"))

    # LLM 调用最大重试次数
    MAX_RETRIES = int(os.getenv("AGENT_MAX_RETRIES", "3"))

    # 重试间隔（秒）
    RETRY_DELAY = float(os.getenv("AGENT_RETRY_DELAY", "1.0"))

    # ====== 上下文管理 ======
    # 最大上下文 token 数（gpt-4o-mini 是 128K，这里保守设 8K）
    MAX_CONTEXT_TOKENS = int(os.getenv("AGENT_MAX_CONTEXT_TOKENS", "8000"))

    # 单条消息最大保留 token 数
    MAX_MESSAGE_TOKENS = int(os.getenv("AGENT_MAX_MESSAGE_TOKENS", "2000"))

    # ====== 网络配置 ======
    # HTTP 代理（国内访问 DeepSeek/OpenAI 需要）
    # 例如: "http://127.0.0.1:7890"（Clash）或 "http://127.0.0.1:10809"（V2Ray）
    HTTP_PROXY = os.getenv("AGENT_HTTP_PROXY", "")

    # ====== 输出配置 ======
    # 温度参数（0=确定性，1=创造性）
    TEMPERATURE = float(os.getenv("AGENT_TEMPERATURE", "0.0"))

    # 是否显示详细日志
    VERBOSE = os.getenv("AGENT_VERBOSE", "true").lower() in ("true", "1", "yes")


config = Config()
