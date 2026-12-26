# MCP Setup for AI IDEs, CLIs & Agents

Connect your coding assistant directly to a Leela project over **Streamable HTTP JSON-RPC 2.0** using a dedicated `lk_mcp_` key.

- **Endpoint:** `https://leela.softwaregambit.com/api/v1/mcp`
- **Auth header:** `Authorization: Bearer lk_mcp_your_key`
- **Automatic rules:** the `initialize` handshake returns `result.instructions` with the 6 efficiency rules.
- **Zero-token helpers:** call `leela_list_models` before choosing a model and `leela_get_best_practices` for the full optimization guide.

> **Security note:** `lk_mcp_` keys use granular scopes (`mcp:tools`, `mcp:ask`, `mcp:rag`, `mcp:agents:read`, `mcp:agents:write`). Permanent agent deletion is blocked via MCP and vault secrets are never exposed.

---

## Cursor (`.cursor/mcp.json`)

```json
{
  "mcpServers": {
    "leela": {
      "url": "https://leela.softwaregambit.com/api/v1/mcp",
      "headers": {
        "Authorization": "Bearer lk_mcp_your_key"
      }
    }
  }
}
```

## Claude Code CLI

```bash
claude mcp add --transport http leela https://leela.softwaregambit.com/api/v1/mcp \
  --header "Authorization: Bearer lk_mcp_your_key"
```

## Gemini CLI (`~/.gemini/settings.json`)

```json
{
  "mcpServers": {
    "leela": {
      "httpUrl": "https://leela.softwaregambit.com/api/v1/mcp",
      "headers": {
        "Authorization": "Bearer lk_mcp_your_key"
      }
    }
  }
}
```

## ChatGPT / OpenAI (Developer Mode / Remote MCP)

- **Server URL:** `https://leela.softwaregambit.com/api/v1/mcp`
- **Authentication:** Bearer token → `lk_mcp_your_key`

## Claude Desktop / Antigravity / Generic JSON Config

```json
{
  "mcpServers": {
    "leela": {
      "serverUrl": "https://leela.softwaregambit.com/api/v1/mcp",
      "headers": {
        "Authorization": "Bearer lk_mcp_your_key"
      }
    }
  }
}
```

## Quick Smoke Test (`initialize`)

```bash
curl -X POST "https://leela.softwaregambit.com/api/v1/mcp" \
  -H "Authorization: Bearer lk_mcp_your_key" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": { "protocolVersion": "2025-03-26" }
  }'
```
