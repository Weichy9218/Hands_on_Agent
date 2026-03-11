from __future__ import annotations

from typing import Any

from search_agent.config import SearchConfig, clamp
from search_agent.http import JsonHttpClient
from search_agent.time_context import TimeContext


SERPER_SEARCH_URL_CANDIDATES = [
    "https://google.serper.dev/search",
    "https://serper.dev/search",
]

WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "使用 Serper Google Search API 搜索最新网页信息，并返回标题、摘要、链接和时间信息。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "要搜索的问题或关键词。",
                },
                "count": {
                    "type": "integer",
                    "description": "最多返回多少条结果，建议 3 到 8。",
                    "minimum": 1,
                    "maximum": 10,
                },
                "gl": {
                    "type": "string",
                    "description": "搜索地域，例如 us、sg、jp。",
                },
                "hl": {
                    "type": "string",
                    "description": "搜索语言，例如 zh-cn、en。",
                },
            },
            "required": ["query"],
        },
    },
}


class SerperClient:
    def __init__(
        self,
        http_client: JsonHttpClient,
        config: SearchConfig,
        time_context: TimeContext,
    ) -> None:
        self.http_client = http_client
        self.config = config
        self.time_context = time_context

    @property
    def tool_schema(self) -> dict[str, Any]:
        return WEB_SEARCH_TOOL

    def search(
        self,
        query: str,
        *,
        count: int = 5,
        gl: str | None = None,
        hl: str | None = None,
    ) -> dict[str, Any]:
        payload = {
            "q": query,
            "num": clamp(count, 1, 10),
            "gl": gl or self.config.gl,
            "hl": hl or self.config.hl,
        }
        headers = {"X-API-KEY": self.config.api_key}

        candidate_urls = [self.config.search_url] if self.config.search_url else SERPER_SEARCH_URL_CANDIDATES
        errors: list[str] = []
        response: dict[str, Any] | None = None
        used_url: str | None = None

        for url in candidate_urls:
            if not url:
                continue
            try:
                response = self.http_client.request_json(
                    "POST",
                    url,
                    headers=headers,
                    payload=payload,
                    timeout=60,
                )
                used_url = url
                break
            except Exception as exc:
                errors.append(f"{url}: {exc}")

        if response is None:
            raise RuntimeError("Serper 搜索失败：\n" + "\n".join(errors))

        return {
            "query": query,
            "retrieved_at": self.time_context.now.isoformat(),
            "time_context": self.time_context.to_dict(),
            "search_url": used_url,
            "answer_box": response.get("answerBox"),
            "knowledge_graph": response.get("knowledgeGraph"),
            "results": self._normalize_organic(response.get("organic"), count),
            "news": self._normalize_news(response.get("news"), count),
            "people_also_ask": self._normalize_people_also_ask(response.get("peopleAlsoAsk")),
            "related_searches": response.get("relatedSearches") or [],
        }

    def _normalize_organic(self, items: Any, count: int) -> list[dict[str, Any]]:
        if not isinstance(items, list):
            return []

        results: list[dict[str, Any]] = []
        for item in items[: clamp(count, 1, 10)]:
            if not isinstance(item, dict):
                continue
            results.append(
                {
                    "title": item.get("title"),
                    "url": item.get("link"),
                    "snippet": item.get("snippet"),
                    "date": item.get("date"),
                    "position": item.get("position"),
                    "attributes": item.get("attributes"),
                }
            )
        return results

    def _normalize_news(self, items: Any, count: int) -> list[dict[str, Any]]:
        if not isinstance(items, list):
            return []

        results: list[dict[str, Any]] = []
        for item in items[: clamp(count, 1, 10)]:
            if not isinstance(item, dict):
                continue
            results.append(
                {
                    "title": item.get("title"),
                    "url": item.get("link"),
                    "snippet": item.get("snippet"),
                    "date": item.get("date"),
                    "source": item.get("source"),
                }
            )
        return results

    def _normalize_people_also_ask(self, items: Any) -> list[dict[str, Any]]:
        if not isinstance(items, list):
            return []

        results: list[dict[str, Any]] = []
        for item in items[:5]:
            if not isinstance(item, dict):
                continue
            results.append(
                {
                    "question": item.get("question"),
                    "title": item.get("title"),
                    "snippet": item.get("snippet"),
                    "url": item.get("link"),
                }
            )
        return results
