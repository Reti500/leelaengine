from __future__ import annotations

from collections.abc import AsyncIterator

from leela_sdk.sse import aiter_sse_lines, iter_sse_lines


def test_iter_sse_lines_handles_crlf_comments_unicode_and_multiline() -> None:
    lines = [
        ":keep-alive\r\n",
        "\r\n",
        "event: delta\r\n",
        'data: {"text":"Café 🚀"}\r\n',
        "\r\n",
        'data: {"event":"done",\n',
        'data: "ok":true}\n',
        "\n",
    ]
    events = list(iter_sse_lines(lines))
    assert len(events) == 2
    assert events[0].event == "delta"
    assert events[0].data == {"text": "Café 🚀"}
    assert events[1].event == "done"
    assert events[1].data == {"event": "done", "ok": True}


async def test_aiter_sse_lines_handles_eof_without_trailing_blank_line() -> None:
    async def gen() -> AsyncIterator[str]:
        yield 'data: {"event":"run_complete","summary":"OK"}\n'

    events = [evt async for evt in aiter_sse_lines(gen())]
    assert len(events) == 1
    assert events[0].event == "run_complete"
    assert events[0].data == {"event": "run_complete", "summary": "OK"}
