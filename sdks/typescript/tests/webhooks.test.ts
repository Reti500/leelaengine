import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { describe, it } from "node:test";
import { signWebhookPayload, verifyWebhookSignature } from "../dist/esm/index.js";

describe("webhooks", () => {
  const rawSecretBytes = Buffer.from("leela-webhook-test-secret-bytes!", "utf8");
  const secret = `whsec_${rawSecretBytes.toString("base64")}`;
  const webhookId = "msg_01JTESTWEBHOOK";
  const timestamp = 1_760_000_000;
  const payload = JSON.stringify({ event: "batch.completed", batch_id: "bat_42" });

  it("matches Leela Standard Webhooks HMAC-SHA256 vector exactly", async () => {
    const expected = `v1,${createHmac("sha256", rawSecretBytes)
      .update(`${webhookId}.${timestamp}.${payload}`)
      .digest("base64")}`;

    const actual = await signWebhookPayload({ secret, webhookId, timestamp, payload });
    assert.equal(actual, expected);

    const valid = await verifyWebhookSignature({
      secret,
      payload,
      headers: {
        "webhook-id": webhookId,
        "webhook-timestamp": String(timestamp),
        "webhook-signature": `v1,invalid_old ${actual}`,
      },
      nowSeconds: timestamp + 60,
    });
    assert.equal(valid, true);
  });

  it("rejects tampered payloads, missing headers, and expired timestamps", async () => {
    const sig = await signWebhookPayload({ secret, webhookId, timestamp, payload });

    const tampered = await verifyWebhookSignature({
      secret,
      payload: `${payload} `,
      headers: {
        "webhook-id": webhookId,
        "webhook-timestamp": String(timestamp),
        "webhook-signature": sig,
      },
      nowSeconds: timestamp,
    });
    assert.equal(tampered, false);

    const expired = await verifyWebhookSignature({
      secret,
      payload,
      headers: {
        "webhook-id": webhookId,
        "webhook-timestamp": String(timestamp),
        "webhook-signature": sig,
      },
      toleranceSeconds: 300,
      nowSeconds: timestamp + 301,
    });
    assert.equal(expired, false);

    const missing = await verifyWebhookSignature({
      secret,
      payload,
      headers: { "webhook-id": webhookId },
      nowSeconds: timestamp,
    });
    assert.equal(missing, false);
  });
});
