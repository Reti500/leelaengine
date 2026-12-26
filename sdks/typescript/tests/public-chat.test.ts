import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { LeelaConfigError, LeelaPublicChatClient } from "../dist/esm/index.js";

describe("LeelaPublicChatClient", () => {
  it("forbids private server and MCP keys in client apps", () => {
    for (const forbidden of ["lk_live_secret", "lk_test_secret", "lk_mcp_secret"]) {
      assert.throws(() => new LeelaPublicChatClient({ publicKey: forbidden }), LeelaConfigError);
    }
    assert.throws(() => new LeelaPublicChatClient({}), LeelaConfigError);
  });

  it("fetches channel config and sends messages with X-Public-Key", async () => {
    const calls: Array<{ url: string; headers: Record<string, string>; body?: string }> = [];
    const client = new LeelaPublicChatClient({
      publicKey: "lk_pub_abc",
      channelId: "ch_demo",
      baseUrl: "https://api.example.com",
      fetch: async (input, init) => {
        calls.push({
          url: String(input),
          headers: (init?.headers ?? {}) as Record<string, string>,
          body: init?.body ? String(init.body) : undefined,
        });
        return new Response(JSON.stringify({ public_id: "ch_demo", summary: "Hola!" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      },
    });

    const cfg = await client.getConfig();
    assert.equal(cfg.public_id, "ch_demo");
    assert.equal(calls[0]?.url, "https://api.example.com/api/v1/public/channels/ch_demo/config");

    const reply = await client.send({ prompt: "Hola", visitor_id: "vis_1" });
    assert.equal(reply.summary, "Hola!");
    assert.equal(calls[1]?.headers["X-Public-Key"], "lk_pub_abc");
    assert.equal(JSON.parse(calls[1]?.body ?? "{}").channel_id, "ch_demo");
  });

  it("streams JSON-embedded SSE events from /public/chat/stream", async () => {
    const encoder = new TextEncoder();
    const client = new LeelaPublicChatClient({
      publicKey: "lk_pub_stream",
      channelId: "ch_demo",
      fetch: async () =>
        new Response(
          new ReadableStream<Uint8Array>({
            start(controller) {
              controller.enqueue(
                encoder.encode(
                  'data: {"event":"run_start","session_id":"pub_1"}\n\n' +
                    'data: {"event":"answer_chunk","text":"Hola "}\n\n' +
                    'data: {"event":"run_complete","summary":"Hola mundo"}\n\n'
                )
              );
              controller.close();
            },
          }),
          { status: 200, headers: { "Content-Type": "text/event-stream" } }
        ),
    });

    const events = [];
    for await (const evt of client.stream({ prompt: "Saluda" })) {
      events.push(evt);
    }

    assert.deepEqual(
      events.map((e) => e.event),
      ["run_start", "answer_chunk", "run_complete"]
    );
    assert.equal(events[1]?.data.text, "Hola ");
    assert.equal(events[2]?.data.summary, "Hola mundo");
  });
});
