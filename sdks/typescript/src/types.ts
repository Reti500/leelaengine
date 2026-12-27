export type FetchLike = (
  input: string | URL | Request,
  init?: RequestInit
) => Promise<Response>;

export interface RequestOptions {
  signal?: AbortSignal;
  timeoutMs?: number;
  headers?: Record<string, string>;
}

export interface LeelaClientOptions {
  /** Server-side API key (`lk_live_...` or `lk_test_...`). Never expose in browsers/mobile. */
  apiKey: string;
  /** Defaults to `https://leela.softwaregambit.com`. */
  baseUrl?: string;
  /** Request timeout in milliseconds (default: 60000). */
  timeoutMs?: number;
  /** Custom fetch implementation for testing or specialized runtimes. */
  fetch?: FetchLike;
  /** Extra default headers sent on every request. */
  defaultHeaders?: Record<string, string>;
}

export interface LeelaPublicChatOptions {
  /** Scoped public channel key (`lk_pub_...`). Required unless using a proxy `baseUrl`. */
  publicKey?: string;
  /** Public web channel ID (`ch_...`). Optional when `publicKey` is bound to a channel. */
  channelId?: string;
  /** Defaults to `https://leela.softwaregambit.com`. Set to your own proxy URL when proxying requests. */
  baseUrl?: string;
  /** Request timeout in milliseconds (default: 60000). */
  timeoutMs?: number;
  /** Custom fetch implementation for testing or specialized runtimes. */
  fetch?: FetchLike;
  /** Extra default headers sent on every request. */
  defaultHeaders?: Record<string, string>;
}

export interface ChatHistoryMessage {
  role: "user" | "assistant";
  content: string;
}

export interface MediaAttachment {
  mime_type: string;
  data_base64: string;
  filename?: string;
}

export interface AgentInvokeRequest {
  prompt: string;
  tenant_id?: string;
  project_id?: string;
  session_id?: string;
  /** Defaults to `true` when `session_id` is provided without explicit `history`. */
  enable_session_memory?: boolean;
  session_context?: Record<string, unknown>;
  /** Lightweight non-sensitive app metadata (IDs, screen, role). Keep compact. */
  client_context?: Record<string, unknown>;
  enable_rag?: boolean;
  enable_realtime_tools?: boolean;
  require_action_confirmation?: boolean;
  /** Target specialist agent ID or slug. Avoids extra Supervisor routing calls. */
  agent_id?: string;
  /** Check valid models via `client.models.list()`. */
  model?: string;
  /** Defaults to `false` in this SDK to avoid unnecessary Grounding surcharges. */
  enable_google_search?: boolean;
  user_lang?: "es" | "en" | string;
  attachments?: MediaAttachment[];
  history?: ChatHistoryMessage[];
}

export interface AgentStepTrace {
  index?: number;
  kind?: string;
  agent_name?: string;
  role?: string;
  status?: string;
  input_summary?: string;
  output_summary?: string;
  tokens_in?: number;
  tokens_out?: number;
  tokens_thoughts?: number;
  latency_ms?: number;
  data?: Record<string, unknown>;
}

export interface ActionProposal {
  action_id: string;
  tool_name?: string;
  description?: string;
  requires_human_approval: boolean;
  payload_preview: Record<string, unknown>;
}

export interface AgentInvokeResponse {
  trace_id: string;
  status: string;
  summary: string;
  steps_executed: AgentStepTrace[];
  sources: Array<Record<string, unknown>>;
  grounding_sources?: Array<Record<string, unknown>>;
  realtime_data: Record<string, unknown>;
  action_to_confirm?: ActionProposal | null;
  total_latency_ms: number;
  llm_engine: string;
  total_tokens: number;
  total_thoughts_tokens?: number;
  context_token_breakdown?: Record<string, number>;
  handoff_requested?: boolean;
  handoff_reason?: string | null;
  paused_for_human?: boolean;
}

export interface AgentStreamEvent<T = Record<string, unknown>> {
  event: string;
  data: T;
  rawData: string;
}

export interface ActionConfirmRequest {
  action_id: string;
  approved: boolean;
  approver_note?: string;
}

export interface ActionConfirmResponse {
  action_id: string;
  status: string;
  executed_at: string;
  detail: string;
}

export type ChunkingStrategy =
  | "recursive_semantic"
  | "paragraph_aware"
  | "markdown_sections"
  | "sentence_window";

export interface RagIngestRequest {
  title: string;
  source_uri?: string;
  content: string;
  chunking_strategy?: ChunkingStrategy;
  chunk_size?: number;
  chunk_overlap?: number;
  prepend_context_header?: boolean;
  tenant_id?: string;
  project_id?: string;
  namespace?: string;
  tags?: string[];
  metadata?: Record<string, unknown>;
}

export interface RagIngestResponse {
  document_id: string;
  tenant_id: string;
  project_id: string;
  namespace?: string | null;
  title: string;
  source_uri: string;
  version: number;
  is_latest: boolean;
  previous_version_id?: string | null;
  chunking_strategy: ChunkingStrategy;
  chunk_size: number;
  chunk_overlap: number;
  chunks_indexed: number;
  embedding_model: string;
  dimensions: number;
  tags: string[];
  metadata: Record<string, unknown>;
  status: string;
  indexed_at: string;
  chunks_preview?: Array<Record<string, unknown>>;
}

export interface RagQueryRequest {
  query: string;
  top_k?: number;
  min_score?: number;
  tenant_id?: string;
  project_id?: string;
  namespace?: string;
  include_global?: boolean;
  tags?: string[];
  filters?: Record<string, unknown>;
}

export interface RagChunkMatch {
  chunk_id: string;
  document_id: string;
  namespace?: string | null;
  title: string;
  source_uri: string;
  section_title: string;
  excerpt: string;
  similarity_score: number;
  tags: string[];
  metadata: Record<string, unknown>;
}

export interface RagQueryResponse {
  query: string;
  synthesized_answer: string;
  matches: RagChunkMatch[];
  latency_ms: number;
}

export interface RagDocumentSummary {
  id: string;
  tenant_id: string;
  project_id: string;
  namespace?: string | null;
  title: string;
  source_uri: string;
  version: number;
  is_latest: boolean;
  previous_version_id?: string | null;
  chunking_strategy: ChunkingStrategy;
  chunk_size: number;
  chunk_overlap: number;
  chunk_count: number;
  tags: string[];
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface RagListDocumentsParams {
  namespace?: string;
  include_global?: boolean;
  project_id?: string;
  tenant_id?: string;
}

export interface PublicChannelConfig {
  public_id: string;
  name: string;
  status: string;
  title: string;
  subtitle: string;
  welcome_message: string;
  primary_color: string;
  position: string;
  starter_prompts: string[];
  show_branding: boolean;
  share_link_enabled: boolean;
}

export interface PublicChatRequest {
  prompt: string;
  visitor_id?: string;
  channel_id?: string;
  reset_session?: boolean;
}

export interface PublicChatSource {
  title: string;
  excerpt: string;
}

export interface PublicChatResponse {
  summary: string;
  session_id: string;
  sources: PublicChatSource[];
  hitl_pending: boolean;
  handoff_requested?: boolean;
  paused_for_human?: boolean;
  total_tokens: number;
  show_branding: boolean;
}

export type HandoffStatus = "ai" | "waiting_human" | "human_active" | string;

export interface ChatSessionMessage {
  id: string;
  role: "user" | "assistant" | "human" | string;
  content: string;
  sender_name?: string | null;
  created_at: string;
}

export interface ChatSessionState {
  tenant_id: string;
  project_id: string;
  session_id: string;
  handoff_status: HandoffStatus;
  is_ai_paused: boolean;
  ai_paused_until?: string | null;
  pause_reason?: string | null;
  assigned_to?: string | null;
  channel_type?: string | null;
  channel_id?: string | null;
  external_contact_id?: string | null;
  updated_at?: string | null;
  messages: ChatSessionMessage[];
}

export interface PausedSessionsResponse {
  sessions: ChatSessionState[];
  count: number;
}

export interface SessionScopeParams {
  project_id?: string;
  tenant_id?: string;
}

export interface ListPausedSessionsParams extends SessionScopeParams {
  limit?: number;
}

export interface SessionPauseRequest {
  duration_minutes?: number;
  reason?: string;
  assigned_to?: string;
}

export interface SessionHumanReplyRequest {
  message: string;
  sender_name?: string;
  extend_pause_minutes?: number;
}

export interface SessionHumanReplyResponse {
  session: ChatSessionState;
  message?: ChatSessionMessage | null;
  delivered_to_channel: boolean;
  delivery_error?: string | null;
}

export interface PublicChatUpdateMessage {
  id: string;
  role: string;
  content: string;
  sender_name?: string | null;
  created_at: string;
}

export interface PublicChatUpdatesParams {
  visitor_id?: string;
  channel_id?: string;
  since?: string;
}

export interface PublicChatUpdatesResponse {
  session_id: string;
  handoff_status: HandoffStatus;
  is_ai_paused: boolean;
  ai_paused_until?: string | null;
  messages: PublicChatUpdateMessage[];
}

export interface PublicChatStreamEvent {
  event: string;
  data: Record<string, unknown>;
  rawData: string;
}

export interface ModelCatalogResponse {
  default_model?: string;
  models: Array<Record<string, unknown>>;
  aliases?: Record<string, string>;
  byok_providers?: Array<Record<string, unknown>>;
  [key: string]: unknown;
}

export interface BestPracticeRule {
  id: string;
  number: string;
  title: string;
  do: string;
  avoid: string;
  impact: string;
  docs_anchor: string;
}

export interface BestPracticesResponse {
  version: string;
  lang: "es" | "en";
  docs_url: string;
  benchmark: {
    unoptimized: { tokens: number; latency_s: number };
    optimized: { tokens: number; latency_s: number };
    token_reduction_pct: number;
    speedup_label: string;
    note: string;
  };
  rules: BestPracticeRule[];
  unoptimized_invoke_payload: Record<string, unknown>;
  recommended_invoke_payload: Record<string, unknown>;
  ai_agent_prompt: string;
}
