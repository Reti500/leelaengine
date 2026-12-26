export interface ParsedSseEvent<T = Record<string, unknown>> {
  event: string;
  data: T;
  rawData: string;
}

function flushBlock<T>(
  block: string
): ParsedSseEvent<T> | null {
  const lines = block.split("\n");
  let eventName = "";
  const dataLines: string[] = [];

  for (const line of lines) {
    if (!line || line.startsWith(":")) {
      continue;
    }
    const colonIdx = line.indexOf(":");
    const field = colonIdx === -1 ? line : line.slice(0, colonIdx);
    let value = colonIdx === -1 ? "" : line.slice(colonIdx + 1);
    if (value.startsWith(" ")) {
      value = value.slice(1);
    }

    if (field === "event") {
      eventName = value;
    } else if (field === "data") {
      dataLines.push(value);
    }
  }

  if (dataLines.length === 0) {
    return null;
  }

  const rawData = dataLines.join("\n");
  let parsed: unknown = rawData;

  try {
    parsed = JSON.parse(rawData);
  } catch {
    // Preserve raw string if payload is not JSON
  }

  // Support both named SSE (`event: foo`) and JSON-embedded event (`data: {"event":"foo"}`)
  if (
    !eventName &&
    parsed !== null &&
    typeof parsed === "object" &&
    "event" in parsed &&
    typeof (parsed as { event?: unknown }).event === "string"
  ) {
    eventName = (parsed as { event: string }).event;
  }

  return {
    event: eventName || "message",
    data: parsed as T,
    rawData,
  };
}

/**
 * Parses a Server-Sent Events (`text/event-stream`) `ReadableStream<Uint8Array>`.
 * Handles multi-byte UTF-8 chunks split across reads, CRLF line endings,
 * comment heartbeats (`:`), multiline `data:` fields, and both Leela SSE formats.
 */
export async function* parseSseStream<T = Record<string, unknown>>(
  body: ReadableStream<Uint8Array>,
  signal?: AbortSignal
): AsyncGenerator<ParsedSseEvent<T>, void, void> {
  const reader = body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  try {
    while (true) {
      if (signal?.aborted) {
        return;
      }

      const { value, done } = await reader.read();
      if (done) {
        break;
      }

      buffer += decoder.decode(value, { stream: true });

      // Hold back a trailing CR so CRLF split across chunks never creates a false blank line
      let pendingCr = "";
      if (buffer.endsWith("\r")) {
        pendingCr = "\r";
        buffer = buffer.slice(0, -1);
      }

      buffer = buffer.replace(/\r\n/g, "\n").replace(/\r/g, "\n");

      let sepIndex = buffer.indexOf("\n\n");
      while (sepIndex !== -1) {
        const block = buffer.slice(0, sepIndex);
        buffer = buffer.slice(sepIndex + 2);
        const parsed = flushBlock<T>(block);
        if (parsed) {
          yield parsed;
        }
        sepIndex = buffer.indexOf("\n\n");
      }

      if (pendingCr) {
        buffer += pendingCr;
      }
    }

    buffer += decoder.decode();
    buffer = buffer.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
    if (buffer.trim()) {
      const parsed = flushBlock<T>(buffer);
      if (parsed) {
        yield parsed;
      }
    }
  } finally {
    try {
      await reader.cancel();
    } catch {
      // Ignore stream close errors
    }
    reader.releaseLock();
  }
}
