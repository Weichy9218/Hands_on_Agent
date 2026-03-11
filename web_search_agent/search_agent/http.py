from __future__ import annotations

import json
from typing import Any
from urllib import error, request


class ApiRequestError(RuntimeError):
    def __init__(
        self,
        *,
        method: str,
        url: str,
        status_code: int | None = None,
        detail: str,
    ) -> None:
        self.method = method
        self.url = url
        self.status_code = status_code
        self.detail = detail

        if status_code is None:
            message = f"网络错误：{method} {url} -> {detail}"
        else:
            message = f"请求失败：{method} {url} -> HTTP {status_code}\n{detail}"
        super().__init__(message)


class JsonHttpClient:
    def request_json(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        payload: dict[str, Any] | None = None,
        timeout: int = 90,
    ) -> dict[str, Any]:
        body = None
        merged_headers = {"Content-Type": "application/json", **(headers or {})}
        if payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        req = request.Request(url=url, data=body, headers=merged_headers, method=method)
        try:
            with request.urlopen(req, timeout=timeout) as resp:
                content = resp.read().decode("utf-8")
        except error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise ApiRequestError(
                method=method,
                url=url,
                status_code=exc.code,
                detail=detail,
            ) from exc
        except error.URLError as exc:
            raise ApiRequestError(
                method=method,
                url=url,
                detail=str(exc.reason),
            ) from exc

        try:
            return json.loads(content)
        except json.JSONDecodeError as exc:
            raise ApiRequestError(
                method=method,
                url=url,
                detail=f"接口没有返回合法 JSON：{content[:500]}",
            ) from exc
