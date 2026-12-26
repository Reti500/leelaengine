# `@leelaengine/sdk` — TypeScript / JavaScript SDK

**Status:** Planned (`ts-v0.1.0`) · **Target Registry:** npm

Zero-dependency TypeScript/JavaScript SDK built on native `fetch` and standard SSE parsing, targeting **Node.js 18+**, **Bun**, **Edge runtimes**, and **browsers**.

## Two Explicit Auth Modes

- **Server (`LeelaServerClient`):** uses `X-API-Key: lk_live_...` or `lk_test_...` for full API access (agents, RAG, workflows/batches, HITL approvals, webhook verification). **Never** bundle server keys in frontend code.
- **Browser / Client (`LeelaPublicChatClient`):** uses `X-Public-Key: lk_pub_...` scoped strictly to `/api/v1/public/chat*`, or connects through your own backend proxy.

## Planned v0.1 Scope

- `agents.invoke(...)` & `agents.stream(...)` (typed SSE events)
- `rag.ingest(...)`, `rag.query(...)`, `rag.listDocuments(...)`
- `publicChat.send(...)` & `publicChat.stream(...)`
- `models.list()` & `bestPractices.get()`
- `webhooks.verifySignature(...)` (Standard Webhooks HMAC-SHA256)
- Optimized defaults (`enable_google_search: false`, `enable_session_memory: true` when `session_id` is passed)

Until published, use the REST examples in [`../../examples/curl-quickstart`](../../examples/curl-quickstart) or the 1-line web widget in [`../../examples/web-widget-html`](../../examples/web-widget-html).
