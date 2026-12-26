# cURL Quickstart (Optimized Defaults)

Replace `lk_live_your_api_key` with your server-side API key (`lk_live_` or `lk_test_`).

## 1. Synchronous Invocation (`POST /api/v1/agents/invoke`)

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
    "client_context": {
      "screen": "orders_detail",
      "order_id": "PED-4821",
      "role": "customer"
    }
  }'
```

## 2. Streaming Response (SSE — `POST /api/v1/agents/stream`)

```bash
curl -N -X POST "https://leela.softwaregambit.com/api/v1/agents/stream" \
  -H "X-API-Key: lk_live_your_api_key" \
  -H "Accept: text/event-stream" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Summarize our return policy and cite the exact section.",
    "agent_id": "soporte-pedidos",
    "model": "gemini-2.5-flash",
    "session_id": "usr_42",
    "enable_session_memory": true,
    "enable_google_search": false
  }'
```

## 3. List Valid Models (0 tokens)

```bash
curl -X GET "https://leela.softwaregambit.com/api/v1/models"
```

## 4. Fetch Best Practices (0 tokens, `es` or `en`)

```bash
curl -X GET "https://leela.softwaregambit.com/api/v1/best-practices?lang=en"
```
