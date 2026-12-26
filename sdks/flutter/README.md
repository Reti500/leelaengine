# `leela_flutter` — Flutter & Dart SDK

**Status:** Planned (`flutter-v0.1.0`) · **Target Registry:** pub.dev

Dart & Flutter client exposing `Future` and `Stream<LeelaStreamEvent>` APIs for **Android**, **iOS**, **Web**, and **Desktop** apps.

## Security Model (Client-First)

- **Never** embed `lk_live_` or `lk_test_` keys inside Flutter binaries or web builds. Use either:
  1. **Public Channel mode (`lk_pub_` + `channel_id`)** against `/api/v1/public/chat*` (restricted by `Allowed Origins`, bound agent, rate limits, and daily caps); or
  2. **Proxy mode**, pointing the SDK at your own backend API.

## Planned v0.1 Scope

- `LeelaPublicChatClient.getConfig(...)`
- `LeelaPublicChatClient.send(...)`
- `LeelaPublicChatClient.stream(...)` returning `Stream<LeelaStreamEvent>`
- Persistent visitor session helper
- Optional drop-in `LeelaChatView` widget

Until published, call `/api/v1/public/chat` or `/api/v1/public/chat/stream` directly with `X-Public-Key: lk_pub_...` — see [`https://leela.softwaregambit.com/docs/#channels`](https://leela.softwaregambit.com/docs/#channels).
