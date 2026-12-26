import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { parseSseStream } from "../dist/esm/index.js";

describe("parseSseStream", () => {
  it("handles split multi-byte UTF-8 chunks, CRLF, comments, and multiline data", async () => {
    const raw =
      ":keep-alive\r\n\r\n" +
      'event: message_delta\r\ndata: {"text":"Café ' +
      '🚀"}\r\n\r\n' +
      'data: {"event":"done",\n' +
      'data: "ok":true}\n\n';

    const bytes = new TextEncoder().encode(raw);
    const stream = new ReadableStream<Uint8Array>({
      start(controller) {
        // Slice at 3 bytes to guarantee splitting multi-byte UTF-8 characters
        for (let i = 0; i < bytes.length; i += 3) {
          controller.enqueue(bytes.slice(i, i + 3));
        }
        controller.close();
      },
    });

    const events = [];
    for await (const evt of parseSseStream<Record<string, unknown>>(stream)) {
      events.push(evt);
    }

    assert.equal(events.length, 2);
    assert.equal(events[0]?.event, "message_delta");
    assert.equal(events[0]?.data.text, "Café 🚀");
    assert.equal(events[1]?.event, "done");
    assert.equal(events[1]?.data.ok, true);
  });
});
