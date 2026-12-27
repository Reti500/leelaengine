import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  LeelaAuthError,
  LeelaClient,
  LeelaConfigError,
  LeelaQuotaError,
  LeelaRateLimitError,
  LeelaValidationError,
} from "../dist/esm/index.js";

function jsonResponse(body: unknown, status = 200, headers?: Record<string, string>): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", ...headers },
  });
}

function sseResponse(payload: string): Response {
  const encoder = new TextEncoder();
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      controller.enqueue(encoder.encode(payload));
      controller.close();
    },
  });
  return new Response(stream, {
    status: 200,
    headers: { "Content-Type": "text/event-stream" },
  });
}

describe("LeelaClient", () => {
  it("rejects missing keys and public lk_pub_ keys", () => {
    assert.throws(() => new LeelaClient({ apiKey: "   " }), LeelaConfigError);
    assert.throws(() => new LeelaClient({ apiKey: "lk_pub_12345" }), LeelaConfigError);
  });

  it("applies optimized defaults on agents.invoke and allows overrides", async () => {
    const calls: Array<{ url: string; init: RequestInit | undefined; body: Record<string, unknown> }> = [];
    const client = new LeelaClient({
      apiKey: "lk_live_test",
      baseUrl: "https://api.example.com///",
      fetch: async (input, init) => {
        const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};
        calls.push({ url: String(input), init, body });
        return jsonResponse({
          trace_id: "trc_1",
          status: "completed",
          summary: "En camino",
          steps_executed: [],
          sources: [],
          realtime_data: {},
          total_latency_ms: 420,
          llm_engine: "gemini-2.5-flash",
          total_tokens: 1850,
        });
      },
    });

    const res = await client.agents.invoke({
      prompt: "Estatus pedido PED-1",
      agent_id: "soporte-pedidos",
      session_id: "usr_42",
    });

    assert.equal(res.summary, "En camino");
    assert.equal(calls[0]?.url, "https://api.example.com/api/v1/agents/invoke");
    assert.equal((calls[0]?.init?.headers as Record<string, string>)["X-API-Key"], "lk_live_test");
    assert.equal(calls[0]?.body.enable_google_search, false);
    assert.equal(calls[0]?.body.enable_session_memory, true);

    await client.agents.invoke({
      prompt: "Noticias de hoy",
      enable_google_search: true,
      session_id: "usr_42",
      history: [{ role: "user", content: "Hola" }],
    });
    assert.equal(calls[1]?.body.enable_google_search, true);
    assert.equal(calls[1]?.body.enable_session_memory, undefined);
  });

  it("streams named SSE events from agents.stream", async () => {
    const client = new LeelaClient({
      apiKey: "lk_test_key",
      fetch: async () =>
        sseResponse(
          'event: step\ndata: {"agent_name":"RAG","status":"ok"}\n\n' +
            'event: run_complete\ndata: {"summary":"Listo","total_tokens":900}\n\n'
        ),
    });

    const events = [];
    for await (const evt of client.agents.stream({ prompt: "Hola" })) {
      events.push(evt);
    }

    assert.equal(events.length, 2);
    assert.equal(events[0]?.event, "step");
    assert.equal(events[0]?.data.agent_name, "RAG");
    assert.equal(events[1]?.event, "run_complete");
    assert.equal(events[1]?.data.summary, "Listo");
  });

  it("supports confirmAction, clearSession, rag, models, and bestPractices", async () => {
    const requested: string[] = [];
    const client = new LeelaClient({
      apiKey: "lk_live_all",
      baseUrl: "https://api.example.com",
      fetch: async (input, init) => {
        requested.push(`${init?.method ?? "GET"} ${String(input)}`);
        return jsonResponse({ ok: true });
      },
    });

    await client.agents.confirmAction({ action_id: "act_1", approved: true });
    await client.agents.clearSession("usr 42");
    await client.rag.ingest({ title: "Manual", content: "Contenido suficiente para indexar." });
    await client.rag.query({ query: "politica de devolucion", namespace: "usr_42" });
    await client.rag.listDocuments({ namespace: "usr_42", include_global: true });
    await client.rag.deleteDocument("doc_1");
    await client.models.list();
    await client.bestPractices.get("en");

    assert.deepEqual(requested, [
      "POST https://api.example.com/api/v1/agents/confirm-action",
      "DELETE https://api.example.com/api/v1/agents/sessions/usr%2042",
      "POST https://api.example.com/api/v1/rag/documents",
      "POST https://api.example.com/api/v1/rag/query",
      "GET https://api.example.com/api/v1/rag/documents?namespace=usr_42&include_global=true",
      "DELETE https://api.example.com/api/v1/rag/documents/doc_1",
      "GET https://api.example.com/api/v1/models",
      "GET https://api.example.com/api/v1/best-practices?lang=en",
    ]);
  });

  it("maps HTTP error statuses to typed SDK errors", async () => {
    const cases: Array<{
      status: number;
      expected: new (...args: never[]) => Error;
      headers?: Record<string, string>;
    }> = [
      { status: 401, expected: LeelaAuthError },
      { status: 402, expected: LeelaQuotaError },
      { status: 429, expected: LeelaRateLimitError, headers: { "Retry-After": "12" } },
      { status: 400, expected: LeelaValidationError },
    ];

    for (const tc of cases) {
      const client = new LeelaClient({
        apiKey: "lk_live_err",
        fetch: async () => jsonResponse({ detail: `err-${tc.status}` }, tc.status, tc.headers),
      });

      await assert.rejects(
        () => client.models.list(),
        (err: unknown) => {
          assert.ok(err instanceof tc.expected);
          if (err instanceof LeelaRateLimitError) {
            assert.equal(err.retryAfterSeconds, 12);
          }
          return true;
        }
      );
    }
  });

  it("supports live human handoff session endpoints", async () => {
    const calls: Array<{ method: string; url: string; body?: Record<string, unknown> }> = [];
    const client = new LeelaClient({
      apiKey: "lk_live_handoff",
      baseUrl: "https://api.example.com",
      fetch: async (input, init) => {
        const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : undefined;
        calls.push({ method: init?.method ?? "GET", url: String(input), body });
        return jsonResponse({
          sessions: [],
          count: 0,
          session_id: "ses_1",
          is_ai_paused: true,
          delivered_to_channel: true,
          session: { session_id: "ses_1", is_ai_paused: true, messages: [] },
        });
      },
    });

    await client.agents.listPausedSessions({ limit: 25, project_id: "prj_1" });
    await client.agents.getSessionState("ses/1", { project_id: "prj_1" });
    await client.agents.pauseSession(
      "ses/1",
      { duration_minutes: 45, reason: "vip_escalation", assigned_to: "op_1" },
      { project_id: "prj_1" }
    );
    await client.agents.sendHumanReply(
      "ses/1",
      { message: "Hola, soy Carlos.", sender_name: "Carlos" },
      { project_id: "prj_1" }
    );
    await client.agents.resumeSession("ses/1", { project_id: "prj_1" });

    assert.deepEqual(
      calls.map((c) => `${c.method} ${c.url}`),
      [
        "GET https://api.example.com/api/v1/agents/sessions/paused?limit=25&project_id=prj_1",
        "GET https://api.example.com/api/v1/agents/sessions/ses%2F1/state?project_id=prj_1",
        "POST https://api.example.com/api/v1/agents/sessions/ses%2F1/pause?project_id=prj_1",
        "POST https://api.example.com/api/v1/agents/sessions/ses%2F1/human-reply?project_id=prj_1",
        "POST https://api.example.com/api/v1/agents/sessions/ses%2F1/resume?project_id=prj_1",
      ]
    );
    assert.deepEqual(calls[2]?.body, {
      duration_minutes: 45,
      reason: "vip_escalation",
      assigned_to: "op_1",
    });
    assert.deepEqual(calls[3]?.body, {
      message: "Hola, soy Carlos.",
      sender_name: "Carlos",
    });
  });
});
