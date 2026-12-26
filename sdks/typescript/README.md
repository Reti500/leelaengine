# `@leelaengine/sdk` — TypeScript / JavaScript SDK

**Status:** Beta (in repo — not yet published to npm) · **Version:** `0.1.0` · **Runtime deps:** `0`

Zero-dependency TypeScript/JavaScript SDK built on native `fetch`, Web Crypto API (`crypto.subtle`), and standard SSE parsing. Targets **Node.js 18+**, **Bun**, **Edge runtimes**, and **browsers**, with dual ESM + CommonJS + `.d.ts` output.

## Two Explicit Auth Modes

- **Server (`LeelaClient`):** uses `X-API-Key: lk_live_...` or `lk_test_...` for full API access (agents, RAG, HITL approvals, models, best practices, webhook verification). Rejects `lk_pub_` keys at construction time.
- **Browser / Client (`LeelaPublicChatClient`):** uses `X-Public-Key: lk_pub_...` scoped to `/api/v1/public/chat*`, or routes through your own backend proxy. Rejects `lk_live_`, `lk_test_`, and `lk_mcp_` keys at construction time.

## Server Usage (`LeelaClient`)

```ts
import { LeelaClient } from "@leelaengine/sdk";

const leela = new LeelaClient({
  apiKey: process.env.LEELA_API_KEY!, // lk_live_... or lk_test_...
});

// Optimized defaults are applied automatically:
// - enable_google_search: false (unless explicitly passed)
// - enable_session_memory: true when session_id is set without history
const reply = await leela.agents.invoke({
  prompt: "What is the status of order PED-4821?",
  agent_id: "soporte-pedidos",
  model: "gemini-2.5-flash",
  session_id: "usr_42",
  client_context: { screen: "orders_detail", order_id: "PED-4821" },
});

console.log(reply.summary);
```

### Streaming (SSE)

```ts
for await (const evt of leela.agents.stream({
  prompt: "Summarize our return policy.",
  agent_id: "soporte-pedidos",
  session_id: "usr_42",
})) {
  console.log(evt.event, evt.data);
}
```

### RAG, Models & Best Practices

```ts
await leela.rag.ingest({
  title: "Returns Policy",
  content: "Items can be returned within 30 days...",
  tags: ["support"],
});

const rag = await leela.rag.query({ query: "How long do returns take?" });
const models = await leela.models.list();
const tips = await leela.bestPractices.get("en");
```

### Webhook Signature Verification (Standard Webhooks HMAC-SHA256)

```ts
import { verifyWebhookSignature } from "@leelaengine/sdk";

const ok = await verifyWebhookSignature({
  secret: process.env.LEELA_WEBHOOK_SECRET!, // whsec_...
  payload: rawBodyString,
  headers: request.headers, // Headers or Node IncomingHttpHeaders
});

if (!ok) {
  return new Response("Invalid signature", { status: 401 });
}
```

## Client / Browser Usage (`LeelaPublicChatClient`)

```ts
import { LeelaPublicChatClient } from "@leelaengine/sdk";

const chat = new LeelaPublicChatClient({
  publicKey: "lk_pub_your_channel_key",
  channelId: "ch_your_channel_id",
});

for await (const evt of chat.stream({ prompt: "Hi!", visitor_id: "vis_123" })) {
  if (evt.event === "answer_chunk") {
    process.stdout.write(String(evt.data.text ?? ""));
  }
}
```

## Local Development

```bash
cd sdks/typescript
npm install
npm run typecheck
npm run build
npm test
```
