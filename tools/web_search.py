"""
网页搜索工具 — 调用 Wikipedia API 进行真实搜索。
需要代理访问（zh.wikipedia.org 国内被墙）。
"""

from typing import Any, Dict, List
from .base import Tool

import urllib.request
import urllib.parse
import urllib.error
import json
import time
import os


def html_to_text(html: str) -> str:
    """去除 HTML 标签，保留纯文本"""
    import re
    text = re.sub(r"<[^>]+>", "", html)
    text = re.sub(r"&\w+;", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


class WebSearchTool(Tool):
    """
    维基百科搜索工具。

    工作流程：
    1. 调用 opensearch 搜索词条
    2. 用 action=query 获取文章第一段（保留括号内日期等关键信息）
    3. 格式化返回
    """

    API_URL = "https://zh.wikipedia.org/w/api.php"
    MAX_RETRIES = 2

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return (
            "在维基百科上搜索词条，获取百科知识的详细摘要。"
            "重要：query 必须是单个简短的词条名称（如 '爱因斯坦'、'Python'），"
            "绝对不要使用带空格的多词组合或完整问句。"
            "例如：想查爱因斯坦出生日期，搜 '爱因斯坦' 然后从摘要中读，"
            "而不是搜 '爱因斯坦 出生日期'（这样搜不到结果）。"
        )

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词（短词条名），如 '人工智能'、'Python'、'爱因斯坦'",
                }
            },
            "required": ["query"],
        }

    def execute(self, query: str = "", **kwargs) -> str:
        try:
            titles, _, urls = self._retry(lambda: self._search(query))

            if not titles:
                return f"未在维基百科找到与 '{query}' 相关的词条。请尝试用更简短的关键词。"

            title = titles[0]
            summary = self._retry(lambda: self._get_summary(title))
            wiki_url = urls[0] if urls else f"https://zh.wikipedia.org/wiki/{urllib.parse.quote(title)}"

            return self._format(query, title, summary, wiki_url, titles[1:])

        except urllib.error.HTTPError as e:
            if e.code == 429:
                return "维基百科请求太频繁，请等几秒再试。"
            return f"维基百科 HTTP {e.code}，请稍后重试。"
        except urllib.error.URLError as e:
            return f"维基百科连接失败（{e.reason}）。请检查代理是否开启。"
        except Exception as e:
            return f"维基百科出错: {str(e)[:150]}"

    def _retry(self, fn):
        last_err = None
        for attempt in range(self.MAX_RETRIES + 1):
            try:
                return fn()
            except (urllib.error.URLError, urllib.error.HTTPError) as e:
                last_err = e
                if attempt < self.MAX_RETRIES:
                    time.sleep(1.5)
        raise last_err

    def _api_get(self, params: dict) -> dict:
        """发送 GET 请求到 Wikipedia API（走代理）"""
        url = self.API_URL + "?" + urllib.parse.urlencode(params)
        proxy = os.getenv("WIKI_PROXY", "")
        handlers = []
        if proxy:
            handlers.append(urllib.request.ProxyHandler({"https": proxy}))
        opener = urllib.request.build_opener(*handlers)
        req = urllib.request.Request(url, headers={"User-Agent": "AI-Agent-Framework/1.0"})
        with opener.open(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _search(self, query: str) -> tuple:
        """搜索词条，返回 (titles, descriptions, urls)"""
        data = self._api_get({
            "action": "opensearch", "search": query,
            "limit": "5", "namespace": "0", "format": "json",
        })
        return (
            data[1] if len(data) > 1 else [],
            data[2] if len(data) > 2 else [],
            data[3] if len(data) > 3 else [],
        )

    def _get_summary(self, title: str) -> str:
        """
        组合两种 API 获取最佳摘要：
        1. page/summary → 解析重定向，拿到真实标题
        2. action=query → 用真实标题取完整正文（保留括号内日期）
        """
        proxy = os.getenv("WIKI_PROXY", "")
        handlers = [urllib.request.ProxyHandler({"https": proxy})] if proxy else []
        opener = urllib.request.build_opener(*handlers)

        # Step 1: page/summary → 获取重定向后的真实标题
        real_title = title
        try:
            url = f"https://zh.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title)}"
            req = urllib.request.Request(url, headers={"User-Agent": "AI-Agent-Framework/1.0"})
            with opener.open(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                real_title = data.get("title", title)
        except Exception:
            pass

        # Step 2: action=query 用真实标题取完整正文（保留括号内日期）
        try:
            data = self._api_get({
                "action": "query", "titles": real_title,
                "prop": "extracts", "exintro": "1",
                "explaintext": "1", "format": "json",
            })
            pages = data.get("query", {}).get("pages", {})
            for page in pages.values():
                text = page.get("extract", "")
                if text:
                    return text[:800] + "..." if len(text) > 800 else text
        except Exception:
            pass

        return ""

    def _format(self, query, title, summary, url, related):
        lines = [f"搜索结果 (关键词: '{query}')\n"]
        lines.append(f"【{title}】")
        lines.append(f"摘要: {summary}")
        lines.append(f"链接: {url}")
        if related:
            lines.append(f"\n相关词条: {', '.join(related[:4])}")
        lines.append("\n(数据来源: 维基百科 zh.wikipedia.org)")
        return "\n".join(lines)
