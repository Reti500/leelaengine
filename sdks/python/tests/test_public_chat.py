from __future__ import annotations

import json

import httpx
import pytest

from leela_sdk import (
    AsyncLeelaPublicChatClient,
    LeelaConfigError,
    LeelaPublicChatClient,
)


def test_public_chat_rejects_private_keys_and_empty_config() -> None:
    for forbidden in ("lk_live_secret", "lk_test_secret", "lk_mcp_secret"):
        with pytest.raises(LeelaConfigError):
            LeelaPublicChatClient(public_key=forbidden)
        with pytest.raises(LeelaConfigError):
            AsyncLeelaPublicChatClient(public_key=forbidden)

    with pytest.raises(LeelaConfigError):
        LeelaPublicChatClient()


def test_sync_public_chat_config_send_and_stream() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/public/channels/ch_demo/config":
            return httpx.Response(200, json={"public_id": "ch_demo", "name": "Web"})
        if request.url.path == "/api/v1/public/chat":
            assert request.headers.get("x-public-key") == "lk_pub_abc"
            body = json.loads(request.content.decode("utf-8"))
            assert body["channel_id"] == "ch_demo"
            return httpx.Response(200, json={"summary": "Hola!", "session_id": "pub_1"})
        if request.url.path == "/api/v1/public/chat/stream":
            sse_body = (
                'data: {"event":"run_start","session_id":"pub_1"}\n\n'
                'data: {"event":"answer_chunk","text":"Hola "}\n\n'
                'data: {"event":"run_complete","summary":"Hola mundo"}\n\n'
            )
            return httpx.Response(
                200,
                content=sse_body.encode("utf-8"),
                headers={"Content-Type": "text/event-stream"},
            )
        return httpx.Response(404)

    with LeelaPublicChatClient(
        public_key="lk_pub_abc",
        channel_id="ch_demo",
        base_url="https://api.example.com",
        transport=httpx.MockTransport(handler),
    ) as client:
        cfg = client.get_config()
        assert cfg["public_id"] == "ch_demo"

        reply = client.send("Hola", visitor_id="vis_1")
        assert reply["summary"] == "Hola!"

        events = list(client.stream("Saluda"))
        assert [e.event for e in events] == ["run_start", "answer_chunk", "run_complete"]
        assert events[1].data == {"event": "answer_chunk", "text": "Hola "}


async def test_async_public_chat_stream() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("x-public-key") == "lk_pub_async"
        sse_body = 'data: {"event":"run_complete","summary":"Async chat OK"}\n\n'
        return httpx.Response(
            200,
            content=sse_body.encode("utf-8"),
            headers={"Content-Type": "text/event-stream"},
        )

    async with AsyncLeelaPublicChatClient(
        public_key="lk_pub_async",
        channel_id="ch_demo",
        base_url="https://api.example.com",
        transport=httpx.MockTransport(handler),
    ) as client:
        events = [evt async for evt in client.stream("Hola")]
        assert len(events) == 1
        assert events[0].event == "run_complete"
        assert events[0].data == {"event": "run_complete", "summary": "Async chat OK"}


def test_sync_public_chat_get_updates() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(
            200,
            json={
                "session_id": "vis_9",
                "handoff_status": "human_active",
                "is_ai_paused": True,
                "messages": [
                    {
                        "id": "m1",
                        "role": "human",
                        "content": "Te atiende Ana",
                        "sender_name": "Ana",
                        "created_at": "2026-12-26T18:00:00Z",
                    }
                ],
            },
        )

    with LeelaPublicChatClient(
        public_key="lk_pub_updates",
        channel_id="ch_demo",
        base_url="https://api.example.com",
        transport=httpx.MockTransport(handler),
    ) as client:
        upd = client.get_updates(visitor_id="vis_9", since="2026-12-26T17:59:00Z")
        assert upd["is_ai_paused"] is True
        assert upd["messages"][0]["sender_name"] == "Ana"
        assert (
            seen[0]
            == "https://api.example.com/api/v1/public/chat/updates?visitor_id=vis_9&channel_id=ch_demo&since=2026-12-26T17%3A59%3A00Z"
        )


async def test_async_public_chat_get_updates() -> None:
    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "session_id": "vis_9",
                "handoff_status": "ai",
                "is_ai_paused": False,
                "messages": [],
            },
        )

    async with AsyncLeelaPublicChatClient(
        public_key="lk_pub_updates",
        channel_id="ch_demo",
        base_url="https://api.example.com",
        transport=httpx.MockTransport(handler),
    ) as client:
        upd = await client.get_updates(visitor_id="vis_9")
        assert upd["is_ai_paused"] is False
