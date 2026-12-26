# `leela-sdk` — Python SDK

**Status:** Planned (`py-v0.1.0`) · **Target Registry:** PyPI (`pip install leela-sdk` / `uv add leela-sdk`)

Server-side Python SDK (sync + async) powered by `httpx` and typed models, designed for **FastAPI**, **Django**, workers, and data/automation pipelines.

## Auth Mode

- **Server-side only:** uses `X-API-Key: lk_live_...` or `lk_test_...`. Never ship these keys to end-user devices.

## Planned v0.1 Scope

- `LeelaClient` (sync) & `AsyncLeelaClient` (async)
- `agents.invoke(...)` & `agents.stream(...)` (SSE iterator / async iterator)
- `rag.ingest(...)`, `rag.query(...)`, `rag.delete(...)`
- `workflows.enqueue(...)` & `workflows.batch(...)` (idempotent bulk tasks)
- `agents.confirm_action(...)` (Human-in-the-Loop approval)
- `models.list()` & `best_practices.get()`
- `webhooks.verify_signature(...)` (Standard Webhooks HMAC-SHA256)
- Optimized defaults (`enable_google_search: false`, `enable_session_memory: true` when `session_id` is passed)

Until published, use the REST examples in [`../../examples/curl-quickstart`](../../examples/curl-quickstart).
