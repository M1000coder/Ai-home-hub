# Connectors

The source of truth is `catalog/connectors.json`. Each template declares category, adapter type, status, default URL, capabilities, risk, free note and setup guidance.

## Built-in adapters

- `demo` — offline deterministic replies.
- `ollama` — `/api/tags`, `/api/chat`.
- `openai-compatible` — `/v1/models`, `/v1/chat/completions` for LM Studio, llama.cpp, LocalAI, Jan, GPT4All, vLLM, LiteLLM and similar servers.
- `anthropic-compatible` — `/v1/messages` for compatible local/cloud endpoints chosen by the user.
- `gemini` — optional Gemini `generateContent`; verify free-tier quotas.
- `github` — read-only repositories.
- `home-assistant` — read states; services only through approval.
- `mqtt` — QoS 0 publish only through approval; concrete topics only.
- `jellyfin` — public info and library items.
- `nextcloud` — WebDAV file listing with app password.
- `rss` — RSS/Atom parsing.
- `open-meteo` — weather by coordinates; non-commercial free API with attribution/limits.
- `generic-rest` — GET reads directly; writes through approval.
- `webhook` — sends only through approval.
- `mcp-http` — tools/list directly; tools/call through approval.

## Generic and guide templates

Generic templates cover services with HTTP APIs where endpoint details vary. Guide templates cover coding agents and sensitive systems where importing reviewed MCP config or using the app's own permission system is safer than pretending a generic adapter is complete.

Before connecting any external service, verify on its official site:

- price and free-tier limits;
- licence for code, models, datasets and content;
- data retention and training policy;
- token scopes and revocation;
- rate limits and acceptable-use rules;
- whether local/self-hosted use is allowed.

## Adding a connector

1. Add a catalog template with honest status and free note.
2. Prefer an existing adapter type.
3. If code is needed, add read support first.
4. Route every write/send/publish/delete through approvals.
5. Add tests with a fake local server; never test with real secrets.
6. Document token scopes and revocation.


Beginner walkthrough: [STEP_BY_STEP.md](STEP_BY_STEP.md) • Full compatibility matrix: [COMPATIBILITY.md](COMPATIBILITY.md)
