# `leela-sdk` — Python SDK (`leela_sdk`)

**Status:** Beta (in repo — not yet published to PyPI) · **Version:** `0.1.0` · **Runtime dep:** `httpx>=0.27.0`

Typed Python SDK with full **sync** (`LeelaClient`) and **async** (`AsyncLeelaClient`) parity for **FastAPI**, **Django**, workers, and automation pipelines — requiring **Python 3.10+**.

## Two Explicit Auth Modes

- **Server (`LeelaClient` / `AsyncLeelaClient`):** uses `X-API-Key: lk_live_...` or `lk_test_...` for agents, RAG, workflows/batches, HITL approvals, models, best practices, and webhook verification. Rejects `lk_pub_` keys.
- **Client / Public (`LeelaPublicChatClient` / `AsyncLeelaPublicChatClient`):** uses `X-Public-Key: lk_pub_...` scoped to `/api/v1/public/chat*`, or routes through your own backend proxy. Rejects `lk_live_`, `lk_test_`, and `lk_mcp_` keys.

## Quickstart (Sync)

```python
import os
from leela_sdk import LeelaClient

with LeelaClient(os.environ["LEELA_API_KEY"]) as leela:
    # Optimized defaults are applied automatically:
    # - enable_google_search=False (unless explicitly passed)
    # - enable_session_memory=True when session_id is passed without history
    reply = leela.agents.invoke(
        "What is the status of order PED-4821?",
        agent_id="soporte-pedidos",
        model="gemini-2.5-flash",
        session_id="usr_42",
        client_context={"screen": "orders_detail", "order_id": "PED-4821"},
    )
    print(reply["summary"])
```

## Quickstart (Async + Streaming SSE)

```python
import os
from leela_sdk import AsyncLeelaClient

async def main() -> None:
    async with AsyncLeelaClient(os.environ["LEELA_API_KEY"]) as leela:
        async for evt in leela.agents.stream(
            "Summarize our return policy.",
            agent_id="soporte-pedidos",
            session_id="usr_42",
        ):
            print(evt.event, evt.data)
```

## RAG, Workflows (Batch / Idempotency) & Webhooks

```python
from leela_sdk import LeelaClient, verify_webhook_signature

with LeelaClient("lk_live_your_api_key") as leela:
    leela.rag.ingest(title="Returns Policy", content="Items can be returned within 30 days...")
    rag = leela.rag.query("How long do returns take?")

    task = leela.workflows.enqueue(
        "wf_invoices",
        prompt="Classify invoice INV-102",
        idempotency_key="inv-102-v1",
    )
    batch = leela.workflows.batch(
        "wf_invoices",
        tasks=[{"prompt": "INV-103"}, {"prompt": "INV-104"}],
    )

ok = verify_webhook_signature(
    secret=os.environ["LEELA_WEBHOOK_SECRET"],  # whsec_...
    payload=raw_body_bytes,
    headers=request.headers,
)
```

## Live Handoff to Human

```python
with LeelaClient("lk_live_your_api_key") as leela:
    paused = leela.agents.list_paused_sessions(project_id="prj_1")
    leela.agents.pause_session("usr_42", duration_minutes=30, reason="billing")
    leela.agents.send_human_reply(
        "usr_42",
        "Hi, I am Ana from support.",
        sender_name="Ana",
    )
    leela.agents.resume_session("usr_42")
```

## Local Development

```bash
cd sdks/python
pip install -e ".[dev]"
ruff check .
pytest -v
```

## Releasing & PyPI Trusted Publishing (`py-vX.Y.Z`)

The [`.github/workflows/release-python.yml`](../../.github/workflows/release-python.yml) workflow supports **three safe triggers**:

1. **Bump `version = "X.Y.Z"` in [`pyproject.toml`](./pyproject.toml)** and push to `main`.
2. **Add a commit marker** in a commit touching `sdks/python/`: `[release-python:patch]`, `[release-python:minor]`, or `[release-python:major]`.
3. **Run manually** via GitHub Actions (`workflow_dispatch`) with `patch` / `minor` / `major` / `from_pyproject` and optional `dry_run`.

Before tagging and publishing via OIDC (no stored PyPI API tokens), the workflow enforces 4 guards: `main` branch only, tag `py-vX.Y.Z` must not already exist, real changes under `sdks/python/` beyond the version line since the last tag, and passing `ruff check`, `pytest -v`, `python -m build`, and `twine check`.

### One-Time Trusted Publisher Setup (Option B)

1. Create an account on [pypi.org](https://pypi.org) and enable **2FA**.
2. Go to **Account → Publishing → Add a new pending publisher** and enter:
   - **PyPI Project Name:** `leela-sdk`
   - **Owner:** `Reti500`
   - **Repository name:** `leelaengine`
   - **Workflow name:** `release-python.yml`
   - **Environment name:** `pypi`
3. In GitHub → **Settings → Environments**, create an environment named **`pypi`**.
4. Run **Actions → Release Python SDK → Run workflow → `from_pyproject`** (optionally test with `dry_run: true` first).
