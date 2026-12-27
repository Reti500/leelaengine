from __future__ import annotations

from collections.abc import AsyncIterator, Iterator, Mapping, Sequence
from typing import Any
from urllib.parse import quote

import httpx

from .errors import LeelaConfigError, raise_for_http_error
from .sse import aiter_sse_lines, iter_sse_lines
from .types import (
    ActionConfirmResponse,
    AgentInvokeResponse,
    BatchSummaryResponse,
    BatchTaskItem,
    BestPracticesResponse,
    ChatHistoryMessage,
    ChatSessionState,
    ChunkingStrategy,
    EnqueueBatchResponse,
    MediaAttachment,
    ModelCatalogResponse,
    PausedSessionsResponse,
    RagDocumentSummary,
    RagIngestResponse,
    RagQueryResponse,
    SessionHumanReplyResponse,
    StreamEvent,
    TaskResponse,
)

DEFAULT_BASE_URL = "https://leela.softwaregambit.com"
DEFAULT_TIMEOUT = 60.0


def _normalize_base_url(raw: str | None) -> str:
    return (raw.strip() if raw else DEFAULT_BASE_URL).rstrip("/") or DEFAULT_BASE_URL


def _validate_server_api_key(api_key: str) -> str:
    cleaned = api_key.strip()
    if not cleaned:
        raise LeelaConfigError("`api_key` is required to initialize the Leela server client.")
    if cleaned.startswith("lk_pub_"):
        raise LeelaConfigError(
            "Public keys (`lk_pub_`) cannot be used with LeelaClient / AsyncLeelaClient. "
            "Use LeelaPublicChatClient / AsyncLeelaPublicChatClient instead."
        )
    return cleaned


def _build_invoke_payload(
    *,
    prompt: str,
    agent_id: str | None = None,
    model: str | None = None,
    session_id: str | None = None,
    enable_session_memory: bool | None = None,
    session_context: Mapping[str, Any] | None = None,
    client_context: Mapping[str, Any] | None = None,
    enable_rag: bool | None = None,
    enable_realtime_tools: bool | None = None,
    require_action_confirmation: bool | None = None,
    enable_google_search: bool | None = None,
    user_lang: str | None = None,
    tenant_id: str | None = None,
    project_id: str | None = None,
    attachments: Sequence[MediaAttachment] | None = None,
    history: Sequence[ChatHistoryMessage] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "prompt": prompt,
        # Optimized default: keep web search off unless explicitly requested.
        "enable_google_search": False if enable_google_search is None else enable_google_search,
    }
    if agent_id is not None:
        payload["agent_id"] = agent_id
    if model is not None:
        payload["model"] = model
    if session_id is not None:
        payload["session_id"] = session_id
    if enable_session_memory is not None:
        payload["enable_session_memory"] = enable_session_memory
    elif session_id and not history:
        payload["enable_session_memory"] = True
    if session_context is not None:
        payload["session_context"] = dict(session_context)
    if client_context is not None:
        payload["client_context"] = dict(client_context)
    if enable_rag is not None:
        payload["enable_rag"] = enable_rag
    if enable_realtime_tools is not None:
        payload["enable_realtime_tools"] = enable_realtime_tools
    if require_action_confirmation is not None:
        payload["require_action_confirmation"] = require_action_confirmation
    if user_lang is not None:
        payload["user_lang"] = user_lang
    if tenant_id is not None:
        payload["tenant_id"] = tenant_id
    if project_id is not None:
        payload["project_id"] = project_id
    if attachments is not None:
        payload["attachments"] = list(attachments)
    if history is not None:
        payload["history"] = list(history)
    return payload


def _build_rag_ingest_payload(
    *,
    title: str,
    content: str,
    source_uri: str | None = None,
    chunking_strategy: ChunkingStrategy | None = None,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
    prepend_context_header: bool | None = None,
    tenant_id: str | None = None,
    project_id: str | None = None,
    namespace: str | None = None,
    tags: Sequence[str] | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"title": title, "content": content}
    if source_uri is not None:
        payload["source_uri"] = source_uri
    if chunking_strategy is not None:
        payload["chunking_strategy"] = chunking_strategy
    if chunk_size is not None:
        payload["chunk_size"] = chunk_size
    if chunk_overlap is not None:
        payload["chunk_overlap"] = chunk_overlap
    if prepend_context_header is not None:
        payload["prepend_context_header"] = prepend_context_header
    if tenant_id is not None:
        payload["tenant_id"] = tenant_id
    if project_id is not None:
        payload["project_id"] = project_id
    if namespace is not None:
        payload["namespace"] = namespace
    if tags is not None:
        payload["tags"] = list(tags)
    if metadata is not None:
        payload["metadata"] = dict(metadata)
    return payload


def _build_rag_query_payload(
    *,
    query: str,
    top_k: int | None = None,
    min_score: float | None = None,
    tenant_id: str | None = None,
    project_id: str | None = None,
    namespace: str | None = None,
    include_global: bool | None = None,
    tags: Sequence[str] | None = None,
    filters: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"query": query}
    if top_k is not None:
        payload["top_k"] = top_k
    if min_score is not None:
        payload["min_score"] = min_score
    if tenant_id is not None:
        payload["tenant_id"] = tenant_id
    if project_id is not None:
        payload["project_id"] = project_id
    if namespace is not None:
        payload["namespace"] = namespace
    if include_global is not None:
        payload["include_global"] = include_global
    if tags is not None:
        payload["tags"] = list(tags)
    if filters is not None:
        payload["filters"] = dict(filters)
    return payload


def _build_list_docs_params(
    *,
    namespace: str | None = None,
    include_global: bool | None = None,
    project_id: str | None = None,
    tenant_id: str | None = None,
) -> dict[str, str]:
    params: dict[str, str] = {}
    if namespace is not None:
        params["namespace"] = namespace
    if include_global is not None:
        params["include_global"] = "true" if include_global else "false"
    if project_id is not None:
        params["project_id"] = project_id
    if tenant_id is not None:
        params["tenant_id"] = tenant_id
    return params


# =====================================================================
# SYNCHRONOUS CLIENT
# =====================================================================


class _AgentsResource:
    def __init__(self, client: LeelaClient) -> None:
        self._client = client

    def invoke(
        self,
        prompt: str,
        *,
        agent_id: str | None = None,
        model: str | None = None,
        session_id: str | None = None,
        enable_session_memory: bool | None = None,
        session_context: Mapping[str, Any] | None = None,
        client_context: Mapping[str, Any] | None = None,
        enable_rag: bool | None = None,
        enable_realtime_tools: bool | None = None,
        require_action_confirmation: bool | None = None,
        enable_google_search: bool | None = None,
        user_lang: str | None = None,
        tenant_id: str | None = None,
        project_id: str | None = None,
        attachments: Sequence[MediaAttachment] | None = None,
        history: Sequence[ChatHistoryMessage] | None = None,
    ) -> AgentInvokeResponse:
        body = _build_invoke_payload(
            prompt=prompt,
            agent_id=agent_id,
            model=model,
            session_id=session_id,
            enable_session_memory=enable_session_memory,
            session_context=session_context,
            client_context=client_context,
            enable_rag=enable_rag,
            enable_realtime_tools=enable_realtime_tools,
            require_action_confirmation=require_action_confirmation,
            enable_google_search=enable_google_search,
            user_lang=user_lang,
            tenant_id=tenant_id,
            project_id=project_id,
            attachments=attachments,
            history=history,
        )
        return self._client._request_json("POST", "/api/v1/agents/invoke", json_body=body)

    def stream(
        self,
        prompt: str,
        *,
        agent_id: str | None = None,
        model: str | None = None,
        session_id: str | None = None,
        enable_session_memory: bool | None = None,
        session_context: Mapping[str, Any] | None = None,
        client_context: Mapping[str, Any] | None = None,
        enable_rag: bool | None = None,
        enable_realtime_tools: bool | None = None,
        require_action_confirmation: bool | None = None,
        enable_google_search: bool | None = None,
        user_lang: str | None = None,
        tenant_id: str | None = None,
        project_id: str | None = None,
        attachments: Sequence[MediaAttachment] | None = None,
        history: Sequence[ChatHistoryMessage] | None = None,
    ) -> Iterator[StreamEvent]:
        body = _build_invoke_payload(
            prompt=prompt,
            agent_id=agent_id,
            model=model,
            session_id=session_id,
            enable_session_memory=enable_session_memory,
            session_context=session_context,
            client_context=client_context,
            enable_rag=enable_rag,
            enable_realtime_tools=enable_realtime_tools,
            require_action_confirmation=require_action_confirmation,
            enable_google_search=enable_google_search,
            user_lang=user_lang,
            tenant_id=tenant_id,
            project_id=project_id,
            attachments=attachments,
            history=history,
        )
        yield from self._client._stream_sse("POST", "/api/v1/agents/stream", json_body=body)

    def confirm_action(
        self,
        *,
        action_id: str,
        approved: bool,
        approver_note: str | None = None,
    ) -> ActionConfirmResponse:
        body: dict[str, Any] = {"action_id": action_id, "approved": approved}
        if approver_note is not None:
            body["approver_note"] = approver_note
        return self._client._request_json("POST", "/api/v1/agents/confirm-action", json_body=body)

    def clear_session(self, session_id: str) -> dict[str, Any]:
        path = f"/api/v1/agents/sessions/{quote(session_id, safe='')}"
        return self._client._request_json("DELETE", path)

    def list_paused_sessions(
        self,
        *,
        limit: int = 50,
        project_id: str | None = None,
        tenant_id: str | None = None,
    ) -> PausedSessionsResponse:
        params: dict[str, str] = {"limit": str(limit)}
        if project_id is not None:
            params["project_id"] = project_id
        if tenant_id is not None:
            params["tenant_id"] = tenant_id
        return self._client._request_json(
            "GET", "/api/v1/agents/sessions/paused", params=params
        )

    def get_session_state(
        self,
        session_id: str,
        *,
        project_id: str | None = None,
        tenant_id: str | None = None,
    ) -> ChatSessionState:
        params = _build_list_docs_params(project_id=project_id, tenant_id=tenant_id)
        path = f"/api/v1/agents/sessions/{quote(session_id, safe='')}/state"
        return self._client._request_json("GET", path, params=params or None)

    def pause_session(
        self,
        session_id: str,
        *,
        duration_minutes: int = 30,
        reason: str | None = None,
        assigned_to: str | None = None,
        project_id: str | None = None,
        tenant_id: str | None = None,
    ) -> ChatSessionState:
        params = _build_list_docs_params(project_id=project_id, tenant_id=tenant_id)
        body: dict[str, Any] = {"duration_minutes": duration_minutes}
        if reason is not None:
            body["reason"] = reason
        if assigned_to is not None:
            body["assigned_to"] = assigned_to
        path = f"/api/v1/agents/sessions/{quote(session_id, safe='')}/pause"
        return self._client._request_json(
            "POST", path, params=params or None, json_body=body
        )

    def resume_session(
        self,
        session_id: str,
        *,
        project_id: str | None = None,
        tenant_id: str | None = None,
    ) -> ChatSessionState:
        params = _build_list_docs_params(project_id=project_id, tenant_id=tenant_id)
        path = f"/api/v1/agents/sessions/{quote(session_id, safe='')}/resume"
        return self._client._request_json("POST", path, params=params or None)

    def send_human_reply(
        self,
        session_id: str,
        message: str,
        *,
        sender_name: str | None = None,
        extend_pause_minutes: int | None = None,
        project_id: str | None = None,
        tenant_id: str | None = None,
    ) -> SessionHumanReplyResponse:
        params = _build_list_docs_params(project_id=project_id, tenant_id=tenant_id)
        body: dict[str, Any] = {"message": message}
        if sender_name is not None:
            body["sender_name"] = sender_name
        if extend_pause_minutes is not None:
            body["extend_pause_minutes"] = extend_pause_minutes
        path = f"/api/v1/agents/sessions/{quote(session_id, safe='')}/human-reply"
        return self._client._request_json(
            "POST", path, params=params or None, json_body=body
        )


class _RagResource:
    def __init__(self, client: LeelaClient) -> None:
        self._client = client

    def ingest(
        self,
        *,
        title: str,
        content: str,
        source_uri: str | None = None,
        chunking_strategy: ChunkingStrategy | None = None,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
        prepend_context_header: bool | None = None,
        tenant_id: str | None = None,
        project_id: str | None = None,
        namespace: str | None = None,
        tags: Sequence[str] | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> RagIngestResponse:
        body = _build_rag_ingest_payload(
            title=title,
            content=content,
            source_uri=source_uri,
            chunking_strategy=chunking_strategy,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            prepend_context_header=prepend_context_header,
            tenant_id=tenant_id,
            project_id=project_id,
            namespace=namespace,
            tags=tags,
            metadata=metadata,
        )
        return self._client._request_json("POST", "/api/v1/rag/documents", json_body=body)

    def query(
        self,
        query: str,
        *,
        top_k: int | None = None,
        min_score: float | None = None,
        tenant_id: str | None = None,
        project_id: str | None = None,
        namespace: str | None = None,
        include_global: bool | None = None,
        tags: Sequence[str] | None = None,
        filters: Mapping[str, Any] | None = None,
    ) -> RagQueryResponse:
        body = _build_rag_query_payload(
            query=query,
            top_k=top_k,
            min_score=min_score,
            tenant_id=tenant_id,
            project_id=project_id,
            namespace=namespace,
            include_global=include_global,
            tags=tags,
            filters=filters,
        )
        return self._client._request_json("POST", "/api/v1/rag/query", json_body=body)

    def list_documents(
        self,
        *,
        namespace: str | None = None,
        include_global: bool | None = None,
        project_id: str | None = None,
        tenant_id: str | None = None,
    ) -> list[RagDocumentSummary]:
        params = _build_list_docs_params(
            namespace=namespace,
            include_global=include_global,
            project_id=project_id,
            tenant_id=tenant_id,
        )
        return self._client._request_json("GET", "/api/v1/rag/documents", params=params or None)

    def delete_document(self, document_id: str) -> dict[str, Any]:
        path = f"/api/v1/rag/documents/{quote(document_id, safe='')}"
        return self._client._request_json("DELETE", path)


class _WorkflowsResource:
    def __init__(self, client: LeelaClient) -> None:
        self._client = client

    def enqueue(
        self,
        workflow_id: str,
        *,
        prompt: str,
        idempotency_key: str | None = None,
        parameters: Mapping[str, Any] | None = None,
        callback_url: str | None = None,
    ) -> TaskResponse:
        body: dict[str, Any] = {"prompt": prompt}
        headers: dict[str, str] = {}
        if idempotency_key is not None:
            body["idempotency_key"] = idempotency_key
            headers["Idempotency-Key"] = idempotency_key
        if parameters is not None:
            body["parameters"] = dict(parameters)
        if callback_url is not None:
            body["callback_url"] = callback_url
        path = f"/api/v1/workflows/{quote(workflow_id, safe='')}/enqueue"
        return self._client._request_json("POST", path, json_body=body, headers=headers or None)

    def batch(
        self,
        workflow_id: str,
        *,
        tasks: Sequence[BatchTaskItem],
        batch_id: str | None = None,
        callback_url: str | None = None,
    ) -> EnqueueBatchResponse:
        body: dict[str, Any] = {"tasks": list(tasks)}
        if batch_id is not None:
            body["batch_id"] = batch_id
        if callback_url is not None:
            body["callback_url"] = callback_url
        path = f"/api/v1/workflows/{quote(workflow_id, safe='')}/batch"
        return self._client._request_json("POST", path, json_body=body)

    def get_task(self, task_id: str) -> TaskResponse:
        path = f"/api/v1/tasks/{quote(task_id, safe='')}"
        return self._client._request_json("GET", path)

    def get_batch(self, batch_id: str) -> BatchSummaryResponse:
        path = f"/api/v1/tasks/batches/{quote(batch_id, safe='')}"
        return self._client._request_json("GET", path)


class _ModelsResource:
    def __init__(self, client: LeelaClient) -> None:
        self._client = client

    def list(self) -> ModelCatalogResponse:
        return self._client._request_json("GET", "/api/v1/models")


class _BestPracticesResource:
    def __init__(self, client: LeelaClient) -> None:
        self._client = client

    def get(self, lang: str = "es") -> BestPracticesResponse:
        return self._client._request_json("GET", "/api/v1/best-practices", params={"lang": lang})


class LeelaClient:
    """Synchronous server-side client for Leela Core (`lk_live_...` / `lk_test_...`)."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        headers: Mapping[str, str] | None = None,
        transport: httpx.BaseTransport | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        cleaned_key = _validate_server_api_key(api_key)
        self._base_url = _normalize_base_url(base_url)
        default_headers = dict(headers or {})
        default_headers["X-API-Key"] = cleaned_key
        default_headers.setdefault("Accept", "application/json")
        self._owns_client = http_client is None
        self._http = http_client or httpx.Client(
            base_url=self._base_url,
            timeout=timeout,
            headers=default_headers,
            transport=transport,
        )
        self._extra_headers = default_headers if http_client is not None else None

        self.agents = _AgentsResource(self)
        self.rag = _RagResource(self)
        self.workflows = _WorkflowsResource(self)
        self.models = _ModelsResource(self)
        self.best_practices = _BestPracticesResource(self)

    def _merge_headers(self, headers: Mapping[str, str] | None) -> dict[str, str]:
        merged: dict[str, str] = {}
        if self._extra_headers:
            merged.update(self._extra_headers)
        if headers:
            merged.update(headers)
        return merged

    def _request_json(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, str] | None = None,
        json_body: Any = None,
        headers: Mapping[str, str] | None = None,
    ) -> Any:
        url = path if self._owns_client else f"{self._base_url}{path}"
        response = self._http.request(
            method,
            url,
            params=params,
            json=json_body,
            headers=self._merge_headers(headers) or None,
        )
        if response.is_error:
            raise_for_http_error(response)
        if response.status_code == 204:
            return None
        return response.json()

    def _stream_sse(
        self,
        method: str,
        path: str,
        *,
        json_body: Any = None,
        headers: Mapping[str, str] | None = None,
    ) -> Iterator[StreamEvent]:
        url = path if self._owns_client else f"{self._base_url}{path}"
        req_headers = self._merge_headers(headers)
        req_headers["Accept"] = "text/event-stream"
        with self._http.stream(method, url, json=json_body, headers=req_headers) as response:
            if response.is_error:
                response.read()
                raise_for_http_error(response)
            yield from iter_sse_lines(response.iter_lines())

    def close(self) -> None:
        if self._owns_client:
            self._http.close()

    def __enter__(self) -> LeelaClient:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


# =====================================================================
# ASYNCHRONOUS CLIENT
# =====================================================================


class _AsyncAgentsResource:
    def __init__(self, client: AsyncLeelaClient) -> None:
        self._client = client

    async def invoke(
        self,
        prompt: str,
        *,
        agent_id: str | None = None,
        model: str | None = None,
        session_id: str | None = None,
        enable_session_memory: bool | None = None,
        session_context: Mapping[str, Any] | None = None,
        client_context: Mapping[str, Any] | None = None,
        enable_rag: bool | None = None,
        enable_realtime_tools: bool | None = None,
        require_action_confirmation: bool | None = None,
        enable_google_search: bool | None = None,
        user_lang: str | None = None,
        tenant_id: str | None = None,
        project_id: str | None = None,
        attachments: Sequence[MediaAttachment] | None = None,
        history: Sequence[ChatHistoryMessage] | None = None,
    ) -> AgentInvokeResponse:
        body = _build_invoke_payload(
            prompt=prompt,
            agent_id=agent_id,
            model=model,
            session_id=session_id,
            enable_session_memory=enable_session_memory,
            session_context=session_context,
            client_context=client_context,
            enable_rag=enable_rag,
            enable_realtime_tools=enable_realtime_tools,
            require_action_confirmation=require_action_confirmation,
            enable_google_search=enable_google_search,
            user_lang=user_lang,
            tenant_id=tenant_id,
            project_id=project_id,
            attachments=attachments,
            history=history,
        )
        return await self._client._request_json("POST", "/api/v1/agents/invoke", json_body=body)

    async def stream(
        self,
        prompt: str,
        *,
        agent_id: str | None = None,
        model: str | None = None,
        session_id: str | None = None,
        enable_session_memory: bool | None = None,
        session_context: Mapping[str, Any] | None = None,
        client_context: Mapping[str, Any] | None = None,
        enable_rag: bool | None = None,
        enable_realtime_tools: bool | None = None,
        require_action_confirmation: bool | None = None,
        enable_google_search: bool | None = None,
        user_lang: str | None = None,
        tenant_id: str | None = None,
        project_id: str | None = None,
        attachments: Sequence[MediaAttachment] | None = None,
        history: Sequence[ChatHistoryMessage] | None = None,
    ) -> AsyncIterator[StreamEvent]:
        body = _build_invoke_payload(
            prompt=prompt,
            agent_id=agent_id,
            model=model,
            session_id=session_id,
            enable_session_memory=enable_session_memory,
            session_context=session_context,
            client_context=client_context,
            enable_rag=enable_rag,
            enable_realtime_tools=enable_realtime_tools,
            require_action_confirmation=require_action_confirmation,
            enable_google_search=enable_google_search,
            user_lang=user_lang,
            tenant_id=tenant_id,
            project_id=project_id,
            attachments=attachments,
            history=history,
        )
        async for evt in self._client._stream_sse("POST", "/api/v1/agents/stream", json_body=body):
            yield evt

    async def confirm_action(
        self,
        *,
        action_id: str,
        approved: bool,
        approver_note: str | None = None,
    ) -> ActionConfirmResponse:
        body: dict[str, Any] = {"action_id": action_id, "approved": approved}
        if approver_note is not None:
            body["approver_note"] = approver_note
        return await self._client._request_json(
            "POST", "/api/v1/agents/confirm-action", json_body=body
        )

    async def clear_session(self, session_id: str) -> dict[str, Any]:
        path = f"/api/v1/agents/sessions/{quote(session_id, safe='')}"
        return await self._client._request_json("DELETE", path)

    async def list_paused_sessions(
        self,
        *,
        limit: int = 50,
        project_id: str | None = None,
        tenant_id: str | None = None,
    ) -> PausedSessionsResponse:
        params: dict[str, str] = {"limit": str(limit)}
        if project_id is not None:
            params["project_id"] = project_id
        if tenant_id is not None:
            params["tenant_id"] = tenant_id
        return await self._client._request_json(
            "GET", "/api/v1/agents/sessions/paused", params=params
        )

    async def get_session_state(
        self,
        session_id: str,
        *,
        project_id: str | None = None,
        tenant_id: str | None = None,
    ) -> ChatSessionState:
        params = _build_list_docs_params(project_id=project_id, tenant_id=tenant_id)
        path = f"/api/v1/agents/sessions/{quote(session_id, safe='')}/state"
        return await self._client._request_json("GET", path, params=params or None)

    async def pause_session(
        self,
        session_id: str,
        *,
        duration_minutes: int = 30,
        reason: str | None = None,
        assigned_to: str | None = None,
        project_id: str | None = None,
        tenant_id: str | None = None,
    ) -> ChatSessionState:
        params = _build_list_docs_params(project_id=project_id, tenant_id=tenant_id)
        body: dict[str, Any] = {"duration_minutes": duration_minutes}
        if reason is not None:
            body["reason"] = reason
        if assigned_to is not None:
            body["assigned_to"] = assigned_to
        path = f"/api/v1/agents/sessions/{quote(session_id, safe='')}/pause"
        return await self._client._request_json(
            "POST", path, params=params or None, json_body=body
        )

    async def resume_session(
        self,
        session_id: str,
        *,
        project_id: str | None = None,
        tenant_id: str | None = None,
    ) -> ChatSessionState:
        params = _build_list_docs_params(project_id=project_id, tenant_id=tenant_id)
        path = f"/api/v1/agents/sessions/{quote(session_id, safe='')}/resume"
        return await self._client._request_json("POST", path, params=params or None)

    async def send_human_reply(
        self,
        session_id: str,
        message: str,
        *,
        sender_name: str | None = None,
        extend_pause_minutes: int | None = None,
        project_id: str | None = None,
        tenant_id: str | None = None,
    ) -> SessionHumanReplyResponse:
        params = _build_list_docs_params(project_id=project_id, tenant_id=tenant_id)
        body: dict[str, Any] = {"message": message}
        if sender_name is not None:
            body["sender_name"] = sender_name
        if extend_pause_minutes is not None:
            body["extend_pause_minutes"] = extend_pause_minutes
        path = f"/api/v1/agents/sessions/{quote(session_id, safe='')}/human-reply"
        return await self._client._request_json(
            "POST", path, params=params or None, json_body=body
        )


class _AsyncRagResource:
    def __init__(self, client: AsyncLeelaClient) -> None:
        self._client = client

    async def ingest(
        self,
        *,
        title: str,
        content: str,
        source_uri: str | None = None,
        chunking_strategy: ChunkingStrategy | None = None,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
        prepend_context_header: bool | None = None,
        tenant_id: str | None = None,
        project_id: str | None = None,
        namespace: str | None = None,
        tags: Sequence[str] | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> RagIngestResponse:
        body = _build_rag_ingest_payload(
            title=title,
            content=content,
            source_uri=source_uri,
            chunking_strategy=chunking_strategy,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            prepend_context_header=prepend_context_header,
            tenant_id=tenant_id,
            project_id=project_id,
            namespace=namespace,
            tags=tags,
            metadata=metadata,
        )
        return await self._client._request_json("POST", "/api/v1/rag/documents", json_body=body)

    async def query(
        self,
        query: str,
        *,
        top_k: int | None = None,
        min_score: float | None = None,
        tenant_id: str | None = None,
        project_id: str | None = None,
        namespace: str | None = None,
        include_global: bool | None = None,
        tags: Sequence[str] | None = None,
        filters: Mapping[str, Any] | None = None,
    ) -> RagQueryResponse:
        body = _build_rag_query_payload(
            query=query,
            top_k=top_k,
            min_score=min_score,
            tenant_id=tenant_id,
            project_id=project_id,
            namespace=namespace,
            include_global=include_global,
            tags=tags,
            filters=filters,
        )
        return await self._client._request_json("POST", "/api/v1/rag/query", json_body=body)

    async def list_documents(
        self,
        *,
        namespace: str | None = None,
        include_global: bool | None = None,
        project_id: str | None = None,
        tenant_id: str | None = None,
    ) -> list[RagDocumentSummary]:
        params = _build_list_docs_params(
            namespace=namespace,
            include_global=include_global,
            project_id=project_id,
            tenant_id=tenant_id,
        )
        return await self._client._request_json(
            "GET", "/api/v1/rag/documents", params=params or None
        )

    async def delete_document(self, document_id: str) -> dict[str, Any]:
        path = f"/api/v1/rag/documents/{quote(document_id, safe='')}"
        return await self._client._request_json("DELETE", path)


class _AsyncWorkflowsResource:
    def __init__(self, client: AsyncLeelaClient) -> None:
        self._client = client

    async def enqueue(
        self,
        workflow_id: str,
        *,
        prompt: str,
        idempotency_key: str | None = None,
        parameters: Mapping[str, Any] | None = None,
        callback_url: str | None = None,
    ) -> TaskResponse:
        body: dict[str, Any] = {"prompt": prompt}
        headers: dict[str, str] = {}
        if idempotency_key is not None:
            body["idempotency_key"] = idempotency_key
            headers["Idempotency-Key"] = idempotency_key
        if parameters is not None:
            body["parameters"] = dict(parameters)
        if callback_url is not None:
            body["callback_url"] = callback_url
        path = f"/api/v1/workflows/{quote(workflow_id, safe='')}/enqueue"
        return await self._client._request_json(
            "POST", path, json_body=body, headers=headers or None
        )

    async def batch(
        self,
        workflow_id: str,
        *,
        tasks: Sequence[BatchTaskItem],
        batch_id: str | None = None,
        callback_url: str | None = None,
    ) -> EnqueueBatchResponse:
        body: dict[str, Any] = {"tasks": list(tasks)}
        if batch_id is not None:
            body["batch_id"] = batch_id
        if callback_url is not None:
            body["callback_url"] = callback_url
        path = f"/api/v1/workflows/{quote(workflow_id, safe='')}/batch"
        return await self._client._request_json("POST", path, json_body=body)

    async def get_task(self, task_id: str) -> TaskResponse:
        path = f"/api/v1/tasks/{quote(task_id, safe='')}"
        return await self._client._request_json("GET", path)

    async def get_batch(self, batch_id: str) -> BatchSummaryResponse:
        path = f"/api/v1/tasks/batches/{quote(batch_id, safe='')}"
        return await self._client._request_json("GET", path)


class _AsyncModelsResource:
    def __init__(self, client: AsyncLeelaClient) -> None:
        self._client = client

    async def list(self) -> ModelCatalogResponse:
        return await self._client._request_json("GET", "/api/v1/models")


class _AsyncBestPracticesResource:
    def __init__(self, client: AsyncLeelaClient) -> None:
        self._client = client

    async def get(self, lang: str = "es") -> BestPracticesResponse:
        return await self._client._request_json(
            "GET", "/api/v1/best-practices", params={"lang": lang}
        )


class AsyncLeelaClient:
    """Asynchronous server-side client for Leela Core (`lk_live_...` / `lk_test_...`)."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        headers: Mapping[str, str] | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        cleaned_key = _validate_server_api_key(api_key)
        self._base_url = _normalize_base_url(base_url)
        default_headers = dict(headers or {})
        default_headers["X-API-Key"] = cleaned_key
        default_headers.setdefault("Accept", "application/json")
        self._owns_client = http_client is None
        self._http = http_client or httpx.AsyncClient(
            base_url=self._base_url,
            timeout=timeout,
            headers=default_headers,
            transport=transport,
        )
        self._extra_headers = default_headers if http_client is not None else None

        self.agents = _AsyncAgentsResource(self)
        self.rag = _AsyncRagResource(self)
        self.workflows = _AsyncWorkflowsResource(self)
        self.models = _AsyncModelsResource(self)
        self.best_practices = _AsyncBestPracticesResource(self)

    def _merge_headers(self, headers: Mapping[str, str] | None) -> dict[str, str]:
        merged: dict[str, str] = {}
        if self._extra_headers:
            merged.update(self._extra_headers)
        if headers:
            merged.update(headers)
        return merged

    async def _request_json(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, str] | None = None,
        json_body: Any = None,
        headers: Mapping[str, str] | None = None,
    ) -> Any:
        url = path if self._owns_client else f"{self._base_url}{path}"
        response = await self._http.request(
            method,
            url,
            params=params,
            json=json_body,
            headers=self._merge_headers(headers) or None,
        )
        if response.is_error:
            raise_for_http_error(response)
        if response.status_code == 204:
            return None
        return response.json()

    async def _stream_sse(
        self,
        method: str,
        path: str,
        *,
        json_body: Any = None,
        headers: Mapping[str, str] | None = None,
    ) -> AsyncIterator[StreamEvent]:
        url = path if self._owns_client else f"{self._base_url}{path}"
        req_headers = self._merge_headers(headers)
        req_headers["Accept"] = "text/event-stream"
        async with self._http.stream(method, url, json=json_body, headers=req_headers) as response:
            if response.is_error:
                await response.aread()
                raise_for_http_error(response)
            async for evt in aiter_sse_lines(response.aiter_lines()):
                yield evt

    async def aclose(self) -> None:
        if self._owns_client:
            await self._http.aclose()

    async def __aenter__(self) -> AsyncLeelaClient:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.aclose()
