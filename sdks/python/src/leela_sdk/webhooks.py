from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import time
from collections.abc import Mapping


def _decode_webhook_secret(secret: str) -> bytes:
    cleaned = secret.strip()
    if cleaned.startswith("whsec_"):
        raw_part = cleaned[len("whsec_") :]
        try:
            decoded = base64.b64decode(raw_part, validate=True)
            if decoded:
                return decoded
        except (ValueError, binascii.Error):
            pass
    return cleaned.encode("utf-8")


def _get_header(headers: Mapping[str, str], target: str) -> str | None:
    lower_target = target.lower()
    for key, value in headers.items():
        if key.lower() == lower_target:
            return value
    return None


def sign_webhook_payload(
    *,
    secret: str,
    webhook_id: str,
    timestamp: int,
    payload: str | bytes,
) -> str:
    """Sign a raw webhook body using Standard Webhooks HMAC-SHA256 (`v1,<base64>`)."""
    key_bytes = _decode_webhook_secret(secret)
    body_bytes = payload.encode("utf-8") if isinstance(payload, str) else payload
    to_sign = f"{webhook_id}.{timestamp}.".encode() + body_bytes
    digest = hmac.new(key_bytes, to_sign, hashlib.sha256).digest()
    return f"v1,{base64.b64encode(digest).decode('ascii')}"


def verify_webhook_signature(
    *,
    secret: str,
    payload: str | bytes,
    headers: Mapping[str, str],
    tolerance_seconds: int = 300,
    now_seconds: int | None = None,
) -> bool:
    """Verify the `webhook-signature` header in constant time."""
    webhook_id = (_get_header(headers, "webhook-id") or "").strip()
    timestamp_raw = (_get_header(headers, "webhook-timestamp") or "").strip()
    signature_header = (_get_header(headers, "webhook-signature") or "").strip()

    if not webhook_id or not timestamp_raw or not signature_header:
        return False

    try:
        timestamp = int(timestamp_raw)
    except ValueError:
        return False
    if timestamp <= 0:
        return False

    if tolerance_seconds > 0:
        now = int(time.time()) if now_seconds is None else now_seconds
        if abs(now - timestamp) > tolerance_seconds:
            return False

    expected = sign_webhook_payload(
        secret=secret,
        webhook_id=webhook_id,
        timestamp=timestamp,
        payload=payload,
    )

    matched = False
    for part in signature_header.split():
        candidate = part.strip()
        if candidate and hmac.compare_digest(candidate, expected):
            matched = True
    return matched
