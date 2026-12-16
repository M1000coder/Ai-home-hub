# Compatibility matrix

Every connector template in the catalog, with its honest status. **built-in** = implemented in this repo. **generic** = safe generic REST/webhook adapter; endpoint details depend on the service. **guide** = configuration pattern for an external app; this repo does not install it, pay for it, or grant permissions.

Verify price, licence, quotas and data use on each service's official site before connecting. Prefer the free local route.

Total: **121 templates** — 38 built-in, 53 generic, 30 guides.

## AI models

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| Anthropic-compatible endpoint | built-in | medium | chat, messages, coding | Use a local compatible server for a fully free route; cloud use is optional and may be paid. |
| Any OpenAI-compatible API | built-in | medium | chat, custom endpoint | Depends entirely on the provider; verify price, licence, data use. |
| Cohere API | generic | medium | chat, embeddings | Trial keys are rate-limited; verify terms. |
| DeepSeek API | built-in | medium | chat, models | Paid API with possible trial credit; verify pricing. |
| Demo Brain | built-in | low | chat, planning, offline | Built in. No account, no network. |
| Gemini API (optional) | built-in | medium | chat, multimodal | Optional. Free-tier availability and quotas change; verify before use. |
| GPT4All | built-in | low | chat, models, local | Free local app; check model licences. |
| Groq API | built-in | medium | chat, fast inference | Free tier with rate limits may exist; verify. |
| Hugging Face | generic | medium | models, datasets, spaces | Many free resources; model and dataset licences vary. |
| Jan | built-in | low | chat, models, local | Open source app; check model licences. |
| KoboldCpp | built-in | low | chat, local | Free and open source; runs on your hardware. |
| LiteLLM Proxy | built-in | medium | routing, chat, models | Open source proxy; upstream providers may cost money, so route local/free models first. |
| llama.cpp server | built-in | low | chat, models, local | Open source MIT; check model licence. |
| LM Studio | built-in | low | chat, models, local | Free local use; check app terms and model licences. |
| LocalAI | built-in | low | chat, models, images, audio, local | Open source; check model licences. |
| Mistral AI API | built-in | medium | chat, models | Free experiment tier may exist; verify current limits. |
| Ollama | built-in | low | chat, models, embeddings, local | Free local runtime; check each model licence. |
| Open WebUI | generic | medium | chat-ui, models, knowledge | Self-hosted; check current licence and branding terms. |
| OpenAI (ChatGPT API) | built-in | medium | chat, models | Paid API; verify current pricing/quotas. Free local models preferred. |
| OpenRouter | built-in | medium | chat, many models | Some models are free with limits; most are paid. Verify per model. |
| Perplexity API | built-in | medium | chat, search | Paid API; verify pricing. Answers still need source checks. |
| Qwen (DashScope compatible) | built-in | medium | chat, models | Trial/quota terms vary by region; verify. |
| text-generation-webui | built-in | low | chat, local | Free and open source; runs on your hardware. |
| Together AI | built-in | medium | chat, open models | Paid API; verify pricing. |
| vLLM | built-in | medium | chat, models, serving | Open source; hardware and model licence are yours. |
| xAI Grok API | built-in | medium | chat, models | Paid API; verify pricing. |

## Automation

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| Activepieces | generic | medium | flows, webhooks | Open-source core; cloud/pieces terms vary. |
| Any REST API | built-in | medium | http, json, custom | Depends on the API; verify price, licence and terms. |
| Any Webhook | built-in | medium | events, notifications, custom | Depends on the receiving service. |
| Huginn | generic | medium | agents, events | Free and open source, self-hosted. |
| MCP server (HTTP) | built-in | high | tools, resources, prompts | Open protocol; each server licence and cost must be checked. |
| n8n | generic | high | workflows, webhooks, apis | Self-hosting terms are not plain MIT; verify licence before commercial use. |
| Node-RED | generic | high | flows, http, mqtt, automation | Open source flow automation. |
| Windmill | generic | medium | scripts, flows | Open-source core; enterprise features differ. |

## Cameras & media

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| Audiobookshelf | generic | medium | audiobooks, podcasts, library | Open source self-hosted. |
| Emby Server | generic | medium | media library | Free core; Premiere features are paid, verify. |
| Frigate | generic | high | cameras, events, detection | Open source NVR; hardware is separate. |
| Immich | generic | high | photos, videos, search | Open source self-hosted photos. |
| Jellyfin | built-in | medium | movies, music, library, sessions | Open source media server. |
| Kavita | generic | medium | books, comics, library | Open source self-hosted. |
| PhotoPrism | generic | high | photos | Open-source core; membership features differ. |
| Plex Media Server | generic | medium | media library | Free server core; Plex Pass features are paid, verify. |

## Code & repos

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| Gitea / Forgejo | generic | medium | repos, issues, self-hosted | Open source self-hosted. |
| GitHub | built-in | medium | repos, issues, pull-requests, read | Free account and public API; rate limits apply. |
| GitLab | generic | medium | repos, issues, pipelines | Free tier/self-hosted options; verify limits. |

## Coding agents

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| Aider | guide | high | coding, git, local-models | Open source; use local models for a free route. |
| Claude Code | guide | high | coding, mcp, terminal | Tool access depends on your plan; local-model routes may be available through compatible servers. |
| Cline (VS Code) | guide | medium | coding agent, mcp | Open-source extension; model costs depend on provider. |
| Codex | guide | high | coding, mcp, terminal | Access depends on your plan; verify before use. |
| Continue | guide | high | coding, ide, local-models | Open source extension; check model/provider terms. |
| Cursor | guide | high | coding, ide, mcp | Plan-dependent; verify before use. |
| Gemini CLI | guide | high | coding, mcp, terminal | Free-tier availability changes; verify quotas. |
| goose | guide | medium | coding agent, mcp | Open source; model costs depend on the provider. |
| Muse | guide | high | coding, ide, mcp | Plan-dependent; verify before use. |
| OpenCode | guide | medium | coding agent, mcp | Open source; model costs depend on the provider you choose. |
| Windsurf | guide | high | coding, ide, mcp | Plan-dependent; verify before use. |
| Zed editor agents | guide | medium | editor, agents, mcp | Free editor core; AI features/terms vary, verify. |

## Communication

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| Discord Webhook | built-in | medium | messages, alerts | Free webhook; platform terms apply. |
| Email (IMAP/SMTP) | guide | high | email | Protocol free; provider terms/quotas vary. |
| Gotify | built-in | medium | notifications, alerts | Open source self-hosted notifications. |
| Mastodon | generic | medium | posts, timelines, bots | Open source; instance rules apply. |
| Matrix | generic | high | chat, rooms, bots | Open protocol; homeserver terms vary. |
| Mattermost | generic | medium | chat, webhooks | Open-source core; enterprise features differ. |
| ntfy | built-in | medium | notifications, alerts | Open source; public server topics are not private by default. |
| Rocket.Chat | generic | medium | chat, webhooks | Open-source core; plans vary. |
| Slack Webhook | built-in | medium | messages, alerts | Workspace plan limits may apply. |
| Telegram Bot | generic | high | messages, bots, alerts | Free bot API; platform terms apply. |

## Data & memory

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| Chroma | generic | medium | vectors, rag, memory | Open source vector database. |
| Meilisearch | generic | medium | search, indexes, rag | Open source search engine. |
| MinIO / S3-compatible storage | guide | high | objects, backups, files | Self-hosted options; check current licence. |
| PostgreSQL | guide | high | database, sql | Open source database. |
| Qdrant | generic | medium | vectors, rag, memory | Open source vector database. |
| Redis / Valkey | guide | high | cache, queues, pubsub | Check the exact fork/edition licence. |
| SQLite | guide | medium | database, local | Public-domain embedded database. |

## Data & web

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| FreshRSS | generic | low | rss reader | Free and open source, self-hosted. |
| Linkwarden bookmarks | generic | low | bookmarks | Open-source core; hosted plan differs. |
| Open-Meteo | built-in | low | weather, forecast | Free non-commercial API, no key; attribution and limits apply. |
| OpenStreetMap / Nominatim | generic | low | maps, geocoding, places | Open data; strict usage policy and attribution. |
| RSS / Atom | built-in | low | news, blogs, feeds | Open formats; respect site terms and rate limits. |
| SearXNG | generic | medium | search, metasearch, privacy | Open source self-hosted search. |
| Wallabag read-later | generic | low | read later | Free and open source, self-hosted. |
| Wikipedia | generic | low | knowledge, search | Free knowledge API; respect rate limits. |

## Files & life

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| Actual Budget | guide | high | budget | Free and open source, local-first. |
| Cal.com (self-hosted) | generic | medium | scheduling | Open-source core; hosted plans differ. |
| CalDAV calendar | guide | high | calendar | Protocol is free; server terms vary. |
| Joplin | generic | medium | notes | Free and open source; sync services vary. |
| Memos notes | generic | medium | notes | Free and open source, self-hosted. |
| Nextcloud | built-in | high | files, calendar, contacts, webdav | Open source self-hosted cloud. |
| Obsidian vault (local files) | guide | medium | notes, markdown | Free for personal use; commercial terms differ, verify. |
| Paperless-ngx | generic | high | documents, ocr, search | Open source document manager. |
| Seafile | generic | high | files, sync | Open-source community edition; pro features differ. |
| Syncthing | generic | high | sync, folders, devices | Open source file synchronization. |
| Vaultwarden | guide | high | passwords, vault | Open source Bitwarden-compatible server. |
| Vikunja tasks | generic | medium | tasks | Free and open source, self-hosted. |

## Infrastructure

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| AdGuard Home | generic | high | dns, blocking, stats | Open source DNS filtering. |
| Docker Engine | guide | high | containers, images, volumes | Open source engine components; Docker Desktop terms vary. |
| Home Assistant add-ons | guide | high | addons | Many add-ons are free; each add-on has its own licence. |
| Kubernetes | guide | high | containers, cluster | Free and open source; cloud clusters cost money. |
| Pi-hole | generic | high | dns, blocking, stats | Open source network ad blocking. |
| Portainer | generic | high | docker, containers, stacks | Community edition available; verify terms. |
| Proxmox VE | generic | high | vms, containers, storage | Open source virtualization; support subscriptions optional. |
| Tailscale | generic | high | vpn, devices, acl | Free personal plan exists; verify limits. |
| TrueNAS | generic | high | nas, storage | Free community edition; hardware is yours. |

## Monitoring

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| Grafana | generic | medium | dashboards, alerts, metrics | Open source edition available; check edition terms. |
| InfluxDB | generic | medium | time-series, sensors, metrics | Open source edition available; verify edition. |
| Prometheus | generic | medium | metrics, queries, alerts | Open source monitoring. |
| Uptime Kuma | generic | medium | uptime, status, alerts | Open source self-hosted. |

## Smart home

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| Alarmo alarm (via Home Assistant) | guide | high | alarm panel | Free Home Assistant integration; your alarm hardware varies. |
| Domoticz | generic | high | devices, scenes | Free and open source, local. |
| ESPHome | generic | high | esp, sensors, firmware | Open source; hardware is separate. |
| Home Assistant | built-in | high | entities, services, automations, scenes | Open source local home platform. |
| Homebridge | guide | high | homekit bridge | Free and open source; plugins vary. |
| ioBroker | generic | high | states, adapters | Free and open source; some adapters have their own terms. |
| Matter / Thread (via controller) | guide | high | matter, thread | Standard is free; controllers/hubs vary in price. |
| MQTT broker | built-in | high | publish, sensors, devices | Open protocol; Mosquitto is open source. |
| openHAB | generic | high | things, items, rules | Free and open source, local-first. |
| Z-Wave JS UI | generic | high | zwave, devices | Open source; hardware is separate. |
| Zigbee2MQTT | built-in | high | zigbee, devices, sensors | Open source bridge; hardware is separate. |

## Voice

| Connector | Status | Risk | Capabilities | Free / licence note |
|---|---|---|---|---|
| Piper text-to-speech | guide | low | text-to-speech, local | Free code; each voice has its own licence, verify before use. |
| Whisper local transcription | guide | medium | transcription | Open-source code; model weights have their own licence, verify. |
| Wyoming voice (Whisper + Piper) | guide | medium | speech-to-text, text-to-speech | Free and open source; model/voice licences vary per voice. |

## How anything else connects

- **Any OpenAI-compatible API** — use the *Any OpenAI-compatible API* template with the provider base URL and an API-key environment variable.
- **Any REST API** — use *Any REST API* for reads; writes become exact-action approvals.
- **Any webhook receiver** — use *Any webhook*; every send waits for approval.
- **Any MCP server** — HTTP servers can be discovered/called through approval; stdio servers are export/review only.
- **Anything in Home Assistant** — alarms, locks, covers, climate, lights, media players and sensors arrive as entities; the safety summary groups them and flags triggered alarms, unlocked locks, hazards and low batteries.
