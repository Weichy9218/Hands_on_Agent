from __future__ import annotations

import json
import sys
from typing import Any

from search_agent.config import clamp, parse_int
from search_agent.newapi import NewApiClient
from search_agent.prompts import build_system_prompt
from search_agent.serper import SerperClient
from search_agent.time_context import TimeContext


class SearchAgent:
    def __init__(
        self,
        *,
        llm_client: NewApiClient,
        search_client: SerperClient,
        time_context: TimeContext,
        model: str,
        verbose: bool = False,
        max_tool_rounds: int = 6,
    ) -> None:
        self.llm_client = llm_client
        self.search_client = search_client
        self.time_context = time_context
        self.model = model
        self.verbose = verbose
        self.max_tool_rounds = max_tool_rounds

    def run(self, question: str, *, max_results: int = 5) -> str:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": build_system_prompt(self.time_context)},
            {"role": "user", "content": question},
        ]

        for _ in range(self.max_tool_rounds):
            response = self.llm_client.create_chat_completion(
                model=self.model,
                messages=messages,
                tools=[self.search_client.tool_schema],
            )
            message = self._extract_message(response)
            tool_calls = message.get("tool_calls") or []

            if not tool_calls:
                content = message.get("content")
                return content.strip() if isinstance(content, str) else "模型没有返回文本内容。"

            messages.append(
                {
                    "role": "assistant",
                    "content": message.get("content") or "",
                    "tool_calls": tool_calls,
                }
            )

            for tool_call in tool_calls:
                messages.append(self._run_tool_call(tool_call, question, max_results))

        raise RuntimeError("工具调用轮数超过上限，已中止。")

    def _extract_message(self, response: dict[str, Any]) -> dict[str, Any]:
        choices = response.get("choices")
        if not isinstance(choices, list) or not choices:
            raise RuntimeError(f"模型返回结构异常：{json.dumps(response, ensure_ascii=False)[:800]}")
        message = choices[0].get("message")
        return message if isinstance(message, dict) else {}

    def _run_tool_call(
        self,
        tool_call: dict[str, Any],
        question: str,
        max_results: int,
    ) -> dict[str, Any]:
        function_info = tool_call.get("function") or {}
        name = function_info.get("name")
        raw_arguments = function_info.get("arguments") or "{}"
        arguments = self._parse_tool_arguments(raw_arguments)

        if self.verbose:
            print(f"[tool] {name}: {json.dumps(arguments, ensure_ascii=False)}", file=sys.stderr)

        if name == "web_search":
            result = self.search_client.search(
                query=str(arguments.get("query", question)),
                count=clamp(parse_int(arguments.get("count"), max_results), 1, 10),
                gl=self._string_or_none(arguments.get("gl")),
                hl=self._string_or_none(arguments.get("hl")),
            )
        else:
            result = {"error": f"未知工具：{name}"}

        return {
            "role": "tool",
            "tool_call_id": tool_call.get("id"),
            "content": json.dumps(result, ensure_ascii=False),
        }

    def _parse_tool_arguments(self, raw_arguments: str) -> dict[str, Any]:
        try:
            parsed = json.loads(raw_arguments)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}

    def _string_or_none(self, value: Any) -> str | None:
        if isinstance(value, str) and value.strip():
            return value.strip()
        return None
