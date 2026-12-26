# Leela Core — Efficiency & Integration Best Practices

Copy this file into your project's `.cursorrules`, `CLAUDE.md`, `AGENTS.md`, or system prompt so your AI coding assistant integrates **Leela** cleanly and efficiently from day one.

> Official guide & benchmark: https://leela.softwaregambit.com/docs/#optimizacion
> Zero-token REST endpoint: `GET https://leela.softwaregambit.com/api/v1/best-practices?lang=en` (or `?lang=es`)
> Zero-token MCP tool: `leela_get_best_practices`

## Real Reference Benchmark

On a multi-step flow with a live tool and a specialist:
- **Unoptimized** (no `agent_id`, duplicated `history`, `pro` model, web grounding on): `~7,535 tok · 6.72s`
- **Optimized** (applying the 6 rules below): `~2,100 tok · 2.40s` (**-65% tokens · 2.5× faster**)

## The 6 Production Rules

| # | Practice | Do this | Avoid this | Impact |
| :-: | :--- | :--- | :--- | :--- |
| **01** | **Direct routing** | Pass `agent_id` when your screen or flow already knows which specialist should respond. | Letting the Supervisor re-route every turn when the target is fixed. | -1 to -2 LLM calls (~35–50% fewer tokens) |
| **02** | **Session memory** | Use `session_id` with `enable_session_memory: true` and let Leela manage the sliding window. | Resending the full `history` array alongside `session_id`. | Avoids duplicate context |
| **03** | **Web search (Grounding)** | Keep `enable_google_search: false` by default; enable it only for recent public web data. | Leaving it `true` on internal chatbots or flows served by your APIs/RAG. | Saves Grounding surcharge |
| **04** | **Compact context & tools** | Send lean `client_context` (IDs, view, role) and Live Tool descriptions under 120 chars. | Pasting large JSON dumps or long paragraphs into every tool. | Smaller base prompt every turn |
| **05** | **Valid model & right tier** | Check valid models via `GET /api/v1/models` (or MCP `leela_list_models`); use `flash` for interactive flows and reserve `pro` for complex analysis. | Hardcoding unsupported names or using `pro` for frequent lookups. | Zero 400 errors or 4× surcharge |
| **06** | **Safe debugging** | Keep `telemetry_only` in production; turn on `Debug 15m` (`POST /api/v1/projects/{project_id}/debug-traces`) or use `lk_test_` only while inspecting traces. | Leaving full payloads permanently enabled in production. | Privacy by default |

## Copyable Prompt for AI Coding Agents (EN)

```text
When integrating with Leela Core, follow these 6 production efficiency rules:
1. Validate model names with GET /api/v1/models (or MCP leela_list_models) before passing 'model'. Use flash models for interactive flows and reserve pro for complex analysis.
2. Pass explicit 'agent_id' in POST /api/v1/agents/invoke or /stream when the target specialist is known (avoids 1-2 extra Supervisor LLM calls).
3. Use 'session_id' with 'enable_session_memory: true' and do NOT resend the full 'history' array every turn.
4. Keep 'enable_google_search: false' by default; enable it only when recent public web data is required.
5. Keep 'client_context' compact (IDs, view, role) and Live Tool descriptions under 120 characters.
6. Keep trace mode as 'telemetry_only' in production; use Debug 15m (POST /api/v1/projects/{project_id}/debug-traces) or 'lk_test_' keys only while debugging.
Audit our current Leela Core calls and apply these changes without altering business behavior.
```

## Prompt listo para agentes de código (ES)

```text
Al integrar nuestra app con Leela Core, aplica estas 6 reglas de eficiencia en producción:
1. Consulta los modelos válidos en GET /api/v1/models (o MCP leela_list_models) antes de enviar 'model'. Usa modelos flash para flujos interactivos y reserva pro para análisis complejo.
2. Envía 'agent_id' explícito en POST /api/v1/agents/invoke o /stream cuando ya se conoce al especialista destino (ahorra 1-2 llamadas LLM extra del Supervisor).
3. Usa 'session_id' con 'enable_session_memory: true' y NO reenvíes 'history' completo en cada turno.
4. Mantén 'enable_google_search: false' por defecto; actívalo solo cuando necesites datos públicos recientes de la web.
5. Mantén 'client_context' compacto (IDs, vista, rol) y descripciones de Live Tools menores a 120 caracteres.
6. Deja 'telemetry_only' en producción; activa Debug 15m (POST /api/v1/projects/{project_id}/debug-traces) o llaves 'lk_test_' solo mientras depuras.
Revisa nuestras llamadas actuales a Leela Core y aplica estos ajustes sin cambiar la lógica de negocio.
```

## Recommended Payload (`POST /api/v1/agents/invoke`)

```json
{
  "prompt": "What is the status of order PED-4821?",
  "agent_id": "soporte-pedidos",
  "model": "gemini-2.5-flash",
  "session_id": "usr_42",
  "enable_session_memory": true,
  "enable_google_search": false,
  "client_context": {
    "screen": "orders_detail",
    "order_id": "PED-4821",
    "role": "customer"
  }
}
```
