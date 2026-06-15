# AI Agent 框架 — 从"会说话"到"能做事"

基于 **ReAct (Reasoning + Acting)** 范式的 AI 智能代理框架。

## 项目结构

```
AI-Agent-Framework/
├── core/                   # 🔧 核心模块
│   ├── agent.py            # [A] Agent 核心引擎 — ReAct 思考-行动循环
│   ├── llm_client.py       # [A] LLM API 调用封装（支持重试/异常处理）
│   ├── tool_manager.py     # [A] 工具注册与调度中心
│   └── history.py          # [B] 对话历史管理（上下文裁剪）
├── tools/                  # 🛠️ 工具集
│   ├── base.py             # [A] 工具抽象基类
│   ├── calculator.py       # [B] 数学计算器
│   ├── file_ops.py         # [B] 文件读写
│   ├── web_search.py       # [C] 网页搜索
│   ├── weather.py          # [A] 天气查询
│   └── datetime_tool.py    # [A] 日期时间
├── prompts/                # 📝 提示词
│   └── react_prompt.py     # [A] ReAct 系统提示词模板
├── ui/                     # 🖥️ 界面
│   └── gradio_app.py       # [C] Gradio Web 界面
├── config.py               # [A] 全局配置
├── main.py                 # [A] 主入口（CLI + 代码整合）
└── requirements.txt        # [A] 依赖
```

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 设置 API Key
```bash
# Windows PowerShell
$env:OPENAI_API_KEY = "sk-your-api-key-here"

# Linux / macOS
export OPENAI_API_KEY="sk-your-api-key-here"
```

### 3. 运行

**交互模式：**
```bash
python main.py
```

**单次查询：**
```bash
python main.py -q "帮我算 123*456-789 等于多少"
```

**多步推理示例：**
```bash
python main.py -q "查一下今天北京天气怎么样，如果温度超过25度就帮我算一下体感温度"
```

**使用 DeepSeek 等兼容 API：**
```bash
python main.py --base-url https://api.deepseek.com/v1 --model deepseek-chat
```

## 团队成员

| 角色 | 姓名 | 负责模块 |
|------|------|----------|
| A (组长) | 高孟尧 | 架构设计、核心循环、Prompt工程、LLM封装、工具调度、代码整合、答辩PPT |
| B | 李思远 | 计算器/文件工具、Action解析器、对话历史管理 |
| C | 应何晨 | 搜索工具、Gradio界面、测试用例、实验报告、演示视频 |
