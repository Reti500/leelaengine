# Leela — SDKs Oficiales, Ejemplos y Guías MCP

[English](./README.md) | **Español**

> **Leela** (*by Software Gambit*) es el backend de IA listo para producción para tus aplicaciones.
> **No** reemplaza a Gemini, Claude ni GPT: resuelve toda la infraestructura alrededor del modelo (memoria documental RAG con citas, sesiones por usuario, herramientas REST Zero-DB, bóveda cifrada de secretos, aprobación humana HITL, streaming SSE, webhooks firmados y servidor MCP `lk_mcp_`).

[Docs](https://leela.softwaregambit.com/docs) · [Referencia OpenAPI](https://leela.softwaregambit.com/reference) · [Trust Center](https://leela.softwaregambit.com/security) · [Consola](https://leela.softwaregambit.com/admin) · [Guía de eficiencia](https://leela.softwaregambit.com/docs/#optimizacion)

---

## Arquitectura en 1 vistazo

Llamar a un LLM es solo el 10% del trabajo en producción. Leela vive entre tu aplicación y el modelo para encargarse del otro 90% detrás de una sola API REST, stream SSE o endpoint MCP.

```mermaid
flowchart LR
    A["Tu App (Web / Android / iOS / Backend)"] --> B["Leela (RAG · Sesiones · Bóveda · Permisos · HITL)"]
    B --> C["LLM + Tus APIs REST (Zero-DB)"]
```

- **Zero-DB Access:** Leela nunca se conecta directo a tus bases de datos transaccionales. Los agentes solo consumen endpoints REST que tú autorizas.
- **Aislamiento por usuario:** la identidad del usuario final (`session_id`, `session_context`) se propaga de forma determinista fuera del control del LLM.
- **Aprobación humana (HITL):** las consultas y operaciones dentro de tus reglas se ejecutan en automático; las acciones sensibles se pausan hasta recibir confirmación humana auditable.

---

## SDKs oficiales

> Los SDKs de este repositorio están en hoja de ruta. Sigue los tags de release (`ts-v*`, `py-v*`, `kotlin-v*`, `flutter-v*`, `go-v*`) o abre una solicitud en [Issues](https://github.com/Reti500/leelaengine/issues).

| Lenguaje | Ruta | Paquete objetivo | Modo de auth | Streaming SSE | Estado |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **TypeScript / JS** | [`sdks/typescript`](./sdks/typescript) | `@leelaengine/sdk` (npm) | Servidor (`lk_live_` / `lk_test_`) y Cliente (`lk_pub_`) | Sí | Beta (en repo) |
| **Python** | [`sdks/python`](./sdks/python) | `leela-sdk` (PyPI / `pip` / `uv`) | Servidor (`lk_live_` / `lk_test_`) y Cliente (`lk_pub_`) | Sí | Beta (en repo) |
| **Kotlin (Android y KMP)** | [`sdks/kotlin`](./sdks/kotlin) | `leela-kotlin` (Maven / JitPack) | Cliente (`lk_pub_` / Proxy) | Sí (`Flow`) | Planeado |
| **Flutter / Dart** | [`sdks/flutter`](./sdks/flutter) | `leela_flutter` (pub.dev) | Cliente (`lk_pub_` / Proxy) | Sí (`Stream`) | Planeado |
| **Go** | [`sdks/go`](./sdks/go) | `github.com/Reti500/leelaengine/sdks/go` | Servidor (`lk_live_` / `lk_test_`) y Cliente (`lk_pub_`) | Sí | Beta (en repo) |

### Regla crítica de seguridad para llaves

- **SDKs de servidor** (`TypeScript Node`, `Python`, `Go`) usan `X-API-Key: lk_live_...` o `lk_test_...`. **Nunca** incluyas estas llaves en navegadores ni apps móviles.
- **SDKs de cliente** (`Flutter`, `Kotlin Android/KMP`, `TypeScript Browser`) usan **llaves públicas de canal (`lk_pub_...`)** acotadas a `/api/v1/public/chat*` (protegidas por `Allowed Origins`, agente fijo, rate limit y tope diario) o pasan por tu propio backend proxy.

---

## Inicio rápido (REST — Payload optimizado por defecto)

```bash
curl -X POST "https://leela.softwaregambit.com/api/v1/agents/invoke" \
  -H "X-API-Key: lk_live_tu_api_key" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "¿Cuál es el estatus del pedido PED-4821?",
    "agent_id": "soporte-pedidos",
    "model": "gemini-2.5-flash",
    "session_id": "usr_42",
    "enable_session_memory": true,
    "enable_google_search": false,
    "client_context": { "screen": "orders_detail", "order_id": "PED-4821" }
  }'
```

Para streaming en tiempo real (Server-Sent Events), llama a `POST https://leela.softwaregambit.com/api/v1/agents/stream` con el mismo payload. Más ejemplos en [`examples/curl-quickstart`](./examples/curl-quickstart).

---

## Servidor MCP (`lk_mcp_`)

Conecta **Cursor**, **Claude Code**, **Claude Desktop**, **Gemini CLI**, **ChatGPT / OpenAI** o **Google Antigravity** a tu proyecto de Leela por Streamable HTTP JSON-RPC 2.0:

- **Endpoint:** `https://leela.softwaregambit.com/api/v1/mcp`
- **Auth:** `Authorization: Bearer lk_mcp_...`
- **Guía automática:** el handshake `initialize` entrega las reglas de eficiencia en `result.instructions`.
- **Herramientas a 0 tokens:** `leela_list_models` (catálogo de modelos válidos) y `leela_get_best_practices` (reglas completas + prompt copiable).

Configuraciones listas para copiar en [`examples/mcp-ide-setup`](./examples/mcp-ide-setup).

---

## Seguridad y Webhooks salientes

- **Zero-DB Access:** los agentes nunca reciben credenciales ni acceso directo a bases de datos.
- **Llaves con alcance mínimo:** `lk_live_` (producción), `lk_test_` (desarrollo), `lk_mcp_` (MCP con permisos granulares; borrado permanente de agentes bloqueado) y `lk_pub_` (solo canales públicos de chat).
- **Aislamiento determinista de sesión:** el contexto del usuario final se adjunta fuera del prompt del LLM para evitar secuestro por prompt injection.
- **Webhooks salientes firmados:** verifica `webhook-signature` (`v1,<base64>`) con HMAC-SHA256 sobre `{webhook-id}.{webhook-timestamp}.{raw_body}` usando tu secreto `whsec_...`.

Política completa y reporte responsable: [`SECURITY.md`](./SECURITY.md) · [Trust Center](https://leela.softwaregambit.com/security).

---

## Buenas prácticas de eficiencia (hasta 65% menos tokens)

Cómo llamas a la API importa tanto como el prompt. Copia [`ai-rules/leela-best-practices.md`](./ai-rules/leela-best-practices.md) en tu `.cursorrules`, `CLAUDE.md` o `AGENTS.md` para que tu asistente de código aplique las 6 reglas desde el día 1:

1. Valida nombres de modelo con `GET /api/v1/models` (o `leela_list_models`); prefiere `flash` en flujos interactivos.
2. Envía `agent_id` explícito cuando ya conoces al especialista destino.
3. Usa `session_id` + `enable_session_memory: true` sin reenviar `history` completo.
4. Mantén `enable_google_search: false` salvo que necesites datos públicos recientes.
5. Mantén `client_context` compacto y descripciones de Live Tools `< 120` caracteres.
6. Deja `telemetry_only` en producción; activa `Debug 15m` o `lk_test_` solo mientras depuras.

Consulta el benchmark completo en [leela.softwaregambit.com/docs/#optimizacion](https://leela.softwaregambit.com/docs/#optimizacion).

---

## Estructura del repositorio

```text
leelaengine/
├── README.md                    # Portada en inglés
├── README.es.md                 # Portada en español (este archivo)
├── LICENSE                      # Licencia MIT
├── SECURITY.md                  # Divulgación responsable e higiene de llaves
├── CONTRIBUTING.md              # Guía para contribuir y tags de release
├── ai-rules/
│   └── leela-best-practices.md  # Reglas listas para Cursor / Claude / Codex / Antigravity
├── sdks/
│   ├── typescript/              # @leelaengine/sdk (Node + Browser + SSE)
│   ├── python/                  # leela-sdk (sync + async)
│   ├── kotlin/                  # Android y Kotlin Multiplatform (Ktor + Flow)
│   ├── flutter/                 # Dart / Flutter (Stream)
│   └── go/                      # Módulo Go (net/http stdlib)
├── examples/
│   ├── curl-quickstart/         # cURLs de REST, SSE, modelos y buenas prácticas
│   ├── mcp-ide-setup/           # Configuraciones MCP para IDEs y CLIs de IA
│   └── web-widget-html/         # Embed del widget web Shadow DOM en 1 línea
└── .github/
    ├── ISSUE_TEMPLATE/
    └── PULL_REQUEST_TEMPLATE.md
```

---

## Contribuciones y licencia

Pull requests, feedback de SDKs y ejemplos mínimos son bienvenidos — revisa [`CONTRIBUTING.md`](./CONTRIBUTING.md).
Distribuido bajo la [Licencia MIT](./LICENSE).
