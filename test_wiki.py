from tools.web_search import WebSearchTool

# 实例化工具
tool = WebSearchTool()

# 测试搜索
print("测试1：搜索'人工智能'")
result1 = tool.execute(query="人工智能")
print(result1)
print("\n" + "-"*50 + "\n")

print("测试2：搜索歧义关键词'苹果'")
result2 = tool.execute(query="苹果")
print(result2)