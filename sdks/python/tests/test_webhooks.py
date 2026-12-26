from __future__ import annotations

import base64
import hashlib
import hmac

from leela_sdk import sign_webhook_payload, verify_webhook_signature


def test_webhook_sign_and_verify() -> None:
    raw_key = b"leela-webhook-test-secret-bytes!"
    secret = "whsec_" + base64.b64encode(raw_key).decode("ascii")
    webhook_id = "msg_01JTESTWEBHOOK"
    ts = 1_760_000_000
    payload = '{"event":"batch.completed","batch_id":"bat_42"}'

    expected = (
        "v1,"
        + base64.b64encode(
            hmac.new(raw_key, f"{webhook_id}.{ts}.{payload}".encode(), hashlib.sha256).digest()
        ).decode("ascii")
    )

    actual = sign_webhook_payload(
        secret=secret,
        webhook_id=webhook_id,
        timestamp=ts,
        payload=payload,
    )
    assert actual == expected

    headers = {
        "Webhook-Id": webhook_id,
        "Webhook-Timestamp": str(ts),
        "Webhook-Signature": f"v1,invalid_old {actual}",
    }
    assert verify_webhook_signature(
        secret=secret,
        payload=payload,
        headers=headers,
        now_seconds=ts + 60,
    )
    assert not verify_webhook_signature(
        secret=secret,
        payload=payload + " ",
        headers=headers,
        now_seconds=ts,
    )
    assert not verify_webhook_signature(
        secret=secret,
        payload=payload,
        headers=headers,
        tolerance_seconds=300,
        now_seconds=ts + 301,
    )
    assert not verify_webhook_signature(
        secret=secret,
        payload=payload,
        headers={"webhook-id": webhook_id},
        now_seconds=ts,
    )
