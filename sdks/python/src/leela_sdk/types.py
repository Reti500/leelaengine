from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, TypedDict

ChunkingStrategy = Literal[
    "recursive_semantic",
    "paragraph_aware",
    "markdown_sections",
    "sentence_window",
]


@dataclass(frozen=True, slots=True)
class StreamEvent:
    """A single parsed Server-Sent Event from Leela Core."""

    event: str
    data: dict[str, Any] | str
    raw_data: str


class ChatHistoryMessage(TypedDict):
    role: Literal["user", "assistant"]
    content: str


class MediaAttachment(TypedDict, total=False):
    mime_type: str
    data_base64: str
    filename: str


class ActionProposal(TypedDict, total=False):
    action_id: str
    tool_name: str
    description: str
    requires_human_approval: bool
    payload_preview: dict[str, Any]


class AgentInvokeResponse(TypedDict, total=False):
    trace_id: str
    status: str
    summary: str
    steps_executed: list[dict[str, Any]]
    sources: list[dict[str, Any]]
    grounding_sources: list[dict[str, Any]]
    realtime_data: dict[str, Any]
    action_to_confirm: ActionProposal | None
    total_latency_ms: int
    llm_engine: str
    total_tokens: int
    total_thoughts_tokens: int
    context_token_breakdown: dict[str, int]
    handoff_requested: bool
    handoff_reason: str | None
    paused_for_human: bool


class ActionConfirmResponse(TypedDict, total=False):
    action_id: str
    status: str
    executed_at: str
    detail: str


class RagIngestResponse(TypedDict, total=False):
    document_id: str
    tenant_id: str
    project_id: str
    namespace: str | None
    title: str
    source_uri: str
    version: int
    is_latest: bool
    previous_version_id: str | None
    chunking_strategy: ChunkingStrategy
    chunk_size: int
    chunk_overlap: int
    chunks_indexed: int
    embedding_model: str
    dimensions: int
    tags: list[str]
    metadata: dict[str, Any]
    status: str
    indexed_at: str


class RagChunkMatch(TypedDict, total=False):
    chunk_id: str
    document_id: str
    namespace: str | None
    title: str
    source_uri: str
    section_title: str
    excerpt: str
    similarity_score: float
    tags: list[str]
    metadata: dict[str, Any]


class RagQueryResponse(TypedDict, total=False):
    query: str
    synthesized_answer: str
    matches: list[RagChunkMatch]
    latency_ms: int


class RagDocumentSummary(TypedDict, total=False):
    id: str
    tenant_id: str
    project_id: str
    namespace: str | None
    title: str
    source_uri: str
    version: int
    is_latest: bool
    previous_version_id: str | None
    chunking_strategy: ChunkingStrategy
    chunk_size: int
    chunk_overlap: int
    chunk_count: int
    tags: list[str]
    metadata: dict[str, Any]
    created_at: str


class BatchTaskItem(TypedDict, total=False):
    prompt: str
    idempotency_key: str
    parameters: dict[str, Any]


class TaskResponse(TypedDict, total=False):
    id: str
    tenant_id: str
    project_id: str
    batch_id: str | None
    idempotency_key: str
    workflow_id: str
    status: str
    input_prompt: str
    output_result: dict[str, Any] | None
    error_message: str | None
    tokens_consumed: int
    latency_ms: int
    retry_count: int
    callback_status: str
    created_at: str
    started_at: str | None
    completed_at: str | None
    is_deduplicated: bool


class EnqueueBatchResponse(TypedDict, total=False):
    batch_id: str
    total_received: int
    queued_new: int
    already_existing: int
    task_ids: list[str]
    status_url: str


class BatchSummaryResponse(TypedDict, total=False):
    batch_id: str
    tenant_id: str
    project_id: str
    total_tasks: int
    queued: int
    processing: int
    completed: int
    failed: int
    total_tokens_consumed: int
    is_finished: bool
    created_at: str
    updated_at: str


class PublicChannelConfig(TypedDict, total=False):
    public_id: str
    name: str
    status: str
    title: str
    subtitle: str
    welcome_message: str
    primary_color: str
    position: str
    starter_prompts: list[str]
    show_branding: bool
    share_link_enabled: bool


class PublicChatSource(TypedDict):
    title: str
    excerpt: str


class PublicChatResponse(TypedDict, total=False):
    summary: str
    session_id: str
    sources: list[PublicChatSource]
    hitl_pending: bool
    handoff_requested: bool
    paused_for_human: bool
    total_tokens: int
    show_branding: bool


class ChatSessionMessage(TypedDict, total=False):
    id: str
    role: str
    content: str
    sender_name: str | None
    created_at: str


class ChatSessionState(TypedDict, total=False):
    tenant_id: str
    project_id: str
    session_id: str
    handoff_status: str
    is_ai_paused: bool
    ai_paused_until: str | None
    pause_reason: str | None
    assigned_to: str | None
    channel_type: str | None
    channel_id: str | None
    external_contact_id: str | None
    updated_at: str | None
    messages: list[ChatSessionMessage]


class PausedSessionsResponse(TypedDict, total=False):
    sessions: list[ChatSessionState]
    count: int


class SessionHumanReplyResponse(TypedDict, total=False):
    session: ChatSessionState
    message: ChatSessionMessage | None
    delivered_to_channel: bool
    delivery_error: str | None


class PublicChatUpdateMessage(TypedDict, total=False):
    id: str
    role: str
    content: str
    sender_name: str | None
    created_at: str


class PublicChatUpdatesResponse(TypedDict, total=False):
    session_id: str
    handoff_status: str
    is_ai_paused: bool
    ai_paused_until: str | None
    messages: list[PublicChatUpdateMessage]


class ModelCatalogResponse(TypedDict, total=False):
    default_model: str
    models: list[dict[str, Any]]
    aliases: dict[str, str]
    byok_providers: list[dict[str, Any]]


class BestPracticeRule(TypedDict):
    id: str
    number: str
    title: str
    do: str
    avoid: str
    impact: str
    docs_anchor: str


class BestPracticesResponse(TypedDict, total=False):
    version: str
    lang: Literal["es", "en"]
    docs_url: str
    benchmark: dict[str, Any]
    rules: list[BestPracticeRule]
    unoptimized_invoke_payload: dict[str, Any]
    recommended_invoke_payload: dict[str, Any]
    ai_agent_prompt: str
