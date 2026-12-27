package leela

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
)

func TestNewClientValidation(t *testing.T) {
	if _, err := NewClient("   "); !errors.Is(err, ErrInvalidConfig) {
		t.Fatalf("expected ErrInvalidConfig for empty key, got %v", err)
	}
	if _, err := NewClient("lk_pub_12345"); !errors.Is(err, ErrInvalidConfig) {
		t.Fatalf("expected ErrInvalidConfig for lk_pub_ key, got %v", err)
	}
}

func TestClientAgentsInvokeOptimizedDefaults(t *testing.T) {
	var mu sync.Mutex
	var recorded []map[string]any
	var gotKey string

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/api/v1/agents/invoke" {
			t.Errorf("unexpected path: %s", r.URL.Path)
		}
		gotKey = r.Header.Get("X-API-Key")
		var body map[string]any
		if err := json.NewDecoder(r.Body).Decode(&body); err != nil {
			t.Errorf("decode body: %v", err)
		}
		mu.Lock()
		recorded = append(recorded, body)
		mu.Unlock()
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"trace_id":"trc_1","status":"completed","summary":"En camino","steps_executed":[],"sources":[],"realtime_data":{},"total_latency_ms":350,"llm_engine":"gemini-2.5-flash","total_tokens":1800}`))
	}))
	defer srv.Close()

	client, err := NewClient("lk_live_test", WithBaseURL(srv.URL+"/"))
	if err != nil {
		t.Fatalf("NewClient: %v", err)
	}

	resp, err := client.Agents.Invoke(context.Background(), AgentInvokeRequest{
		Prompt:    "Estatus PED-1",
		AgentID:   "soporte-pedidos",
		SessionID: "usr_42",
	})
	if err != nil {
		t.Fatalf("Invoke: %v", err)
	}
	if resp.Summary != "En camino" {
		t.Fatalf("unexpected summary: %s", resp.Summary)
	}
	if gotKey != "lk_live_test" {
		t.Fatalf("unexpected X-API-Key: %s", gotKey)
	}
	if recorded[0]["enable_google_search"] != false {
		t.Fatalf("expected enable_google_search=false default, got %v", recorded[0]["enable_google_search"])
	}
	if recorded[0]["enable_session_memory"] != true {
		t.Fatalf("expected enable_session_memory=true default, got %v", recorded[0]["enable_session_memory"])
	}

	_, err = client.Agents.Invoke(context.Background(), AgentInvokeRequest{
		Prompt:             "Noticias",
		EnableGoogleSearch: Bool(true),
		SessionID:          "usr_42",
		History:            []ChatHistoryMessage{{Role: "user", Content: "Hola"}},
	})
	if err != nil {
		t.Fatalf("second Invoke: %v", err)
	}
	if recorded[1]["enable_google_search"] != true {
		t.Fatalf("expected explicit enable_google_search=true, got %v", recorded[1]["enable_google_search"])
	}
	if _, exists := recorded[1]["enable_session_memory"]; exists {
		t.Fatalf("expected enable_session_memory omitted when history is explicit")
	}
}

func TestClientAgentsStream(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/api/v1/agents/stream" {
			t.Errorf("unexpected path: %s", r.URL.Path)
		}
		if r.Header.Get("Accept") != "text/event-stream" {
			t.Errorf("unexpected Accept header: %s", r.Header.Get("Accept"))
		}
		w.Header().Set("Content-Type", "text/event-stream")
		_, _ = w.Write([]byte("event: step\ndata: {\"agent_name\":\"RAG\",\"status\":\"ok\"}\n\nevent: run_complete\ndata: {\"summary\":\"Listo\"}\n\n"))
	}))
	defer srv.Close()

	client, err := NewClient("lk_test_key", WithBaseURL(srv.URL))
	if err != nil {
		t.Fatalf("NewClient: %v", err)
	}

	stream, err := client.Agents.Stream(context.Background(), AgentInvokeRequest{Prompt: "Hola"})
	if err != nil {
		t.Fatalf("Stream: %v", err)
	}
	defer stream.Close()

	var events []StreamEvent
	for stream.Next() {
		events = append(events, stream.Event())
	}
	if err := stream.Err(); err != nil {
		t.Fatalf("stream.Err: %v", err)
	}
	if len(events) != 2 {
		t.Fatalf("expected 2 events, got %d", len(events))
	}
	if events[0].Event != "step" || events[0].Data["agent_name"] != "RAG" {
		t.Fatalf("unexpected first event: %+v", events[0])
	}
	if events[1].Event != "run_complete" || events[1].Data["summary"] != "Listo" {
		t.Fatalf("unexpected second event: %+v", events[1])
	}
}

func TestClientEndpointsAndErrorMapping(t *testing.T) {
	var paths []string
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		paths = append(paths, r.Method+" "+r.URL.RequestURI())
		w.Header().Set("Content-Type", "application/json")
		switch {
		case strings.HasPrefix(r.URL.Path, "/api/v1/rag/documents") && r.Method == http.MethodGet:
			_, _ = w.Write([]byte(`[]`))
		default:
			_, _ = w.Write([]byte(`{"ok":true}`))
		}
	}))
	defer srv.Close()

	client, err := NewClient("lk_live_all", WithBaseURL(srv.URL))
	if err != nil {
		t.Fatalf("NewClient: %v", err)
	}

	ctx := context.Background()
	if _, err := client.Agents.ConfirmAction(ctx, ActionConfirmRequest{ActionID: "act_1", Approved: true}); err != nil {
		t.Fatalf("ConfirmAction: %v", err)
	}
	if _, err := client.Agents.ClearSession(ctx, "usr 42"); err != nil {
		t.Fatalf("ClearSession: %v", err)
	}
	if _, err := client.RAG.Ingest(ctx, RagIngestRequest{Title: "Manual", Content: "Contenido suficiente."}); err != nil {
		t.Fatalf("Ingest: %v", err)
	}
	if _, err := client.RAG.Query(ctx, RagQueryRequest{Query: "politica"}); err != nil {
		t.Fatalf("Query: %v", err)
	}
	if _, err := client.RAG.ListDocuments(ctx, &RagListDocumentsParams{Namespace: "usr_42", IncludeGlobal: Bool(true)}); err != nil {
		t.Fatalf("ListDocuments: %v", err)
	}
	if _, err := client.RAG.DeleteDocument(ctx, "doc_1"); err != nil {
		t.Fatalf("DeleteDocument: %v", err)
	}
	if _, err := client.Models.List(ctx); err != nil {
		t.Fatalf("Models.List: %v", err)
	}
	if _, err := client.BestPractices.Get(ctx, "en"); err != nil {
		t.Fatalf("BestPractices.Get: %v", err)
	}

	expected := []string{
		"POST /api/v1/agents/confirm-action",
		"DELETE /api/v1/agents/sessions/usr%2042",
		"POST /api/v1/rag/documents",
		"POST /api/v1/rag/query",
		"GET /api/v1/rag/documents?include_global=true&namespace=usr_42",
		"DELETE /api/v1/rag/documents/doc_1",
		"GET /api/v1/models",
		"GET /api/v1/best-practices?lang=en",
	}
	if len(paths) != len(expected) {
		t.Fatalf("expected %d calls, got %d (%v)", len(expected), len(paths), paths)
	}
	for i := range expected {
		if paths[i] != expected[i] {
			t.Fatalf("call %d: want %q, got %q", i, expected[i], paths[i])
		}
	}

	cases := []struct {
		status   int
		sentinel error
		retryHdr string
	}{
		{http.StatusUnauthorized, ErrAuth, ""},
		{http.StatusPaymentRequired, ErrQuotaExceeded, ""},
		{http.StatusTooManyRequests, ErrRateLimited, "12"},
		{http.StatusBadRequest, ErrValidation, ""},
	}
	for _, tc := range cases {
		errSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
			if tc.retryHdr != "" {
				w.Header().Set("Retry-After", tc.retryHdr)
			}
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(tc.status)
			_, _ = w.Write([]byte(`{"detail":"boom"}`))
		}))
		errClient, _ := NewClient("lk_live_err", WithBaseURL(errSrv.URL))
		_, callErr := errClient.Models.List(ctx)
		errSrv.Close()

		if !errors.Is(callErr, tc.sentinel) {
			t.Fatalf("status %d: expected %v, got %v", tc.status, tc.sentinel, callErr)
		}
		var apiErr *APIError
		if !errors.As(callErr, &apiErr) {
			t.Fatalf("status %d: expected *APIError", tc.status)
		}
		if tc.status == http.StatusTooManyRequests && apiErr.RetryAfterSeconds != 12 {
			t.Fatalf("expected RetryAfterSeconds=12, got %d", apiErr.RetryAfterSeconds)
		}
	}
}

func TestClientHumanHandoffEndpoints(t *testing.T) {
	var calls []string
	var pauseBody map[string]any
	var replyBody map[string]any

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		calls = append(calls, r.Method+" "+r.URL.RequestURI())
		if r.Method == http.MethodPost && strings.HasSuffix(r.URL.Path, "/pause") {
			_ = json.NewDecoder(r.Body).Decode(&pauseBody)
		}
		if r.Method == http.MethodPost && strings.HasSuffix(r.URL.Path, "/human-reply") {
			_ = json.NewDecoder(r.Body).Decode(&replyBody)
		}
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"sessions":[],"count":0,"session_id":"ses/1","is_ai_paused":true,"delivered_to_channel":true,"session":{"session_id":"ses/1","is_ai_paused":true,"messages":[]}}`))
	}))
	defer srv.Close()

	client, err := NewClient("lk_live_hh", WithBaseURL(srv.URL))
	if err != nil {
		t.Fatalf("NewClient: %v", err)
	}
	ctx := context.Background()
	scope := &SessionScopeParams{ProjectID: "prj_1"}

	if _, err := client.Agents.ListPausedSessions(ctx, &ListPausedSessionsParams{Limit: 25, ProjectID: "prj_1"}); err != nil {
		t.Fatalf("ListPausedSessions: %v", err)
	}
	if _, err := client.Agents.GetSessionState(ctx, "ses/1", scope); err != nil {
		t.Fatalf("GetSessionState: %v", err)
	}
	if _, err := client.Agents.PauseSession(ctx, "ses/1", SessionPauseRequest{DurationMinutes: 45, Reason: "vip"}, scope); err != nil {
		t.Fatalf("PauseSession: %v", err)
	}
	if _, err := client.Agents.SendHumanReply(ctx, "ses/1", SessionHumanReplyRequest{Message: "Hola", SenderName: "Carlos"}, scope); err != nil {
		t.Fatalf("SendHumanReply: %v", err)
	}
	if _, err := client.Agents.ResumeSession(ctx, "ses/1", scope); err != nil {
		t.Fatalf("ResumeSession: %v", err)
	}

	expected := []string{
		"GET /api/v1/agents/sessions/paused?limit=25&project_id=prj_1",
		"GET /api/v1/agents/sessions/ses%2F1/state?project_id=prj_1",
		"POST /api/v1/agents/sessions/ses%2F1/pause?project_id=prj_1",
		"POST /api/v1/agents/sessions/ses%2F1/human-reply?project_id=prj_1",
		"POST /api/v1/agents/sessions/ses%2F1/resume?project_id=prj_1",
	}
	if len(calls) != len(expected) {
		t.Fatalf("expected %d calls, got %d (%v)", len(expected), len(calls), calls)
	}
	for i := range expected {
		if calls[i] != expected[i] {
			t.Fatalf("call %d: want %q, got %q", i, expected[i], calls[i])
		}
	}
	if pauseBody["reason"] != "vip" || replyBody["sender_name"] != "Carlos" {
		t.Fatalf("unexpected request bodies: pause=%v reply=%v", pauseBody, replyBody)
	}
}
