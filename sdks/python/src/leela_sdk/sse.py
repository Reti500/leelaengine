from __future__ import annotations

import contextlib
import json
from collections.abc import AsyncIterator, Iterable, Iterator
from typing import Any

from .types import StreamEvent


def _flush_sse_event(event_name: str, data_lines: list[str]) -> StreamEvent | None:
    if not data_lines:
        return None
    raw_data = "\n".join(data_lines)
    parsed: Any = raw_data
    with contextlib.suppress(ValueError):
        parsed = json.loads(raw_data)

    resolved_name = event_name
    if not resolved_name and isinstance(parsed, dict) and isinstance(parsed.get("event"), str):
        resolved_name = parsed["event"]

    return StreamEvent(
        event=resolved_name or "message",
        data=parsed,
        raw_data=raw_data,
    )


def _process_sse_line(
    raw_line: str,
    event_name: str,
    data_lines: list[str],
) -> tuple[str, list[str], StreamEvent | None]:
    line = raw_line.rstrip("\r\n")
    if line == "":
        evt = _flush_sse_event(event_name, data_lines)
        return "", [], evt
    if line.startswith(":"):
        return event_name, data_lines, None

    field, sep, value = line.partition(":")
    if sep and value.startswith(" "):
        value = value[1:]

    if field == "event":
        return value, data_lines, None
    if field == "data":
        data_lines.append(value)
    return event_name, data_lines, None


def iter_sse_lines(lines: Iterable[str]) -> Iterator[StreamEvent]:
    """Synchronously parse SSE lines supporting both named and JSON-embedded events."""
    event_name = ""
    data_lines: list[str] = []

    for raw_line in lines:
        event_name, data_lines, evt = _process_sse_line(raw_line, event_name, data_lines)
        if evt is not None:
            yield evt

    tail = _flush_sse_event(event_name, data_lines)
    if tail is not None:
        yield tail


async def aiter_sse_lines(lines: AsyncIterator[str]) -> AsyncIterator[StreamEvent]:
    """Asynchronously parse SSE lines supporting both named and JSON-embedded events."""
    event_name = ""
    data_lines: list[str] = []

    async for raw_line in lines:
        event_name, data_lines, evt = _process_sse_line(raw_line, event_name, data_lines)
        if evt is not None:
            yield evt

    tail = _flush_sse_event(event_name, data_lines)
    if tail is not None:
        yield tail
