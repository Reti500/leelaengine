from __future__ import annotations

import json

import httpx
import pytest

from leela_sdk import (
    AsyncLeelaClient,
    LeelaAuthError,
    LeelaClient,
    LeelaConfigError,
    LeelaQuotaError,
    LeelaRateLimitError,
    LeelaValidationError,
)


def _json_response(
    body: object,
    status_code: int = 200,
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    return httpx.Response(status_code, json=body, headers=headers)


def test_sync_rejects_invalid_keys() -> None:
    with pytest.raises(LeelaConfigError):
        LeelaClient("   ")
    with pytest.raises(LeelaConfigError):
        LeelaClient("lk_pub_12345")


def test_sync_invoke_defaults_and_overrides() -> None:
    recorded: list[tuple[str, dict[str, object], str | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        recorded.append((str(request.url), body, request.headers.get("x-api-key")))
        return _json_response({"trace_id": "trc_1", "summary": "En camino", "total_tokens": 1800})

    transport = httpx.MockTransport(handler)
    with LeelaClient(
        "lk_live_test",
        base_url="https://api.example.com///",
        transport=transport,
    ) as client:
        reply = client.agents.invoke(
            "Estatus PED-1",
            agent_id="soporte-pedidos",
            session_id="usr_42",
        )
        assert reply["summary"] == "En camino"
        assert recorded[0][0] == "https://api.example.com/api/v1/agents/invoke"
        assert recorded[0][2] == "lk_live_test"
        assert recorded[0][1]["enable_google_search"] is False
        assert recorded[0][1]["enable_session_memory"] is True

        client.agents.invoke(
            "Noticias de hoy",
            enable_google_search=True,
            session_id="usr_42",
            history=[{"role": "user", "content": "Hola"}],
        )
        assert recorded[1][1]["enable_google_search"] is True
        assert "enable_session_memory" not in recorded[1][1]


def test_sync_stream_and_all_resources() -> None:
    calls: list[tuple[str, str | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((f"{request.method} {request.url}", request.headers.get("idempotency-key")))
        if request.url.path == "/api/v1/agents/stream":
            sse_body = (
                'event: step\ndata: {"agent_name":"RAG","status":"ok"}\n\n'
                'event: run_complete\ndata: {"summary":"Listo"}\n\n'
            )
            return httpx.Response(
                200,
                content=sse_body.encode("utf-8"),
                headers={"Content-Type": "text/event-stream"},
            )
        if request.url.path == "/api/v1/rag/documents" and request.method == "GET":
            return _json_response([])
        return _json_response({"ok": True})

    with LeelaClient(
        "lk_live_all",
        base_url="https://api.example.com",
        transport=httpx.MockTransport(handler),
    ) as client:
        events = list(client.agents.stream("Hola"))
        assert [(e.event, e.data) for e in events] == [
            ("step", {"agent_name": "RAG", "status": "ok"}),
            ("run_complete", {"summary": "Listo"}),
        ]

        client.agents.confirm_action(action_id="act_1", approved=True, approver_note="OK")
        client.agents.clear_session("usr 42")
        client.rag.ingest(title="Manual", content="Contenido suficiente para indexar.")
        client.rag.query("politica de devolucion", namespace="usr_42")
        client.rag.list_documents(namespace="usr_42", include_global=True)
        client.rag.delete_document("doc_1")
        client.workflows.enqueue("wf_1", prompt="Procesar", idempotency_key="idem_42")
        client.workflows.batch("wf_1", tasks=[{"prompt": "A"}, {"prompt": "B"}])
        client.workflows.get_task("tsk_1")
        client.workflows.get_batch("bat_1")
        client.models.list()
        client.best_practices.get("en")

    assert calls == [
        ("POST https://api.example.com/api/v1/agents/stream", None),
        ("POST https://api.example.com/api/v1/agents/confirm-action", None),
        ("DELETE https://api.example.com/api/v1/agents/sessions/usr%2042", None),
        ("POST https://api.example.com/api/v1/rag/documents", None),
        ("POST https://api.example.com/api/v1/rag/query", None),
        (
            "GET https://api.example.com/api/v1/rag/documents?namespace=usr_42&include_global=true",
            None,
        ),
        ("DELETE https://api.example.com/api/v1/rag/documents/doc_1", None),
        ("POST https://api.example.com/api/v1/workflows/wf_1/enqueue", "idem_42"),
        ("POST https://api.example.com/api/v1/workflows/wf_1/batch", None),
        ("GET https://api.example.com/api/v1/tasks/tsk_1", None),
        ("GET https://api.example.com/api/v1/tasks/batches/bat_1", None),
        ("GET https://api.example.com/api/v1/models", None),
        ("GET https://api.example.com/api/v1/best-practices?lang=en", None),
    ]


def test_sync_error_mapping() -> None:
    cases = [
        (401, LeelaAuthError, None),
        (402, LeelaQuotaError, None),
        (429, LeelaRateLimitError, {"Retry-After": "12"}),
        (400, LeelaValidationError, None),
    ]
    for status_code, exc_type, headers in cases:
        def handler(
            _request: httpx.Request,
            _code: int = status_code,
            _headers: dict[str, str] | None = headers,
        ) -> httpx.Response:
            return _json_response({"detail": f"err-{_code}"}, _code, _headers)

        with LeelaClient("lk_live_err", transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(exc_type) as exc_info:
                client.models.list()
            if isinstance(exc_info.value, LeelaRateLimitError):
                assert exc_info.value.retry_after_seconds == 12


async def test_async_client_parity() -> None:
    with pytest.raises(LeelaConfigError):
        AsyncLeelaClient("lk_pub_forbidden")

    calls: list[str] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        calls.append(f"{request.method} {request.url.path}")
        if request.url.path == "/api/v1/agents/stream":
            sse_body = 'event: run_complete\ndata: {"summary":"Async OK"}\n\n'
            return httpx.Response(
                200,
                content=sse_body.encode("utf-8"),
                headers={"Content-Type": "text/event-stream"},
            )
        return _json_response({"summary": "OK"})

    async with AsyncLeelaClient(
        "lk_live_async",
        base_url="https://api.example.com",
        transport=httpx.MockTransport(handler),
    ) as client:
        res = await client.agents.invoke("Hola", session_id="s1")
        assert res["summary"] == "OK"
        events = [evt async for evt in client.agents.stream("Hola")]
        assert len(events) == 1
        assert events[0].event == "run_complete"
        assert events[0].data == {"summary": "Async OK"}
        await client.workflows.enqueue("wf_1", prompt="Run", idempotency_key="k1")
        await client.rag.query("q")
        await client.models.list()
        await client.best_practices.get("es")

    assert calls == [
        "POST /api/v1/agents/invoke",
        "POST /api/v1/agents/stream",
        "POST /api/v1/workflows/wf_1/enqueue",
        "POST /api/v1/rag/query",
        "GET /api/v1/models",
        "GET /api/v1/best-practices",
    ]


def test_sync_human_handoff_endpoints() -> None:
    calls: list[tuple[str, dict[str, object] | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = (
            json.loads(request.content.decode("utf-8"))
            if request.content
            else None
        )
        calls.append((f"{request.method} {request.url}", body))
        return _json_response(
            {
                "sessions": [],
                "count": 0,
                "session_id": "ses/1",
                "is_ai_paused": True,
                "delivered_to_channel": True,
                "session": {"session_id": "ses/1", "is_ai_paused": True, "messages": []},
            }
        )

    with LeelaClient(
        "lk_live_hh",
        base_url="https://api.example.com",
        transport=httpx.MockTransport(handler),
    ) as client:
        client.agents.list_paused_sessions(limit=25, project_id="prj_1")
        client.agents.get_session_state("ses/1", project_id="prj_1")
        client.agents.pause_session(
            "ses/1",
            duration_minutes=45,
            reason="vip",
            assigned_to="op_1",
            project_id="prj_1",
        )
        client.agents.send_human_reply(
            "ses/1",
            "Hola, soy Carlos.",
            sender_name="Carlos",
            project_id="prj_1",
        )
        client.agents.resume_session("ses/1", project_id="prj_1")

    assert [c[0] for c in calls] == [
        "GET https://api.example.com/api/v1/agents/sessions/paused?limit=25&project_id=prj_1",
        "GET https://api.example.com/api/v1/agents/sessions/ses%2F1/state?project_id=prj_1",
        "POST https://api.example.com/api/v1/agents/sessions/ses%2F1/pause?project_id=prj_1",
        "POST https://api.example.com/api/v1/agents/sessions/ses%2F1/human-reply?project_id=prj_1",
        "POST https://api.example.com/api/v1/agents/sessions/ses%2F1/resume?project_id=prj_1",
    ]
    assert calls[2][1] == {"duration_minutes": 45, "reason": "vip", "assigned_to": "op_1"}
    assert calls[3][1] == {"message": "Hola, soy Carlos.", "sender_name": "Carlos"}


async def test_async_human_handoff_endpoints() -> None:
    calls: list[str] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        calls.append(f"{request.method} {request.url.path}")
        return _json_response({"sessions": [], "count": 0, "is_ai_paused": True})

    async with AsyncLeelaClient(
        "lk_live_hh_async",
        base_url="https://api.example.com",
        transport=httpx.MockTransport(handler),
    ) as client:
        await client.agents.list_paused_sessions(project_id="prj_1")
        await client.agents.get_session_state("ses_1")
        await client.agents.pause_session("ses_1", reason="support")
        await client.agents.send_human_reply("ses_1", "Hola", sender_name="Ana")
        await client.agents.resume_session("ses_1")

    assert calls == [
        "GET /api/v1/agents/sessions/paused",
        "GET /api/v1/agents/sessions/ses_1/state",
        "POST /api/v1/agents/sessions/ses_1/pause",
        "POST /api/v1/agents/sessions/ses_1/human-reply",
        "POST /api/v1/agents/sessions/ses_1/resume",
    ]
