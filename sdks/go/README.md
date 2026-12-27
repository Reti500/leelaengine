# `sdks/go` — Go SDK (`package leela`)

**Status:** Beta (in repo) · **Module:** `github.com/Reti500/leelaengine/sdks/go` · **External deps:** `0`

Zero-dependency Go client built strictly on the standard library (`net/http`, `context`, `encoding/json`, `crypto/hmac`) targeting **Go 1.22+**.

## Two Explicit Auth Modes

- **Server (`leela.NewClient`):** uses `X-API-Key: lk_live_...` or `lk_test_...` for full API access (agents, RAG, HITL approvals, models, best practices, webhook verification). Rejects `lk_pub_` keys.
- **Client / Public (`leela.NewPublicChatClient`):** uses `X-Public-Key: lk_pub_...` scoped to `/api/v1/public/chat*`, or routes through your own backend proxy. Rejects `lk_live_`, `lk_test_`, and `lk_mcp_` keys.

## Quickstart (`NewClient`)

```go
package main

import (
	"context"
	"fmt"
	"log"
	"os"

	leela "github.com/Reti500/leelaengine/sdks/go"
)

func main() {
	client, err := leela.NewClient(os.Getenv("LEELA_API_KEY"))
	if err != nil {
		log.Fatal(err)
	}

	// Optimized defaults are applied automatically:
	// - EnableGoogleSearch: false (unless explicitly passed)
	// - EnableSessionMemory: true when SessionID is set without History
	reply, err := client.Agents.Invoke(context.Background(), leela.AgentInvokeRequest{
		Prompt:        "What is the status of order PED-4821?",
		AgentID:       "soporte-pedidos",
		Model:         "gemini-2.5-flash",
		SessionID:     "usr_42",
		ClientContext: map[string]any{"screen": "orders_detail", "order_id": "PED-4821"},
	})
	if err != nil {
		log.Fatal(err)
	}

	fmt.Println(reply.Summary)
}
```

### Streaming (SSE)

```go
stream, err := client.Agents.Stream(ctx, leela.AgentInvokeRequest{
	Prompt:    "Summarize our return policy.",
	AgentID:   "soporte-pedidos",
	SessionID: "usr_42",
})
if err != nil {
	log.Fatal(err)
}
defer stream.Close()

for stream.Next() {
	evt := stream.Event()
	fmt.Println(evt.Event, evt.Data)
}
if err := stream.Err(); err != nil {
	log.Fatal(err)
}
```

### Live Handoff to Human

```go
paused, err := client.Agents.ListPausedSessions(ctx, &leela.ListPausedSessionsParams{ProjectID: "prj_1"})
_, err = client.Agents.PauseSession(ctx, "usr_42", leela.SessionPauseRequest{DurationMinutes: 30, Reason: "billing"}, nil)
_, err = client.Agents.SendHumanReply(ctx, "usr_42", leela.SessionHumanReplyRequest{
	Message:    "Hi, I am Ana from support.",
	SenderName: "Ana",
}, nil)
_, err = client.Agents.ResumeSession(ctx, "usr_42", nil)
```

### Webhook Signature Verification (Standard Webhooks HMAC-SHA256)

```go
ok := leela.VerifyWebhookSignature(leela.VerifyWebhookOptions{
	Secret:  os.Getenv("LEELA_WEBHOOK_SECRET"), // whsec_...
	Payload: rawBody,
	Headers: r.Header,
})
if !ok {
	http.Error(w, "invalid signature", http.StatusUnauthorized)
	return
}
```

## Public Chat Client (`NewPublicChatClient`)

```go
chat, err := leela.NewPublicChatClient(
	leela.WithPublicKey("lk_pub_your_channel_key"),
	leela.WithChannelID("ch_your_channel_id"),
)
```

## Local Development

```bash
cd sdks/go
go vet ./...
go test -race -v ./...
```

## Releasing (`sdks/go/vX.Y.Z`)

Go submodule tags must use the `sdks/go/vX.Y.Z` prefix (immutable once cached by `proxy.golang.org`). The [`.github/workflows/release-go.yml`](../../.github/workflows/release-go.yml) workflow supports **three safe triggers**:

1. **Bump [`VERSION`](./VERSION)** (e.g. `0.1.0` → `0.1.1`) and push to `main`.
2. **Add a commit marker** in a commit touching `sdks/go/`: `[release-go:patch]`, `[release-go:minor]`, or `[release-go:major]`.
3. **Run manually** via GitHub Actions (`workflow_dispatch`) with `patch` / `minor` / `major` / `from_version_file` and optional `dry_run`.

Before tagging, the workflow enforces 4 guards: `main` branch only, tag must not already exist, real changes under `sdks/go/` since the last tag, and passing `go vet ./...` + `go test -race -v ./...`. It then creates the GitHub Release and warms `proxy.golang.org`.
