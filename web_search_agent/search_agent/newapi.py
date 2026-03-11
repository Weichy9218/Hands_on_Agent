from __future__ import annotations

from typing import Any

from search_agent.config import normalize_base_url
from search_agent.http import JsonHttpClient


DEFAULT_MODEL_FALLBACK = "gpt-4.1"
PREFERRED_MODELS = [
    "gpt-4.1",
    "gpt-4.1-mini",
    "gpt-4o",
    "gpt-4o-mini",
    "deepseek-chat",
    "claude-3-7-sonnet",
    "gemini-2.0-flash",
]


class NewApiClient:
    def __init__(self, http_client: JsonHttpClient, *, api_key: str, base_url: str) -> None:
        self.http_client = http_client
        self.api_key = api_key
        self.base_url = normalize_base_url(base_url)

    def resolve_model(self, requested_model: str | None) -> str:
        if requested_model:
            return requested_model

        model_ids = self.list_models()
        if not model_ids:
            return DEFAULT_MODEL_FALLBACK
        return self._choose_model(model_ids)

    def list_models(self) -> list[str]:
        response = self.http_client.request_json(
            "GET",
            f"{self.base_url}/models",
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=30,
        )
        data = response.get("data")
        if not isinstance(data, list):
            return []

        model_ids: list[str] = []
        for item in data:
            model_id = item.get("id")
            if isinstance(model_id, str) and model_id:
                model_ids.append(model_id)
        return model_ids

    def create_chat_completion(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        return self.http_client.request_json(
            "POST",
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            payload={
                "model": model,
                "messages": messages,
                "tools": tools,
                "tool_choice": "auto",
                "parallel_tool_calls": False,
                "temperature": temperature,
            },
        )

    def _choose_model(self, model_ids: list[str]) -> str:
        id_set = set(model_ids)
        for candidate in PREFERRED_MODELS:
            if candidate in id_set:
                return candidate

        for model_id in model_ids:
            lowered = model_id.lower()
            if any(token in lowered for token in ("gpt", "deepseek", "claude", "gemini", "glm", "qwen")):
                return model_id

        return model_ids[0]
