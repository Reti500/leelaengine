# `leela-kotlin` — Kotlin SDK (Android & Kotlin Multiplatform)

**Status:** Planned (`kotlin-v0.1.0`) · **Target Registry:** Maven Central / JitPack

Kotlin Multiplatform client built on **Ktor**, **`kotlinx.serialization`**, and **Coroutines `Flow`**, covering **Android**, **iOS (KMP)**, **Desktop**, and **JVM**.

## Security Model (Mobile-First)

- **Android / iOS / KMP client apps:** **never** embed `lk_live_` or `lk_test_` keys in mobile binaries. Use either:
  1. **Public Channel mode (`lk_pub_` + `channel_id`)** against `/api/v1/public/chat*`, protected by rate limits, fixed agent binding, and daily caps; or
  2. **Proxy mode**, pointing the SDK at your own backend API.

## Planned v0.1 Scope

- `LeelaPublicChatClient.getConfig(...)`
- `LeelaPublicChatClient.send(...)`
- `LeelaPublicChatClient.stream(...)` returning `Flow<LeelaStreamEvent>`
- Persistent session ID helper and safe error mapping
- Optional Compose Multiplatform chat UI sample

Until published, call `/api/v1/public/chat` or `/api/v1/public/chat/stream` directly with `X-Public-Key: lk_pub_...` — see [`https://leela.softwaregambit.com/docs/#channels`](https://leela.softwaregambit.com/docs/#channels).
