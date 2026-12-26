# Security Policy

Thank you for helping keep **Leela** and `leelaengine` safe for developers and end users.

## Reporting a Vulnerability

Please **do not** report security vulnerabilities in public GitHub issues or pull requests.

Use **GitHub Security Advisories** (private vulnerability reporting) in this repository:
- https://github.com/Reti500/leelaengine/security/advisories/new

Please include:
1. A clear description of the issue and affected SDK/example path.
2. Minimal reproduction steps (never include real customer data or live production keys).
3. Potential impact and suggested mitigation, if known.

For platform security architecture and privacy commitments, visit the **Trust Center**:
https://leela.softwaregambit.com/security

---

## API Key Hygiene (Mandatory for SDKs & Examples)

Leela separates credentials strictly by trust level:

| Prefix | Scope | Safe in client apps (browser / mobile)? |
| :--- | :--- | :---: |
| `lk_live_` | Production backend API | **No** — server-side only |
| `lk_test_` | Development / testing backend API | **No** — server-side only |
| `lk_mcp_` | MCP server with granular scopes | **No** — IDE / agent config only |
| `lk_pub_` | Public chat channels (`/api/v1/public/chat*`) | **Yes** — restricted by Allowed Origins, bound agent, rate limits & daily caps |

If you accidentally commit a secret key, **revoke and rotate it immediately** in the Leela console (`https://leela.softwaregambit.com/admin`) and scrub it from Git history.

## Zero-DB Access & Webhook Verification

- Leela never requires direct access to your transactional database; integrations use authorized REST endpoints.
- Always verify outbound webhook signatures (`webhook-signature`: `v1,<base64>`) using HMAC-SHA256 over `{webhook-id}.{webhook-timestamp}.{raw_body}` before processing events.
