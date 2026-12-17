# AI Home Hub 🏠🤖

**One hub. Every AI. Your whole home.**

![AI Home Hub — local dashboard with 121 connectors and approval gate](assets/hero.svg)

**Problem:** AI, code and smart-home tools live in separate apps with unclear permissions.
**Result:** One local dashboard for 121 connectors, with exact approval before any action.
**Try it:** `python3 hub.py serve` then open http://127.0.0.1:8765

AI Home Hub is a free, local-first dashboard that centralizes AI models, coding agents, GitHub repositories, Home Assistant, MQTT devices, media, files, automation, data APIs and MCP tool servers — with a hard consent gate before anything writes, sends, publishes or changes your home.

No account. No telemetry. No third-party Python packages. The core runs with Python's standard library.

## Start in 3 clicks

```bash
python3 hub.py serve
```

Open <http://127.0.0.1:8765>, press **Try Demo Brain**, then connect one real thing at a time:

1. **Ollama / LM Studio / llama.cpp** for a free local model.
2. **GitHub** for read-only repositories.
3. **Home Assistant** for entities — actions still need exact approval.

## What is implemented

- Beautiful local dashboard (light/dark, command palette ⌘K, favorites, section rail) with a guided step-by-step setup checklist, catalog search, per-connector numbered setup steps, chat, model comparison, home entities, a safety summary (alarms, locks, hazards, low batteries), approvals and audit.
- **121 connector templates** across AI models, coding agents, code/repos, smart home, automation, cameras/media, files/life, monitoring, infrastructure, communication, data/web and memory.
- Built-in adapters: Demo Brain, Ollama, OpenAI-compatible servers and APIs (LM Studio, llama.cpp, LocalAI, Jan, GPT4All, vLLM, KoboldCpp, text-generation-webui, LiteLLM, OpenAI, DeepSeek, Mistral, Groq, OpenRouter, Grok, Perplexity, Together, Qwen, or any compatible endpoint), Anthropic-compatible endpoints, optional Gemini, GitHub, Home Assistant, MQTT publish, Jellyfin, Nextcloud WebDAV, RSS/Atom, Open-Meteo, generic REST, webhooks and MCP-over-HTTP tool discovery/calls.
- Generic REST/webhook adapters for services such as GitLab, Gitea/Forgejo, Node-RED, Frigate, Immich, Paperless-ngx, Grafana, Prometheus, Matrix, Mastodon, Telegram, SearXNG, Meilisearch and Qdrant.
- Guide patterns for Claude Code, Codex, Gemini CLI, OpenCode, goose, Cline, Zed, Aider, Continue, Cursor, Windsurf and Copilot through MCP configuration export. Full matrix: [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md). Beginner walkthrough: [docs/STEP_BY_STEP.md](docs/STEP_BY_STEP.md).
- Exact-action approvals with payload, risk, hash and expiry. Locks, alarms, covers, climate and MQTT/MCP writes require typed confirmation.
- Secrets are referenced by **environment variable name only** and are never stored in config or returned by the API.
- SSRF guardrails, cloud-metadata blocking, response caps, no connector redirects, cross-origin write blocking, optional hub token, and refusal to bind beyond localhost without a token.
- Local audit log, config export without secrets, MCP config export, CLI doctor/catalog/export commands, Docker files and tests.

## Honest status labels

The catalog is explicit:

- **built-in** — implemented in this repo.
- **generic** — use the safe generic REST/webhook adapter; endpoint details depend on the service.
- **guide** — configuration pattern for an external app. This repo does not install it, pay for it, or grant it permissions.

External services can change price, licence, quotas and terms. Verify each one on its official site before connecting it. A free local route is preferred: local model + local Home Assistant + local files.

## Connect Home Assistant safely

1. In Home Assistant, open your profile → **Security** → create a long-lived access token.
2. On the hub machine, set it in the environment. Never paste it into config, chat or GitHub.

```bash
export HA_TOKEN="paste-token-here"
python3 hub.py serve
```

3. In the dashboard, connect **Home Assistant**, set token env var to `HA_TOKEN`, then press **Test**.
4. Read entities first. Propose one harmless action, review the exact payload in **Approvals**, then approve it.

## Connect a local model

Ollama example:

```bash
ollama pull llama3.2
python3 hub.py serve
```

Connect **Ollama**, set the default model to `llama3.2`, test it, then chat. LM Studio, llama.cpp, LocalAI, Jan, GPT4All and vLLM use the OpenAI-compatible adapter.

## Connect GitHub read-only

Public repositories need only an owner name. For your own/private repositories, create a fine-grained token with the smallest read permissions and expose it as an environment variable:

```bash
export GITHUB_TOKEN="paste-token-here"
python3 hub.py serve
```

The hub's GitHub adapter is read-only.

## MCP and coding agents

Add reviewed MCP servers in the dashboard and export the config:

```bash
python3 hub.py export-mcp
```

HTTP MCP tool calls go through approval. Stdio MCP entries are stored for export/review only — the hub never executes arbitrary browser-supplied commands. Review every MCP server's command, URL, licence, data access and tool list before importing it into Claude Code, Codex, Cursor or another agent.

## Security model

- Default bind: `127.0.0.1` only.
- Non-local bind requires `AI_HOME_HUB_TOKEN`; use a VPN or TLS reverse proxy for remote access.
- Config contains URLs, model names, options and environment variable **names** — not secret values.
- Reads are direct. Writes, webhooks, MQTT publishes, MCP calls and home services become pending approvals.
- High-risk home actions require typing `APPROVE <id>`.
- Camera, vault, document, photo, database and infrastructure connectors are marked high risk. Read-only and least-privilege first.
- This hub cannot make an unsafe service safe. Secure Home Assistant, MQTT, Node-RED, Docker, databases and dashboards themselves.

Read [docs/SECURITY.md](docs/SECURITY.md) before exposing anything beyond your own machine.

## Commands

```bash
python3 hub.py serve --port 8765
python3 hub.py doctor
python3 hub.py catalog
python3 hub.py export-mcp
python3 -m unittest discover -s tests -v
```

## Project map

- `aihomehub/` — server, connectors, approvals, config, MQTT and CLI.
- `web/` — dashboard HTML/CSS/JS, no external assets.
- `catalog/connectors.json` — connector templates and honest status/free notes.
- `docs/` — architecture, connector, Home Assistant, MCP and security guides.
- `skill/SKILL.md` — any-AI operating skill for this hub.
- `prompts/TAC_PROMPT.txt` — copy-paste beginner prompt.
- `examples/` — secret-free config examples.

## Licence

MIT. External apps, models, APIs and datasets keep their own licences and terms.
