package leela

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"strings"
	"time"
)

const (
	// DefaultBaseURL is the production Leela Core endpoint.
	DefaultBaseURL = "https://leela.softwaregambit.com"
	// DefaultTimeout is the default HTTP client timeout for non-streaming calls.
	DefaultTimeout = 60 * time.Second
)

type transport struct {
	baseURL    string
	httpClient *http.Client
	headers    http.Header
}

func newTransport(baseURL string, hc *http.Client, timeout time.Duration, headers http.Header) *transport {
	cleaned := strings.TrimRight(strings.TrimSpace(baseURL), "/")
	if cleaned == "" {
		cleaned = DefaultBaseURL
	}
	if hc == nil {
		if timeout <= 0 {
			timeout = DefaultTimeout
		}
		hc = &http.Client{Timeout: timeout}
	}
	cloned := make(http.Header)
	for k, vals := range headers {
		cloned[k] = append([]string(nil), vals...)
	}
	return &transport{
		baseURL:    cleaned,
		httpClient: hc,
		headers:    cloned,
	}
}

func (t *transport) buildURL(path string, query url.Values) string {
	if !strings.HasPrefix(path, "/") {
		path = "/" + path
	}
	u := t.baseURL + path
	if len(query) > 0 {
		u += "?" + query.Encode()
	}
	return u
}

func (t *transport) doRaw(
	ctx context.Context,
	method string,
	path string,
	query url.Values,
	body any,
	accept string,
) (*http.Response, error) {
	if ctx == nil {
		ctx = context.Background()
	}
	var reader io.Reader
	if body != nil {
		encoded, err := json.Marshal(body)
		if err != nil {
			return nil, fmt.Errorf("leela: encode request body: %w", err)
		}
		reader = bytes.NewReader(encoded)
	}

	req, err := http.NewRequestWithContext(ctx, method, t.buildURL(path, query), reader)
	if err != nil {
		return nil, fmt.Errorf("leela: build request: %w", err)
	}

	for k, vals := range t.headers {
		for _, v := range vals {
			req.Header.Add(k, v)
		}
	}
	if accept == "" {
		accept = "application/json"
	}
	req.Header.Set("Accept", accept)
	if body != nil && req.Header.Get("Content-Type") == "" {
		req.Header.Set("Content-Type", "application/json")
	}

	resp, err := t.httpClient.Do(req)
	if err != nil {
		return nil, err
	}
	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		defer resp.Body.Close()
		return nil, parseAPIError(resp)
	}
	return resp, nil
}

func (t *transport) doJSON(
	ctx context.Context,
	method string,
	path string,
	query url.Values,
	body any,
	out any,
) error {
	resp, err := t.doRaw(ctx, method, path, query, body, "application/json")
	if err != nil {
		return err
	}
	defer resp.Body.Close()

	if out == nil || resp.StatusCode == http.StatusNoContent {
		return nil
	}
	if err := json.NewDecoder(resp.Body).Decode(out); err != nil {
		return fmt.Errorf("leela: decode response JSON: %w", err)
	}
	return nil
}

// Option configures a server-side Client.
type Option func(*clientConfig)

type clientConfig struct {
	baseURL    string
	httpClient *http.Client
	timeout    time.Duration
	headers    http.Header
}

// WithBaseURL overrides the default Leela Core base URL.
func WithBaseURL(baseURL string) Option {
	return func(c *clientConfig) { c.baseURL = baseURL }
}

// WithHTTPClient provides a custom *http.Client.
func WithHTTPClient(hc *http.Client) Option {
	return func(c *clientConfig) { c.httpClient = hc }
}

// WithTimeout configures the default timeout when WithHTTPClient is not used.
func WithTimeout(d time.Duration) Option {
	return func(c *clientConfig) { c.timeout = d }
}

// WithHeader appends a default HTTP header sent on every request.
func WithHeader(key, value string) Option {
	return func(c *clientConfig) {
		if c.headers == nil {
			c.headers = make(http.Header)
		}
		c.headers.Set(key, value)
	}
}

// Client is the server-side Leela Core client (`lk_live_...` or `lk_test_...`).
// Never embed server keys in mobile or browser apps — use PublicChatClient instead.
type Client struct {
	transport     *transport
	Agents        *AgentsService
	RAG           *RAGService
	Models        *ModelsService
	BestPractices *BestPracticesService
}

// NewClient initializes a server-side Client.
// It rejects empty keys and public `lk_pub_` keys with ErrInvalidConfig.
func NewClient(apiKey string, opts ...Option) (*Client, error) {
	key := strings.TrimSpace(apiKey)
	if key == "" {
		return nil, fmt.Errorf("%w: apiKey is required", ErrInvalidConfig)
	}
	if strings.HasPrefix(key, "lk_pub_") {
		return nil, fmt.Errorf("%w: public keys (lk_pub_) cannot be used with Client; use NewPublicChatClient", ErrInvalidConfig)
	}

	cfg := &clientConfig{
		baseURL: DefaultBaseURL,
		timeout: DefaultTimeout,
		headers: make(http.Header),
	}
	for _, opt := range opts {
		if opt != nil {
			opt(cfg)
		}
	}
	cfg.headers.Set("X-API-Key", key)

	tr := newTransport(cfg.baseURL, cfg.httpClient, cfg.timeout, cfg.headers)
	c := &Client{transport: tr}
	c.Agents = &AgentsService{tr: tr}
	c.RAG = &RAGService{tr: tr}
	c.Models = &ModelsService{tr: tr}
	c.BestPractices = &BestPracticesService{tr: tr}
	return c, nil
}

func withOptimizedInvokeDefaults(req AgentInvokeRequest) AgentInvokeRequest {
	out := req
	if out.EnableGoogleSearch == nil {
		out.EnableGoogleSearch = Bool(false)
	}
	if out.EnableSessionMemory == nil && strings.TrimSpace(out.SessionID) != "" && len(out.History) == 0 {
		out.EnableSessionMemory = Bool(true)
	}
	return out
}

// AgentsService groups agent orchestration endpoints.
type AgentsService struct {
	tr *transport
}

// Invoke calls POST /api/v1/agents/invoke with optimized defaults.
func (s *AgentsService) Invoke(ctx context.Context, req AgentInvokeRequest) (*AgentInvokeResponse, error) {
	var out AgentInvokeResponse
	if err := s.tr.doJSON(ctx, http.MethodPost, "/api/v1/agents/invoke", nil, withOptimizedInvokeDefaults(req), &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// Stream opens an SSE stream against POST /api/v1/agents/stream with optimized defaults.
func (s *AgentsService) Stream(ctx context.Context, req AgentInvokeRequest) (*EventStream, error) {
	resp, err := s.tr.doRaw(ctx, http.MethodPost, "/api/v1/agents/stream", nil, withOptimizedInvokeDefaults(req), "text/event-stream")
	if err != nil {
		return nil, err
	}
	return newEventStream(ctx, resp.Body), nil
}

// ConfirmAction approves or rejects a pending HITL action proposal.
func (s *AgentsService) ConfirmAction(ctx context.Context, req ActionConfirmRequest) (*ActionConfirmResponse, error) {
	var out ActionConfirmResponse
	if err := s.tr.doJSON(ctx, http.MethodPost, "/api/v1/agents/confirm-action", nil, req, &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// ClearSession deletes short-term session memory for the given sessionID.
func (s *AgentsService) ClearSession(ctx context.Context, sessionID string) (map[string]any, error) {
	var out map[string]any
	path := "/api/v1/agents/sessions/" + url.PathEscape(sessionID)
	if err := s.tr.doJSON(ctx, http.MethodDelete, path, nil, nil, &out); err != nil {
		return nil, err
	}
	return out, nil
}

func buildSessionScopeQuery(params *SessionScopeParams) url.Values {
	q := make(url.Values)
	if params == nil {
		return q
	}
	if params.ProjectID != "" {
		q.Set("project_id", params.ProjectID)
	}
	if params.TenantID != "" {
		q.Set("tenant_id", params.TenantID)
	}
	return q
}

// ListPausedSessions returns sessions currently paused or waiting for a human operator.
func (s *AgentsService) ListPausedSessions(ctx context.Context, params *ListPausedSessionsParams) (*PausedSessionsResponse, error) {
	q := make(url.Values)
	if params != nil {
		if params.Limit > 0 {
			q.Set("limit", fmt.Sprintf("%d", params.Limit))
		}
		if params.ProjectID != "" {
			q.Set("project_id", params.ProjectID)
		}
		if params.TenantID != "" {
			q.Set("tenant_id", params.TenantID)
		}
	}
	var out PausedSessionsResponse
	if err := s.tr.doJSON(ctx, http.MethodGet, "/api/v1/agents/sessions/paused", q, nil, &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// GetSessionState fetches live handoff status and recent messages for a session.
func (s *AgentsService) GetSessionState(ctx context.Context, sessionID string, params *SessionScopeParams) (*ChatSessionState, error) {
	var out ChatSessionState
	path := "/api/v1/agents/sessions/" + url.PathEscape(sessionID) + "/state"
	if err := s.tr.doJSON(ctx, http.MethodGet, path, buildSessionScopeQuery(params), nil, &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// PauseSession manually pauses AI responses in a session for human attention.
func (s *AgentsService) PauseSession(ctx context.Context, sessionID string, req SessionPauseRequest, params *SessionScopeParams) (*ChatSessionState, error) {
	var out ChatSessionState
	path := "/api/v1/agents/sessions/" + url.PathEscape(sessionID) + "/pause"
	if err := s.tr.doJSON(ctx, http.MethodPost, path, buildSessionScopeQuery(params), req, &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// ResumeSession hands control of a paused session back to the AI assistant.
func (s *AgentsService) ResumeSession(ctx context.Context, sessionID string, params *SessionScopeParams) (*ChatSessionState, error) {
	var out ChatSessionState
	path := "/api/v1/agents/sessions/" + url.PathEscape(sessionID) + "/resume"
	if err := s.tr.doJSON(ctx, http.MethodPost, path, buildSessionScopeQuery(params), nil, &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// SendHumanReply appends an operator reply and delivers it to the connected channel when available.
func (s *AgentsService) SendHumanReply(ctx context.Context, sessionID string, req SessionHumanReplyRequest, params *SessionScopeParams) (*SessionHumanReplyResponse, error) {
	var out SessionHumanReplyResponse
	path := "/api/v1/agents/sessions/" + url.PathEscape(sessionID) + "/human-reply"
	if err := s.tr.doJSON(ctx, http.MethodPost, path, buildSessionScopeQuery(params), req, &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// RAGService groups document memory endpoints.
type RAGService struct {
	tr *transport
}

// Ingest indexes a document into RAG memory (POST /api/v1/rag/documents).
func (s *RAGService) Ingest(ctx context.Context, req RagIngestRequest) (*RagIngestResponse, error) {
	var out RagIngestResponse
	if err := s.tr.doJSON(ctx, http.MethodPost, "/api/v1/rag/documents", nil, req, &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// Query executes semantic search against RAG memory (POST /api/v1/rag/query).
func (s *RAGService) Query(ctx context.Context, req RagQueryRequest) (*RagQueryResponse, error) {
	var out RagQueryResponse
	if err := s.tr.doJSON(ctx, http.MethodPost, "/api/v1/rag/query", nil, req, &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// ListDocuments lists indexed RAG documents with optional namespace/project filters.
func (s *RAGService) ListDocuments(ctx context.Context, params *RagListDocumentsParams) ([]RagDocumentSummary, error) {
	q := url.Values{}
	if params != nil {
		if params.Namespace != "" {
			q.Set("namespace", params.Namespace)
		}
		if params.IncludeGlobal != nil {
			if *params.IncludeGlobal {
				q.Set("include_global", "true")
			} else {
				q.Set("include_global", "false")
			}
		}
		if params.ProjectID != "" {
			q.Set("project_id", params.ProjectID)
		}
		if params.TenantID != "" {
			q.Set("tenant_id", params.TenantID)
		}
	}
	var out []RagDocumentSummary
	if err := s.tr.doJSON(ctx, http.MethodGet, "/api/v1/rag/documents", q, nil, &out); err != nil {
		return nil, err
	}
	return out, nil
}

// DeleteDocument removes an indexed document by ID (DELETE /api/v1/rag/documents/{id}).
func (s *RAGService) DeleteDocument(ctx context.Context, documentID string) (map[string]any, error) {
	var out map[string]any
	path := "/api/v1/rag/documents/" + url.PathEscape(documentID)
	if err := s.tr.doJSON(ctx, http.MethodDelete, path, nil, nil, &out); err != nil {
		return nil, err
	}
	return out, nil
}

// ModelsService exposes the canonical model catalog endpoint.
type ModelsService struct {
	tr *transport
}

// List fetches valid models, aliases, and BYOK providers (GET /api/v1/models).
func (s *ModelsService) List(ctx context.Context) (*ModelCatalogResponse, error) {
	var out ModelCatalogResponse
	if err := s.tr.doJSON(ctx, http.MethodGet, "/api/v1/models", nil, nil, &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// BestPracticesService exposes the zero-token optimization guide endpoint.
type BestPracticesService struct {
	tr *transport
}

// Get fetches Leela Core's production best practices in "es" or "en" (0 tokens).
func (s *BestPracticesService) Get(ctx context.Context, lang string) (*BestPracticesResponse, error) {
	if strings.TrimSpace(lang) == "" {
		lang = "es"
	}
	q := url.Values{}
	q.Set("lang", lang)
	var out BestPracticesResponse
	if err := s.tr.doJSON(ctx, http.MethodGet, "/api/v1/best-practices", q, nil, &out); err != nil {
		return nil, err
	}
	return &out, nil
}
