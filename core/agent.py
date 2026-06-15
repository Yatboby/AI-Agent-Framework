"""
Agent 核心引擎 — ReAct 思考-行动循环（A负责，整个框架的核心）。

这是整个 AI Agent 框架的大脑，负责：
1. 维护 ReAct 循环：Thought → Action → Observation → ... → Final Answer
2. 调用 LLM、解析输出、执行工具、整合结果
3. 异常处理与重试
4. 循环终止条件判断

整个决策闭环流程:

  ┌─────────────────────────────────────────────┐
  │                                             │
  │  用户输入 ──→ LLM 推理 ──→ 解析输出         │
  │                ↑              ↓             │
  │                │      ┌── Action? ──→ 执行工具
  │                │      │                    ↓
  │                │      └── Final Answer?   工具结果
  │                │              ↓             │
  │                ←──── 追加到 messages ────────┘
  │                           ↓
  │                      返回给用户
  └─────────────────────────────────────────────┘
"""

import json
import re
from typing import Any, Dict, List, Optional, Tuple
from config import config
from core.llm_client import LLMClient
from core.tool_manager import ToolManager
from prompts.react_prompt import build_system_prompt


class Agent:
    """
    AI Agent — 基于 ReAct 范式的智能代理。

    使用方式:
        agent = Agent(llm_client, tool_manager)
        agent.register_tool(calculator)
        agent.register_tool(weather)
        result = agent.run("帮我查北京天气并算一下体感温度")
    """

    def __init__(
        self,
        llm_client: LLMClient,
        tool_manager: ToolManager,
        max_loops: Optional[int] = None,
        verbose: Optional[bool] = None,
    ):
        self.llm = llm_client
        self.tools = tool_manager
        self.max_loops = max_loops or config.MAX_LOOPS
        self.verbose = verbose if verbose is not None else config.VERBOSE

        # 对话历史 — 运行时维护（B 负责，A 在核心循环中集成）
        self.messages: List[Dict[str, str]] = []

    # ============ 工具注册（委托给 ToolManager） ============

    def register_tool(self, tool) -> None:
        """注册一个工具到 Agent"""
        self.tools.register(tool)

    # ============ 主循环 ============

    def run(self, user_input: str) -> str:
        """
        运行 ReAct 循环，处理用户输入。

        Args:
            user_input: 用户的自然语言指令

        Returns:
            Agent 的最终回复
        """
        # 初始化本轮对话
        self._init_conversation(user_input)

        if self.verbose:
            print(f"\n{'='*60}")
            print(f"🚀 Agent 启动")
            print(f"📝 用户输入: {user_input}")
            print(f"🔧 可用工具: {', '.join(self.tools.list_tools())}")
            print(f"🔄 最大循环次数: {self.max_loops}")
            print(f"{'='*60}")

        # ReAct 主循环
        for loop_idx in range(1, self.max_loops + 1):
            if self.verbose:
                print(f"\n--- 第 {loop_idx}/{self.max_loops} 轮 ---")

            # Step 1: 调用 LLM
            llm_output = self._safe_llm_call()
            if llm_output is None:
                return self._fallback_response("LLM 调用失败")

            if self.verbose:
                print(f"🤖 LLM 输出:\n{llm_output}\n")

            # Step 2: 解析 LLM 输出
            parsed = self._parse_output(llm_output)

            # Step 3: 根据解析结果分支处理
            if parsed["type"] == "action":
                # 3a. 有工具调用 → 执行工具 → 追加观察结果 → 继续循环
                if self.verbose:
                    print(f"🔧 调用工具: {parsed['tool_name']}")
                    print(f"📋 参数: {json.dumps(parsed['tool_args'], ensure_ascii=False)}")

                tool_result = self.tools.execute(parsed["tool_name"], parsed["tool_args"])

                if self.verbose:
                    result_preview = tool_result[:200] + "..." if len(tool_result) > 200 else tool_result
                    print(f"📤 工具返回:\n{result_preview}")

                # 追加工具结果到对话
                self.messages.append({
                    "role": "user",
                    "content": f"Observation: {tool_result}"
                })

            elif parsed["type"] == "final_answer":
                # 3b. 最终回答 → 返回给用户
                if self.verbose:
                    print(f"✅ 任务完成（共 {loop_idx} 轮）")

                # 追加到历史
                self.messages.append({
                    "role": "assistant",
                    "content": parsed["content"]
                })

                return parsed["content"]

            else:
                # 3c. 解析失败 → 提示 LLM 修正格式
                if self.verbose:
                    print("⚠️ 无法解析 LLM 输出，提示修正...")

                # 附带解析失败原因，帮助 LLM 自纠正
                reason = parsed.get("reason", "输出格式不符合要求。")
                self.messages.append({
                    "role": "user",
                    "content": (
                        f"你的输出格式不正确: {reason}\n"
                        "请严格按照以下格式之一输出:\n"
                        "1. 如果需要调用工具: Thought: ...\nAction: ```json\n{...}\n```\n"
                        "2. 如果可以回答: Thought: ...\nFinal Answer: ...\n"
                        "请重新输出。"
                    )
                })

        # 达到最大循环数 → 强制 LLM 总结
        if self.verbose:
            print(f"⚠️ 达到最大循环数 {self.max_loops}，强制总结...")

        return self._force_final_answer()
    def run_stream(self, user_input: str):
        """
        Streaming 版本的 run()。
        与 run() 使用相同的 ReAct 循环，但在最终输出时流式 yield 文本。

        在正常 ReAct 循环中：
        - LLM 调用是同步的（需要完整输出才能决定下一步）
        - 一旦得到 Final Answer，立即 yield 完整内容
        
        当达到 max_loops 时：
        - 使用 chat_stream() 逐 token yield 最终生成的结果

        Yields:
            str: 逐步累积的响应文本
        """
        self._init_conversation(user_input)

        for loop_idx in range(1, self.max_loops + 1):
            llm_output = self._safe_llm_call()
            if llm_output is None:
                yield self._fallback_response("LLM 调用失败")
                return

            parsed = self._parse_output(llm_output)

            if parsed["type"] == "action":
                tool_result = self.tools.execute(parsed["tool_name"], parsed["tool_args"])
                self.messages.append({
                    "role": "user",
                    "content": f"Observation: {tool_result}"
                })

            elif parsed["type"] == "final_answer":
                self.messages.append({
                    "role": "assistant",
                    "content": parsed["content"]
                })
                # 模拟流式输出：逐块 yield 已有文本，让 UI 呈现逐步生成的效果
                text = parsed["content"]
                if not text:
                    return
                step = max(1, len(text) // 20)  # 至少分 20 块，最快 1 字符/块
                pos = step
                while pos < len(text):
                    yield text[:pos]
                    pos += step
                yield text  # 最后 yield 完整文本
                return

            else:
                self.messages.append({
                    "role": "user",
                    "content": (
                        "你的输出格式不正确。请严格按照以下格式之一输出:\n"
                        "1. 如果需要调用工具: Thought: ...\nAction: ```json\n{...}\n```\n"
                        "2. 如果可以回答: Thought: ...\nFinal Answer: ...\n"
                        "请重新输出。"
                    )
                })

        # 达到 max_loops：使用 chat_stream() 流式生成最终总结
        for partial in self._force_final_answer_stream():
            yield partial




    # ============ 对话初始化 ============

    def _init_conversation(self, user_input: str):
        """初始化本轮对话的 messages 列表"""
        tool_schemas = self.tools.get_tool_schemas()
        system_prompt = build_system_prompt(tool_schemas)

        self.messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input},
        ]

    # ============ LLM 调用与异常处理 ============

    def _safe_llm_call(self) -> Optional[str]:
        """
        安全调用 LLM，包装异常处理。

        Returns:
            LLM 输出文本，失败返回 None
        """
        try:
            return self.llm.chat(self.messages)
        except RuntimeError as e:
            if self.verbose:
                print(f"❌ LLM 调用错误: {e}")
            return None

    # ============ 输出解析 ============
    # 注意: Action 解析器属于 B 的负责范围。
    # 这里 Agent 核心循环需要用到解析结果，所以 A 先实现一版简单解析器，
    # B 可以后续替换为更健壮的实现（如正则 + JSON Schema 校验）。
    # 接口约定: _parse_output(text) → {"type": "action"|"final_answer"|"unknown", ...}

    # ============ 输出解析（B 负责完善） ============

    def _parse_output(self, text: str):
        """解析 LLM 输出，识别 Thought / Action / Final Answer。

        B 完善要点：
        1. 优先提取 Action (JSON 工具调用) 并校验工具名
        2. 再检查 Final Answer
        3. 仅有 Thought 时返回 unknown 并附详细错误原因
        4. 完全无格式时作为 final_answer 兜底
        """
        if not text or not text.strip():
            return {"type": "unknown", "reason": "empty output"}

        # 1. 尝试提取 Action
        action_result = self._extract_action(text)
        if action_result:
            return action_result

        # 2. 检查 Final Answer
        final_match = re.search(
            r'Final\s*Answer\s*[:：]\s*([\s\S]*)',
            text, re.IGNORECASE,
        )
        if final_match:
            return {
                "type": "final_answer",
                "content": final_match.group(1).strip(),
                "raw": text,
            }

        # 3. 仅有 Thought，缺少 Action/Final Answer
        thought_match = re.search(r'Thought\s*[:：]', text, re.IGNORECASE)
        if thought_match:
            after_thought = text[thought_match.end():].strip()
            reason = (
                "检测到 Thought 但缺少 Action 或 Final Answer，请补充。"
                if after_thought else
                "Thought 后无内容，请补充推理或工具调用。"
            )
            return {"type": "unknown", "reason": reason, "raw": text}

        # 4. 完全无格式，当作回答
        return {
            "type": "final_answer",
            "content": text.strip(),
            "raw": text,
        }

    def _extract_action(self, text: str):
        """从 LLM 输出中提取 Action JSON 并校验。

        B 完善要点：
        1. 大括号平衡计数匹配 JSON（支持嵌套）
        2. 修复常见 LLM 错误：尾部逗号
        3. 校验工具名是否已注册
        """
        json_str = None

        # 优先 ```json ... ``` 代码块
        m = re.search(r'```json\s*\n?(.+?)\n?\s*```', text, re.DOTALL)
        if m:
            candidate = m.group(1).strip()
            if candidate.startswith("{"):
                json_str = self._balance_braces(candidate)

        # 其次 ``` ... ``` 代码块
        if json_str is None:
            m = re.search(r'```\s*\n?(\{.+?)\n?\s*```', text, re.DOTALL)
            if m:
                json_str = self._balance_braces(m.group(1).strip())

        # 再尝试 Action: 后的直接 JSON
        if json_str is None:
            m = re.search(r'Action\s*[:：]\s*(\{.*)', text, re.IGNORECASE | re.DOTALL)
            if m:
                json_str = self._balance_braces(m.group(1).strip())

        # 最后尝试文本中任何位置的 JSON 对象
        if json_str is None:
            json_str = self._balance_braces(text)

        if json_str is None:
            return None

        # 尝试修复 + 解析
        repaired = self._repair_json(json_str)
        data = None
        for candidate in (json_str, repaired):
            try:
                data = __import__("json").loads(candidate)
                break
            except __import__("json").JSONDecodeError:
                continue

        if data is None:
            return None

        tool_name = data.get("name", "")
        tool_args = data.get("args", data.get("arguments", {}))

        if not tool_name or not isinstance(tool_args, dict):
            return None

        # 校验工具名
        available = set(self.tools.list_tools())
        if tool_name not in available:
            return {
                "type": "unknown",
                "reason": (
                    f"工具 '{tool_name}' 未注册。"
                    f"可用工具: {', '.join(sorted(available))}。"
                ),
                "raw": text,
            }

        return {
            "type": "action",
            "tool_name": tool_name,
            "tool_args": tool_args,
            "raw": text,
        }

    def _balance_braces(self, text: str):
        """大括号平衡计数提取完整 JSON 对象。"""
        start = text.find("{")
        if start == -1:
            return None
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
        return None

    def _repair_json(self, json_str: str):
        """修复常见 LLM JSON 错误：移除 } 和 ] 前的尾部逗号。"""
        repaired = json_str
        repaired = re.sub(r",\s*}", "}", repaired)
        repaired = re.sub(r",\s*]", "]", repaired)
        return repaired

    def _force_final_answer(self) -> str:
        """超过最大循环数时，强制 LLM 给出最终回答"""
        self.messages.append({
            "role": "user",
            "content": (
                "你已经进行了多轮工具调用。现在请基于已有的信息，"
                "直接给出 Final Answer，不要再调用工具。"
            )
        })
        try:
            output = self.llm.chat(self.messages)
            parsed = self._parse_output(output)
            if parsed["type"] == "final_answer":
                return parsed["content"]
            return output
        except Exception:
            return self._fallback_response("\u8fbe\u5230\u6700\u5927\u5faa\u73af\u6b21\u6570\u4e14 LLM \u65e0\u6cd5\u603b\u7ed3")


    def _force_final_answer_stream(self):
        """\u6d41\u5f0f\u7248\u672c\u7684 _force_final_answer()\u3002\u4f7f\u7528 chat_stream() \u9010 token \u8f93\u51fa\u3002"""
        self.messages.append({
            "role": "user",
            "content": (
                "\u4f60\u5df2\u7ecf\u8fdb\u884c\u4e86\u591a\u8f6e\u5de5\u5177\u8c03\u7528\u3002\u73b0\u5728\u8bf7\u57fa\u4e8e\u5df2\u6709\u7684\u4fe1\u606f\uff0c"
                "\u76f4\u63a5\u7ed9\u51fa Final Answer\uff0c\u4e0d\u8981\u518d\u8c03\u7528\u5de5\u5177\u3002"
            )
        })
        collected = ""
        try:
            for token in self.llm.chat_stream(self.messages):
                collected += token
                yield collected
        except Exception:
            yield self._fallback_response("\u8fbe\u5230\u6700\u5927\u5faa\u73af\u6b21\u6570\u4e14 LLM \u65e0\u6cd5\u603b\u7ed3")


    def _fallback_response(self, reason: str) -> str:
        """兜底回复"""
        return f"抱歉，处理您的请求时遇到问题（{reason}）。请稍后重试或简化您的问题。"

    # ============ 调试接口 ============

    def get_conversation_history(self) -> List[Dict[str, str]]:
        """获取当前对话历史（供调试和实验报告截图用）"""
        return self.messages

    def get_tool_call_log(self) -> List[Dict[str, Any]]:
        """获取工具调用日志"""
        return self.tools.get_call_log()
