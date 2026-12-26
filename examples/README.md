# Examples

Minimal, runnable examples following [`ai-rules/leela-best-practices.md`](../ai-rules/leela-best-practices.md).

| Example | Description | Auth Key |
| :--- | :--- | :--- |
| [`curl-quickstart`](./curl-quickstart) | Optimized `invoke`, SSE `stream`, valid model catalog, and best-practices endpoints | `lk_live_` / `lk_test_` (server-side) |
| [`mcp-ide-setup`](./mcp-ide-setup) | Copy-paste configs for Cursor, Claude Code, Claude Desktop, Gemini CLI, ChatGPT/OpenAI, and Antigravity | `lk_mcp_` |
| [`web-widget-html`](./web-widget-html) | 1-line Shadow DOM web widget embed | `ch_...` public channel |

> Never commit real API keys. Always replace placeholders (`lk_live_your_api_key`, `lk_mcp_your_key`, `ch_your_channel_id`) with your own credentials from the Leela console (`https://leela.softwaregambit.com/admin`).
