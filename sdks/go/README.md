# `sdks/go` — Go SDK

**Status:** Planned (`go-v0.1.0`) · **Target Import:** `github.com/Reti500/leelaengine/sdks/go`

Zero-dependency Go client built on the standard library (`net/http`, `context`, `encoding/json`) for high-throughput backend services.

## Auth Mode

- **Server-side only:** uses `X-API-Key: lk_live_...` or `lk_test_...`. Never expose server keys to end-user clients.

## Planned v0.1 Scope

- `Client.Invoke(ctx, req)`
- `Client.Stream(ctx, req)` (SSE event callback / channel)
- `Client.RAGQuery(ctx, req)` & `Client.RAGIngest(ctx, req)`
- `Client.ListModels(ctx)` & `Client.BestPractices(ctx, lang)`
- `webhooks.VerifySignature(secret, headers, rawBody)` (Standard Webhooks HMAC-SHA256)
- Optimized defaults (`enable_google_search: false`, `enable_session_memory: true` when `session_id` is set)

Until published, use the REST examples in [`../../examples/curl-quickstart`](../../examples/curl-quickstart).
