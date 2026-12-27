from __future__ import annotations

from collections.abc import AsyncIterator, Iterator, Mapping
from typing import Any
from urllib.parse import quote

import httpx

from .client import DEFAULT_BASE_URL, DEFAULT_TIMEOUT, _normalize_base_url
from .errors import LeelaConfigError, raise_for_http_error
from .sse import aiter_sse_lines, iter_sse_lines
from .types import (
    PublicChannelConfig,
    PublicChatResponse,
    PublicChatUpdatesResponse,
    StreamEvent,
)

_FORBIDDEN_PUBLIC_PREFIXES = ("lk_live_", "lk_test_", "lk_mcp_")


def _validate_public_config(
    *,
    public_key: str | None,
    channel_id: str | None,
    base_url: str,
) -> tuple[str | None, str | None]:
    cleaned_key = public_key.strip() if public_key else None
    cleaned_channel = channel_id.strip() if channel_id else None
    custom_base = base_url != DEFAULT_BASE_URL

    if cleaned_key:
        for prefix in _FORBIDDEN_PUBLIC_PREFIXES:
            if cleaned_key.startswith(prefix):
                raise LeelaConfigError(
                    f"Forbidden key prefix `{prefix}` in public chat client. "
                    "Never expose private server or MCP keys; "
                    "use a `lk_pub_` key or a backend proxy."
                )

    if not cleaned_key and not cleaned_channel and not custom_base:
        raise LeelaConfigError(
            "Provide `public_key` (`lk_pub_...`), `channel_id` (`ch_...`), "
            "or a custom proxy `base_url`."
        )

    return cleaned_key, cleaned_channel


class LeelaPublicChatClient:
    """Synchronous client for public chat channels (`/api/v1/public/*`)."""

    def __init__(
        self,
        *,
        public_key: str | None = None,
        channel_id: str | None = None,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        headers: Mapping[str, str] | None = None,
        transport: httpx.BaseTransport | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._base_url = _normalize_base_url(base_url)
        cleaned_key, cleaned_channel = _validate_public_config(
            public_key=public_key,
            channel_id=channel_id,
            base_url=self._base_url,
        )
        self._default_channel_id = cleaned_channel
        default_headers = dict(headers or {})
        default_headers.setdefault("Accept", "application/json")
        if cleaned_key:
            default_headers["X-Public-Key"] = cleaned_key
        self._owns_client = http_client is None
        self._http = http_client or httpx.Client(
            base_url=self._base_url,
            timeout=timeout,
            headers=default_headers,
            transport=transport,
        )
        self._extra_headers = default_headers if http_client is not None else None

    def get_config(self, channel_id: str | None = None) -> PublicChannelConfig:
        resolved = (channel_id or self._default_channel_id or "").strip()
        if not resolved:
            raise LeelaConfigError("`channel_id` is required to fetch public channel config.")
        path = f"/api/v1/public/channels/{quote(resolved, safe='')}/config"
        url = path if self._owns_client else f"{self._base_url}{path}"
        response = self._http.get(url, headers=self._extra_headers)
        if response.is_error:
            raise_for_http_error(response)
        return response.json()

    def send(
        self,
        prompt: str,
        *,
        visitor_id: str | None = None,
        channel_id: str | None = None,
        reset_session: bool = False,
    ) -> PublicChatResponse:
        body: dict[str, Any] = {"prompt": prompt, "reset_session": reset_session}
        if visitor_id is not None:
            body["visitor_id"] = visitor_id
        resolved_channel = channel_id or self._default_channel_id
        if resolved_channel is not None:
            body["channel_id"] = resolved_channel
        path = "/api/v1/public/chat"
        url = path if self._owns_client else f"{self._base_url}{path}"
        response = self._http.post(url, json=body, headers=self._extra_headers)
        if response.is_error:
            raise_for_http_error(response)
        return response.json()

    def get_updates(
        self,
        *,
        visitor_id: str | None = None,
        channel_id: str | None = None,
        since: str | None = None,
    ) -> PublicChatUpdatesResponse:
        params: dict[str, str] = {}
        if visitor_id is not None:
            params["visitor_id"] = visitor_id
        resolved_channel = channel_id or self._default_channel_id
        if resolved_channel is not None:
            params["channel_id"] = resolved_channel
        if since is not None:
            params["since"] = since
        path = "/api/v1/public/chat/updates"
        url = path if self._owns_client else f"{self._base_url}{path}"
        response = self._http.get(
            url, params=params or None, headers=self._extra_headers
        )
        if response.is_error:
            raise_for_http_error(response)
        return response.json()

    def stream(
        self,
        prompt: str,
        *,
        visitor_id: str | None = None,
        channel_id: str | None = None,
        reset_session: bool = False,
    ) -> Iterator[StreamEvent]:
        body: dict[str, Any] = {"prompt": prompt, "reset_session": reset_session}
        if visitor_id is not None:
            body["visitor_id"] = visitor_id
        resolved_channel = channel_id or self._default_channel_id
        if resolved_channel is not None:
            body["channel_id"] = resolved_channel
        path = "/api/v1/public/chat/stream"
        url = path if self._owns_client else f"{self._base_url}{path}"
        req_headers = dict(self._extra_headers or {})
        req_headers["Accept"] = "text/event-stream"
        with self._http.stream("POST", url, json=body, headers=req_headers) as response:
            if response.is_error:
                response.read()
                raise_for_http_error(response)
            yield from iter_sse_lines(response.iter_lines())

    def close(self) -> None:
        if self._owns_client:
            self._http.close()

    def __enter__(self) -> LeelaPublicChatClient:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


class AsyncLeelaPublicChatClient:
    """Asynchronous client for public chat channels (`/api/v1/public/*`)."""

    def __init__(
        self,
        *,
        public_key: str | None = None,
        channel_id: str | None = None,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        headers: Mapping[str, str] | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = _normalize_base_url(base_url)
        cleaned_key, cleaned_channel = _validate_public_config(
            public_key=public_key,
            channel_id=channel_id,
            base_url=self._base_url,
        )
        self._default_channel_id = cleaned_channel
        default_headers = dict(headers or {})
        default_headers.setdefault("Accept", "application/json")
        if cleaned_key:
            default_headers["X-Public-Key"] = cleaned_key
        self._owns_client = http_client is None
        self._http = http_client or httpx.AsyncClient(
            base_url=self._base_url,
            timeout=timeout,
            headers=default_headers,
            transport=transport,
        )
        self._extra_headers = default_headers if http_client is not None else None

    async def get_config(self, channel_id: str | None = None) -> PublicChannelConfig:
        resolved = (channel_id or self._default_channel_id or "").strip()
        if not resolved:
            raise LeelaConfigError("`channel_id` is required to fetch public channel config.")
        path = f"/api/v1/public/channels/{quote(resolved, safe='')}/config"
        url = path if self._owns_client else f"{self._base_url}{path}"
        response = await self._http.get(url, headers=self._extra_headers)
        if response.is_error:
            raise_for_http_error(response)
        return response.json()

    async def send(
        self,
        prompt: str,
        *,
        visitor_id: str | None = None,
        channel_id: str | None = None,
        reset_session: bool = False,
    ) -> PublicChatResponse:
        body: dict[str, Any] = {"prompt": prompt, "reset_session": reset_session}
        if visitor_id is not None:
            body["visitor_id"] = visitor_id
        resolved_channel = channel_id or self._default_channel_id
        if resolved_channel is not None:
            body["channel_id"] = resolved_channel
        path = "/api/v1/public/chat"
        url = path if self._owns_client else f"{self._base_url}{path}"
        response = await self._http.post(url, json=body, headers=self._extra_headers)
        if response.is_error:
            raise_for_http_error(response)
        return response.json()

    async def get_updates(
        self,
        *,
        visitor_id: str | None = None,
        channel_id: str | None = None,
        since: str | None = None,
    ) -> PublicChatUpdatesResponse:
        params: dict[str, str] = {}
        if visitor_id is not None:
            params["visitor_id"] = visitor_id
        resolved_channel = channel_id or self._default_channel_id
        if resolved_channel is not None:
            params["channel_id"] = resolved_channel
        if since is not None:
            params["since"] = since
        path = "/api/v1/public/chat/updates"
        url = path if self._owns_client else f"{self._base_url}{path}"
        response = await self._http.get(
            url, params=params or None, headers=self._extra_headers
        )
        if response.is_error:
            raise_for_http_error(response)
        return response.json()

    async def stream(
        self,
        prompt: str,
        *,
        visitor_id: str | None = None,
        channel_id: str | None = None,
        reset_session: bool = False,
    ) -> AsyncIterator[StreamEvent]:
        body: dict[str, Any] = {"prompt": prompt, "reset_session": reset_session}
        if visitor_id is not None:
            body["visitor_id"] = visitor_id
        resolved_channel = channel_id or self._default_channel_id
        if resolved_channel is not None:
            body["channel_id"] = resolved_channel
        path = "/api/v1/public/chat/stream"
        url = path if self._owns_client else f"{self._base_url}{path}"
        req_headers = dict(self._extra_headers or {})
        req_headers["Accept"] = "text/event-stream"
        async with self._http.stream("POST", url, json=body, headers=req_headers) as response:
            if response.is_error:
                await response.aread()
                raise_for_http_error(response)
            async for evt in aiter_sse_lines(response.aiter_lines()):
                yield evt

    async def aclose(self) -> None:
        if self._owns_client:
            await self._http.aclose()

    async def __aenter__(self) -> AsyncLeelaPublicChatClient:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.aclose()
