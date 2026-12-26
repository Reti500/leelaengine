# Contributing to `leelaengine`

Thanks for contributing to the official SDKs, examples, and AI integration rules for **Leela**.

## Repository Structure

- `sdks/<language>/` — Official SDK packages (`typescript`, `python`, `kotlin`, `flutter`, `go`).
- `examples/<example-name>/` — Focused, runnable examples that demonstrate one clear pattern.
- `ai-rules/` — Drop-in prompt/rules files for AI coding tools.

## Security Rules for Every PR

1. **Never commit real credentials** (`lk_live_`, `lk_test_`, `lk_mcp_`, `lk_pub_`, `whsec_`, tokens, or `.env` files). Use placeholders like `lk_live_your_api_key`.
2. **Never place server keys in client examples.** Browser, Flutter, and Kotlin mobile examples must use **Public Channel Keys (`lk_pub_`)** or route through a backend proxy.
3. **Follow the efficiency defaults** in [`ai-rules/leela-best-practices.md`](./ai-rules/leela-best-practices.md):
   - Use `gemini-2.5-flash` (or reference `GET /api/v1/models`).
   - Pass `agent_id` when the target specialist is known.
   - Use `session_id` + `enable_session_memory: true` instead of duplicating `history`.
   - Default `enable_google_search` to `false`.

## Release Tag Conventions

Each SDK versions independently with a prefixed Git tag:

| SDK | Tag pattern |
| :--- | :--- |
| TypeScript / JS | `ts-v0.1.0` |
| Python | `py-v0.1.0` |
| Kotlin (Android & KMP) | `kotlin-v0.1.0` |
| Flutter / Dart | `flutter-v0.1.0` |
| Go | `sdks/go/v0.1.0` |

## Pull Request Checklist

- [ ] Changes are scoped to a single SDK, example, or documentation update.
- [ ] No real API keys, tokens, or internal environment details are included.
- [ ] Examples follow [`ai-rules/leela-best-practices.md`](./ai-rules/leela-best-practices.md).
- [ ] Tests/linters for the affected SDK pass locally.
- [ ] `README.md` / `README.es.md` updated if public surface or SDK status changed.
