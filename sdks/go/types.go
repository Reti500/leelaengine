package leela

// Bool returns a pointer to v for optional boolean request fields.
func Bool(v bool) *bool { return &v }

// ChatHistoryMessage represents a previous conversation turn.
type ChatHistoryMessage struct {
	Role    string `json:"role"`
	Content string `json:"content"`
}

// MediaAttachment represents an optional inline image attachment.
type MediaAttachment struct {
	MimeType   string `json:"mime_type"`
	DataBase64 string `json:"data_base64"`
	Filename   string `json:"filename,omitempty"`
}

// AgentInvokeRequest is the request body for POST /api/v1/agents/invoke and /stream.
type AgentInvokeRequest struct {
	Prompt                    string               `json:"prompt"`
	TenantID                  string               `json:"tenant_id,omitempty"`
	ProjectID                 string               `json:"project_id,omitempty"`
	SessionID                 string               `json:"session_id,omitempty"`
	EnableSessionMemory       *bool                `json:"enable_session_memory,omitempty"`
	SessionContext            map[string]any       `json:"session_context,omitempty"`
	ClientContext             map[string]any       `json:"client_context,omitempty"`
	EnableRAG                 *bool                `json:"enable_rag,omitempty"`
	EnableRealtimeTools       *bool                `json:"enable_realtime_tools,omitempty"`
	RequireActionConfirmation *bool                `json:"require_action_confirmation,omitempty"`
	AgentID                   string               `json:"agent_id,omitempty"`
	Model                     string               `json:"model,omitempty"`
	EnableGoogleSearch        *bool                `json:"enable_google_search,omitempty"`
	UserLang                  string               `json:"user_lang,omitempty"`
	Attachments               []MediaAttachment    `json:"attachments,omitempty"`
	History                   []ChatHistoryMessage `json:"history,omitempty"`
}

// AgentStepTrace captures one execution step inside a Leela run.
type AgentStepTrace struct {
	Index         int            `json:"index,omitempty"`
	Kind          string         `json:"kind,omitempty"`
	AgentName     string         `json:"agent_name,omitempty"`
	Role          string         `json:"role,omitempty"`
	Status        string         `json:"status,omitempty"`
	InputSummary  string         `json:"input_summary,omitempty"`
	OutputSummary string         `json:"output_summary,omitempty"`
	TokensIn      int            `json:"tokens_in,omitempty"`
	TokensOut     int            `json:"tokens_out,omitempty"`
	TokensThought int            `json:"tokens_thoughts,omitempty"`
	LatencyMS     int            `json:"latency_ms,omitempty"`
	Data          map[string]any `json:"data,omitempty"`
}

// ActionProposal represents a paused Human-in-the-Loop action awaiting approval.
type ActionProposal struct {
	ActionID              string         `json:"action_id"`
	ToolName              string         `json:"tool_name,omitempty"`
	Description           string         `json:"description,omitempty"`
	RequiresHumanApproval bool           `json:"requires_human_approval"`
	PayloadPreview        map[string]any `json:"payload_preview"`
}

// AgentInvokeResponse is the response payload from POST /api/v1/agents/invoke.
type AgentInvokeResponse struct {
	TraceID               string           `json:"trace_id"`
	Status                string           `json:"status"`
	Summary               string           `json:"summary"`
	StepsExecuted         []AgentStepTrace `json:"steps_executed"`
	Sources               []map[string]any `json:"sources"`
	GroundingSources      []map[string]any `json:"grounding_sources,omitempty"`
	RealtimeData          map[string]any   `json:"realtime_data"`
	ActionToConfirm       *ActionProposal  `json:"action_to_confirm,omitempty"`
	TotalLatencyMS        int              `json:"total_latency_ms"`
	LLMEngine             string           `json:"llm_engine"`
	TotalTokens           int              `json:"total_tokens"`
	TotalThoughtsTokens   int              `json:"total_thoughts_tokens,omitempty"`
	ContextTokenBreakdown map[string]int   `json:"context_token_breakdown,omitempty"`
	HandoffRequested      bool             `json:"handoff_requested,omitempty"`
	HandoffReason         string           `json:"handoff_reason,omitempty"`
	PausedForHuman        bool             `json:"paused_for_human,omitempty"`
}

// ActionConfirmRequest approves or rejects a pending HITL action.
type ActionConfirmRequest struct {
	ActionID     string `json:"action_id"`
	Approved     bool   `json:"approved"`
	ApproverNote string `json:"approver_note,omitempty"`
}

// ActionConfirmResponse is returned by POST /api/v1/agents/confirm-action.
type ActionConfirmResponse struct {
	ActionID   string `json:"action_id"`
	Status     string `json:"status"`
	ExecutedAt string `json:"executed_at"`
	Detail     string `json:"detail"`
}

// RagIngestRequest is the request body for POST /api/v1/rag/documents.
type RagIngestRequest struct {
	Title                string         `json:"title"`
	SourceURI            string         `json:"source_uri,omitempty"`
	Content              string         `json:"content"`
	ChunkingStrategy     string         `json:"chunking_strategy,omitempty"`
	ChunkSize            int            `json:"chunk_size,omitempty"`
	ChunkOverlap         int            `json:"chunk_overlap,omitempty"`
	PrependContextHeader *bool          `json:"prepend_context_header,omitempty"`
	TenantID             string         `json:"tenant_id,omitempty"`
	ProjectID            string         `json:"project_id,omitempty"`
	Namespace            string         `json:"namespace,omitempty"`
	Tags                 []string       `json:"tags,omitempty"`
	Metadata             map[string]any `json:"metadata,omitempty"`
}

// RagIngestResponse is returned by POST /api/v1/rag/documents.
type RagIngestResponse struct {
	DocumentID        string           `json:"document_id"`
	TenantID          string           `json:"tenant_id"`
	ProjectID         string           `json:"project_id"`
	Namespace         *string          `json:"namespace,omitempty"`
	Title             string           `json:"title"`
	SourceURI         string           `json:"source_uri"`
	Version           int              `json:"version"`
	IsLatest          bool             `json:"is_latest"`
	PreviousVersionID *string          `json:"previous_version_id,omitempty"`
	ChunkingStrategy  string           `json:"chunking_strategy"`
	ChunkSize         int              `json:"chunk_size"`
	ChunkOverlap      int              `json:"chunk_overlap"`
	ChunksIndexed     int              `json:"chunks_indexed"`
	EmbeddingModel    string           `json:"embedding_model"`
	Dimensions        int              `json:"dimensions"`
	Tags              []string         `json:"tags"`
	Metadata          map[string]any   `json:"metadata"`
	Status            string           `json:"status"`
	IndexedAt         string           `json:"indexed_at"`
	ChunksPreview     []map[string]any `json:"chunks_preview,omitempty"`
}

// RagQueryRequest is the request body for POST /api/v1/rag/query.
type RagQueryRequest struct {
	Query         string         `json:"query"`
	TopK          int            `json:"top_k,omitempty"`
	MinScore      *float64       `json:"min_score,omitempty"`
	TenantID      string         `json:"tenant_id,omitempty"`
	ProjectID     string         `json:"project_id,omitempty"`
	Namespace     string         `json:"namespace,omitempty"`
	IncludeGlobal *bool          `json:"include_global,omitempty"`
	Tags          []string       `json:"tags,omitempty"`
	Filters       map[string]any `json:"filters,omitempty"`
}

// RagChunkMatch represents a single semantic match returned by RAG.
type RagChunkMatch struct {
	ChunkID         string         `json:"chunk_id"`
	DocumentID      string         `json:"document_id"`
	Namespace       *string        `json:"namespace,omitempty"`
	Title           string         `json:"title"`
	SourceURI       string         `json:"source_uri"`
	SectionTitle    string         `json:"section_title"`
	Excerpt         string         `json:"excerpt"`
	SimilarityScore float64        `json:"similarity_score"`
	Tags            []string       `json:"tags"`
	Metadata        map[string]any `json:"metadata"`
}

// RagQueryResponse is returned by POST /api/v1/rag/query.
type RagQueryResponse struct {
	Query             string          `json:"query"`
	SynthesizedAnswer string          `json:"synthesized_answer"`
	Matches           []RagChunkMatch `json:"matches"`
	LatencyMS         int             `json:"latency_ms"`
}

// RagDocumentSummary describes an indexed document in a project.
type RagDocumentSummary struct {
	ID                string         `json:"id"`
	TenantID          string         `json:"tenant_id"`
	ProjectID         string         `json:"project_id"`
	Namespace         *string        `json:"namespace,omitempty"`
	Title             string         `json:"title"`
	SourceURI         string         `json:"source_uri"`
	Version           int            `json:"version"`
	IsLatest          bool           `json:"is_latest"`
	PreviousVersionID *string        `json:"previous_version_id,omitempty"`
	ChunkingStrategy  string         `json:"chunking_strategy"`
	ChunkSize         int            `json:"chunk_size"`
	ChunkOverlap      int            `json:"chunk_overlap"`
	ChunkCount        int            `json:"chunk_count"`
	Tags              []string       `json:"tags"`
	Metadata          map[string]any `json:"metadata"`
	CreatedAt         string         `json:"created_at"`
}

// RagListDocumentsParams holds optional query filters for GET /api/v1/rag/documents.
type RagListDocumentsParams struct {
	Namespace     string
	IncludeGlobal *bool
	ProjectID     string
	TenantID      string
}

// PublicChannelConfig describes the public visual settings of a web chat channel.
type PublicChannelConfig struct {
	PublicID         string   `json:"public_id"`
	Name             string   `json:"name"`
	Status           string   `json:"status"`
	Title            string   `json:"title"`
	Subtitle         string   `json:"subtitle"`
	WelcomeMessage   string   `json:"welcome_message"`
	PrimaryColor     string   `json:"primary_color"`
	Position         string   `json:"position"`
	StarterPrompts   []string `json:"starter_prompts"`
	ShowBranding     bool     `json:"show_branding"`
	ShareLinkEnabled bool     `json:"share_link_enabled"`
}

// PublicChatRequest is the request body for POST /api/v1/public/chat and /stream.
type PublicChatRequest struct {
	Prompt       string `json:"prompt"`
	VisitorID    string `json:"visitor_id,omitempty"`
	ChannelID    string `json:"channel_id,omitempty"`
	ResetSession bool   `json:"reset_session,omitempty"`
}

// PublicChatSource cites a knowledge document used in a public chat reply.
type PublicChatSource struct {
	Title   string `json:"title"`
	Excerpt string `json:"excerpt"`
}

// PublicChatResponse is returned by POST /api/v1/public/chat.
type PublicChatResponse struct {
	Summary          string             `json:"summary"`
	SessionID        string             `json:"session_id"`
	Sources          []PublicChatSource `json:"sources"`
	HITLPending      bool               `json:"hitl_pending"`
	HandoffRequested bool               `json:"handoff_requested,omitempty"`
	PausedForHuman   bool               `json:"paused_for_human,omitempty"`
	TotalTokens      int                `json:"total_tokens"`
	ShowBranding     bool               `json:"show_branding"`
}

// ChatSessionMessage represents a message in a live chat session.
type ChatSessionMessage struct {
	ID         string `json:"id"`
	Role       string `json:"role"`
	Content    string `json:"content"`
	SenderName string `json:"sender_name,omitempty"`
	CreatedAt  string `json:"created_at"`
}

// ChatSessionState captures live handoff state and recent messages of a session.
type ChatSessionState struct {
	TenantID          string               `json:"tenant_id"`
	ProjectID         string               `json:"project_id"`
	SessionID         string               `json:"session_id"`
	HandoffStatus     string               `json:"handoff_status"`
	IsAIPaused        bool                 `json:"is_ai_paused"`
	AIPausedUntil     string               `json:"ai_paused_until,omitempty"`
	PauseReason       string               `json:"pause_reason,omitempty"`
	AssignedTo        string               `json:"assigned_to,omitempty"`
	ChannelType       string               `json:"channel_type,omitempty"`
	ChannelID         string               `json:"channel_id,omitempty"`
	ExternalContactID string               `json:"external_contact_id,omitempty"`
	UpdatedAt         string               `json:"updated_at,omitempty"`
	Messages          []ChatSessionMessage `json:"messages"`
}

// PausedSessionsResponse is returned by GET /api/v1/agents/sessions/paused.
type PausedSessionsResponse struct {
	Sessions []ChatSessionState `json:"sessions"`
	Count    int                `json:"count"`
}

// SessionScopeParams holds optional tenant/project scoping query params for session endpoints.
type SessionScopeParams struct {
	ProjectID string
	TenantID  string
}

// ListPausedSessionsParams holds optional query filters for GET /api/v1/agents/sessions/paused.
type ListPausedSessionsParams struct {
	Limit     int
	ProjectID string
	TenantID  string
}

// SessionPauseRequest is the request body for POST /api/v1/agents/sessions/{id}/pause.
type SessionPauseRequest struct {
	DurationMinutes int    `json:"duration_minutes,omitempty"`
	Reason          string `json:"reason,omitempty"`
	AssignedTo      string `json:"assigned_to,omitempty"`
}

// SessionHumanReplyRequest is the request body for POST /api/v1/agents/sessions/{id}/human-reply.
type SessionHumanReplyRequest struct {
	Message            string `json:"message"`
	SenderName         string `json:"sender_name,omitempty"`
	ExtendPauseMinutes int    `json:"extend_pause_minutes,omitempty"`
}

// SessionHumanReplyResponse is returned by POST /api/v1/agents/sessions/{id}/human-reply.
type SessionHumanReplyResponse struct {
	Session            ChatSessionState    `json:"session"`
	Message            *ChatSessionMessage `json:"message,omitempty"`
	DeliveredToChannel bool                `json:"delivered_to_channel"`
	DeliveryError      string              `json:"delivery_error,omitempty"`
}

// PublicChatUpdateMessage represents a human reply delivered to a public chat channel.
type PublicChatUpdateMessage struct {
	ID         string `json:"id"`
	Role       string `json:"role"`
	Content    string `json:"content"`
	SenderName string `json:"sender_name,omitempty"`
	CreatedAt  string `json:"created_at"`
}

// PublicChatUpdatesParams holds query parameters for GET /api/v1/public/chat/updates.
type PublicChatUpdatesParams struct {
	VisitorID string
	ChannelID string
	Since     string
}

// PublicChatUpdatesResponse is returned by GET /api/v1/public/chat/updates.
type PublicChatUpdatesResponse struct {
	SessionID     string                    `json:"session_id"`
	HandoffStatus string                    `json:"handoff_status"`
	IsAIPaused    bool                      `json:"is_ai_paused"`
	AIPausedUntil string                    `json:"ai_paused_until,omitempty"`
	Messages      []PublicChatUpdateMessage `json:"messages"`
}

// ModelCatalogResponse is returned by GET /api/v1/models.
type ModelCatalogResponse struct {
	DefaultModel  string            `json:"default_model,omitempty"`
	Models        []map[string]any  `json:"models"`
	Aliases       map[string]string `json:"aliases,omitempty"`
	BYOKProviders []map[string]any  `json:"byok_providers,omitempty"`
}

// BestPracticeRule represents one efficiency rule from GET /api/v1/best-practices.
type BestPracticeRule struct {
	ID         string `json:"id"`
	Number     string `json:"number"`
	Title      string `json:"title"`
	Do         string `json:"do"`
	Avoid      string `json:"avoid"`
	Impact     string `json:"impact"`
	DocsAnchor string `json:"docs_anchor"`
}

// BestPracticesBenchmark summarizes the measured optimization reference.
type BestPracticesBenchmark struct {
	Unoptimized struct {
		Tokens   int     `json:"tokens"`
		LatencyS float64 `json:"latency_s"`
	} `json:"unoptimized"`
	Optimized struct {
		Tokens   int     `json:"tokens"`
		LatencyS float64 `json:"latency_s"`
	} `json:"optimized"`
	TokenReductionPct int    `json:"token_reduction_pct"`
	SpeedupLabel      string `json:"speedup_label"`
	Note              string `json:"note"`
}

// BestPracticesResponse is returned by GET /api/v1/best-practices.
type BestPracticesResponse struct {
	Version                  string                 `json:"version"`
	Lang                     string                 `json:"lang"`
	DocsURL                  string                 `json:"docs_url"`
	Benchmark                BestPracticesBenchmark `json:"benchmark"`
	Rules                    []BestPracticeRule     `json:"rules"`
	UnoptimizedInvokePayload map[string]any         `json:"unoptimized_invoke_payload"`
	RecommendedInvokePayload map[string]any         `json:"recommended_invoke_payload"`
	AIAgentPrompt            string                 `json:"ai_agent_prompt"`
}
