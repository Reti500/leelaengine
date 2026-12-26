package leela

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestPublicChatClientValidation(t *testing.T) {
	for _, forbidden := range []string{"lk_live_secret", "lk_test_secret", "lk_mcp_secret"} {
		if _, err := NewPublicChatClient(WithPublicKey(forbidden)); !errors.Is(err, ErrInvalidConfig) {
			t.Fatalf("expected ErrInvalidConfig for %s, got %v", forbidden, err)
		}
	}
	if _, err := NewPublicChatClient(); !errors.Is(err, ErrInvalidConfig) {
		t.Fatalf("expected ErrInvalidConfig for empty config, got %v", err)
	}
}

func TestPublicChatClientConfigSendAndStream(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/api/v1/public/channels/ch_demo/config":
			w.Header().Set("Content-Type", "application/json")
			_, _ = w.Write([]byte(`{"public_id":"ch_demo","name":"Web","status":"active"}`))
		case "/api/v1/public/chat":
			if r.Header.Get("X-Public-Key") != "lk_pub_abc" {
				t.Errorf("missing X-Public-Key header")
			}
			var body PublicChatRequest
			_ = json.NewDecoder(r.Body).Decode(&body)
			if body.ChannelID != "ch_demo" {
				t.Errorf("expected default channel ch_demo, got %q", body.ChannelID)
			}
			w.Header().Set("Content-Type", "application/json")
			_, _ = w.Write([]byte(`{"summary":"Hola!","session_id":"pub_1","sources":[],"hitl_pending":false,"total_tokens":120,"show_branding":true}`))
		case "/api/v1/public/chat/stream":
			w.Header().Set("Content-Type", "text/event-stream")
			_, _ = w.Write([]byte("data: {\"event\":\"run_start\",\"session_id\":\"pub_1\"}\n\ndata: {\"event\":\"answer_chunk\",\"text\":\"Hola \"}\n\ndata: {\"event\":\"run_complete\",\"summary\":\"Hola mundo\"}\n\n"))
		default:
			t.Errorf("unexpected path: %s", r.URL.Path)
			w.WriteHeader(http.StatusNotFound)
		}
	}))
	defer srv.Close()

	client, err := NewPublicChatClient(
		WithPublicKey("lk_pub_abc"),
		WithChannelID("ch_demo"),
		WithPublicBaseURL(srv.URL),
	)
	if err != nil {
		t.Fatalf("NewPublicChatClient: %v", err)
	}

	ctx := context.Background()
	cfg, err := client.GetConfig(ctx, "")
	if err != nil || cfg.PublicID != "ch_demo" {
		t.Fatalf("GetConfig: cfg=%+v err=%v", cfg, err)
	}

	reply, err := client.Send(ctx, PublicChatRequest{Prompt: "Hola", VisitorID: "vis_1"})
	if err != nil || reply.Summary != "Hola!" {
		t.Fatalf("Send: reply=%+v err=%v", reply, err)
	}

	stream, err := client.Stream(ctx, PublicChatRequest{Prompt: "Saluda"})
	if err != nil {
		t.Fatalf("Stream: %v", err)
	}
	defer stream.Close()

	var names []string
	var chunk any
	var summary any
	for stream.Next() {
		evt := stream.Event()
		names = append(names, evt.Event)
		if evt.Event == "answer_chunk" {
			chunk = evt.Data["text"]
		}
		if evt.Event == "run_complete" {
			summary = evt.Data["summary"]
		}
	}
	if err := stream.Err(); err != nil {
		t.Fatalf("stream.Err: %v", err)
	}
	if len(names) != 3 || names[0] != "run_start" || names[1] != "answer_chunk" || names[2] != "run_complete" {
		t.Fatalf("unexpected event sequence: %v", names)
	}
	if chunk != "Hola " || summary != "Hola mundo" {
		t.Fatalf("unexpected stream data: chunk=%v summary=%v", chunk, summary)
	}
}
