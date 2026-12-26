# Leela — Official SDKs, Examples & MCP Guides

**English** | [Español](./README.es.md)

> **Leela** (*by Software Gambit*) is the production AI backend for your applications.
> It does **not** replace Gemini, Claude, or GPT — it handles everything around the model: document memory (RAG) with citations, per-user session memory, Zero-DB live REST tools, encrypted secrets vault, human-in-the-loop (HITL) approvals, SSE streaming, signed webhooks, and an MCP server (`lk_mcp_`).

[Docs](https://leela.softwaregambit.com/docs) · [OpenAPI Reference](https://leela.softwaregambit.com/reference) · [Trust Center](https://leela.softwaregambit.com/security) · [Console](https://leela.softwaregambit.com/admin) · [Efficiency Guide](https://leela.softwaregambit.com/docs/#optimizacion)

---

## Architecture at a Glance

Calling an LLM API is only 10% of shipping AI to production. Leela sits between your application and the model to run the other 90% behind a single REST API, SSE stream, or MCP endpoint.

```mermaid
flowchart LR
    A["Your App (Web / Android / iOS / Backend)"] --> B["Leela (RAG · Sessions · Vault · Permissions · HITL)"]
    B --> C["LLM + Your REST APIs (Zero-DB)"]
```

- **Zero-DB Access:** Leela never connects directly to your transactional databases. Agents only call REST endpoints you explicitly authorize.
- **Per-user isolation:** End-user identity (`session_id`, `session_context`) is propagated deterministically outside the LLM's control.
- **Human-in-the-Loop (HITL):** Routine queries and rule-compliant operations run automatically; sensitive or high-impact actions pause for explicit human approval.

---

## Official SDKs

> All SDKs in this repository are currently being rolled out. Follow release tags (`ts-v*`, `py-v*`, `kotlin-v*`, `flutter-v*`, `go-v*`) or open a request via [Issues](https://github.com/Reti500/leelaengine/issues).

| Language | Path | Target Package | Auth Mode | SSE Streaming | Status |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **TypeScript / JS** | [`sdks/typescript`](./sdks/typescript) | `@leelaengine/sdk` (npm) | Server (`lk_live_` / `lk_test_`) & Client (`lk_pub_`) | Yes | Beta (in repo) |
| **Python** | [`sdks/python`](./sdks/python) | `leela-sdk` (PyPI / `pip` / `uv`) | Server (`lk_live_` / `lk_test_`) & Client (`lk_pub_`) | Yes | Beta (in repo) |
| **Kotlin (Android & KMP)** | [`sdks/kotlin`](./sdks/kotlin) | `leela-kotlin` (Maven / JitPack) | Client (`lk_pub_` / Proxy) | Yes (`Flow`) | Planned |
| **Flutter / Dart** | [`sdks/flutter`](./sdks/flutter) | `leela_flutter` (pub.dev) | Client (`lk_pub_` / Proxy) | Yes (`Stream`) | Planned |
| **Go** | [`sdks/go`](./sdks/go) | `github.com/Reti500/leelaengine/sdks/go` | Server (`lk_live_` / `lk_test_`) & Client (`lk_pub_`) | Yes | Beta (in repo) |

### Important Key Security Rule

- **Server-side SDKs** (`TypeScript Node`, `Python`, `Go`) use `X-API-Key: lk_live_...` or `lk_test_...`. **Never** embed these keys in browsers or mobile apps.
- **Client-side SDKs** (`Flutter`, `Kotlin Android/KMP`, `TypeScript Browser`) use **Public Channel Keys (`lk_pub_...`)** scoped to `/api/v1/public/chat*` (protected by `Allowed Origins`, a fixed agent, rate limits, and daily caps) or route through your own backend proxy.

---

## Quickstart (REST — Optimized Default)

```bash
curl -X POST "https://leela.softwaregambit.com/api/v1/agents/invoke" \
  -H "X-API-Key: lk_live_your_api_key" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "What is the status of order PED-4821?",
    "agent_id": "soporte-pedidos",
    "model": "gemini-2.5-flash",
    "session_id": "usr_42",
    "enable_session_memory": true,
    "enable_google_search": false,
    "client_context": { "screen": "orders_detail", "order_id": "PED-4821" }
  }'
```

For real-time token streaming (Server-Sent Events), call `POST https://leela.softwaregambit.com/api/v1/agents/stream` with the same payload. More examples in [`examples/curl-quickstart`](./examples/curl-quickstart).

---

## MCP Server (`lk_mcp_`)

Connect **Cursor**, **Claude Code**, **Claude Desktop**, **Gemini CLI**, **ChatGPT / OpenAI**, or **Google Antigravity** directly to your Leela project over Streamable HTTP JSON-RPC 2.0:

- **Endpoint:** `https://leela.softwaregambit.com/api/v1/mcp`
- **Auth:** `Authorization: Bearer lk_mcp_...`
- **Built-in guidance:** the `initialize` handshake automatically delivers integration best practices via `result.instructions`.
- **Zero-token helper tools:** `leela_list_models` (valid model catalog) and `leela_get_best_practices` (full optimization rules + copyable AI prompt).

See copy-paste configs in [`examples/mcp-ide-setup`](./examples/mcp-ide-setup).

---

## Security & Outbound Webhooks

- **Zero-DB Access:** agents never receive database credentials or direct DB connections.
- **Scoped API keys:** `lk_live_` (production), `lk_test_` (development), `lk_mcp_` (MCP with granular scopes; permanent agent deletion blocked), and `lk_pub_` (public chat channels only).
- **Deterministic session isolation:** end-user context is attached outside LLM prompts to prevent prompt-injection hijacking.
- **Signed outbound webhooks:** verify `webhook-signature` (`v1,<base64>`) using HMAC-SHA256 over `{webhook-id}.{webhook-timestamp}.{raw_body}` with your `whsec_...` signing secret.

Full policy and disclosure instructions: [`SECURITY.md`](./SECURITY.md) · [Trust Center](https://leela.softwaregambit.com/security).

---

## Efficiency Best Practices (Cut Tokens Up to 65%)

How you call the API matters as much as the prompt. Copy [`ai-rules/leela-best-practices.md`](./ai-rules/leela-best-practices.md) into your `.cursorrules`, `CLAUDE.md`, or `AGENTS.md` so your coding assistant follows all 6 production rules from day one:

1. Validate model names via `GET /api/v1/models` (or `leela_list_models`); prefer `flash` for interactive flows.
2. Pass explicit `agent_id` when the target specialist is known.
3. Use `session_id` + `enable_session_memory: true` without resending full `history`.
4. Keep `enable_google_search: false` unless fresh public web data is needed.
5. Keep `client_context` compact and Live Tool descriptions under 120 characters.
6. Keep `telemetry_only` in production; enable `Debug 15m` or `lk_test_` only while inspecting traces.

Read the full benchmark and guide at [leela.softwaregambit.com/docs/#optimizacion](https://leela.softwaregambit.com/docs/#optimizacion).

---

## Repository Layout

```text
leelaengine/
├── README.md                    # English overview (this file)
├── README.es.md                 # Spanish overview
├── LICENSE                      # MIT License
├── SECURITY.md                  # Responsible disclosure & key hygiene
├── CONTRIBUTING.md              # Contribution & release tag guidelines
├── ai-rules/
│   └── leela-best-practices.md  # Drop-in rules for Cursor / Claude / Codex / Antigravity
├── sdks/
│   ├── typescript/              # @leelaengine/sdk (Node + Browser + SSE)
│   ├── python/                  # leela-sdk (sync + async)
│   ├── kotlin/                  # Android & Kotlin Multiplatform (Ktor + Flow)
│   ├── flutter/                 # Dart / Flutter (Stream)
│   └── go/                      # Go module (net/http stdlib)
├── examples/
│   ├── curl-quickstart/         # REST, SSE, models & best-practices curls
│   ├── mcp-ide-setup/           # MCP configs for popular AI IDEs & CLIs
│   └── web-widget-html/         # 1-line Shadow DOM web widget embed
└── .github/
    ├── ISSUE_TEMPLATE/
    └── PULL_REQUEST_TEMPLATE.md
```

---

## Contributing & License

Contributions, SDK feedback, and minimal examples are welcome — see [`CONTRIBUTING.md`](./CONTRIBUTING.md).
Released under the [MIT License](./LICENSE).
