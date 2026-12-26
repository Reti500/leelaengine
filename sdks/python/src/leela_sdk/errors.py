from __future__ import annotations

import json
from typing import Any, NoReturn

import httpx


class LeelaError(Exception):
    """Base exception for all errors raised by the Leela Python SDK."""


class LeelaConfigError(LeelaError):
    """Raised when a client is misconfigured (e.g. missing or forbidden key prefix)."""


class LeelaApiError(LeelaError):
    """Raised on non-2xx HTTP responses from Leela Core."""

    def __init__(
        self,
        *,
        status: int,
        message: str,
        code: str | None = None,
        details: Any = None,
        request_id: str | None = None,
    ) -> None:
        formatted = (
            f"HTTP {status}: {message}"
            if not code
            else f"HTTP {status} ({code}): {message}"
        )
        super().__init__(formatted)
        self.status = status
        self.message = message
        self.code = code
        self.details = details
        self.request_id = request_id


class LeelaAuthError(LeelaApiError):
    """Raised on HTTP 401 or 403 responses."""


class LeelaQuotaError(LeelaApiError):
    """Raised on HTTP 402 responses (token quota exhausted)."""


class LeelaRateLimitError(LeelaApiError):
    """Raised on HTTP 429 responses."""

    def __init__(
        self,
        *,
        status: int,
        message: str,
        code: str | None = None,
        details: Any = None,
        request_id: str | None = None,
        retry_after_seconds: int | None = None,
    ) -> None:
        super().__init__(
            status=status,
            message=message,
            code=code,
            details=details,
            request_id=request_id,
        )
        self.retry_after_seconds = retry_after_seconds


class LeelaValidationError(LeelaApiError):
    """Raised on HTTP 400 or 422 responses."""


def _parse_retry_after(header_value: str | None) -> int | None:
    if not header_value:
        return None
    cleaned = header_value.strip()
    if cleaned.isdigit():
        return int(cleaned)
    return None


def raise_for_http_error(response: httpx.Response) -> NoReturn:
    """Parse an HTTP error response and raise the matching typed SDK exception."""
    request_id = response.headers.get("x-request-id")
    content_type = response.headers.get("content-type", "")
    message = f"HTTP {response.status_code} {response.reason_phrase}".strip()
    code: str | None = None
    details: Any = None

    if "application/json" in content_type:
        try:
            payload = response.json()
        except ValueError:
            payload = None
        if isinstance(payload, dict):
            details = payload
            detail = payload.get("detail")
            if isinstance(detail, str) and detail.strip():
                message = detail
            elif detail is not None:
                message = json.dumps(detail, ensure_ascii=False)
            elif isinstance(payload.get("message"), str) and payload["message"].strip():
                message = payload["message"]
            elif isinstance(payload.get("error"), str) and payload["error"].strip():
                message = payload["error"]
            if isinstance(payload.get("code"), str):
                code = payload["code"]
    else:
        text = response.text.strip()
        if text:
            message = text[:500]
            details = message

    if response.status_code in (401, 403):
        raise LeelaAuthError(
            status=response.status_code,
            message=message,
            code=code,
            details=details,
            request_id=request_id,
        )
    if response.status_code == 402:
        raise LeelaQuotaError(
            status=response.status_code,
            message=message,
            code=code,
            details=details,
            request_id=request_id,
        )
    if response.status_code == 429:
        raise LeelaRateLimitError(
            status=response.status_code,
            message=message,
            code=code,
            details=details,
            request_id=request_id,
            retry_after_seconds=_parse_retry_after(response.headers.get("retry-after")),
        )
    if response.status_code in (400, 422):
        raise LeelaValidationError(
            status=response.status_code,
            message=message,
            code=code,
            details=details,
            request_id=request_id,
        )
    raise LeelaApiError(
        status=response.status_code,
        message=message,
        code=code,
        details=details,
        request_id=request_id,
    )
