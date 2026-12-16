# Architecture

```text
Browser dashboard
      |
      v
AI Home Hub (127.0.0.1 by default)
  |-- Catalog templates (honest built-in/generic/guide status)
  |-- Connector instances (URLs + env-var names, no secret values)
  |-- Model adapters (Ollama / OpenAI-compatible / Anthropic-compatible / Gemini / demo)
  |-- Read adapters (GitHub, Home Assistant states, Jellyfin, Nextcloud, RSS, weather)
  |-- Approval store (exact payload + risk + hash + expiry)
  |-- Audit log (local JSONL, redacted)
  |-- MCP registry/export + MCP-over-HTTP tool calls behind approval
      |
      +--> Local models and services
      +--> Home Assistant / MQTT / media / files / automation
      +--> Optional cloud APIs chosen by the user
```

## Design rules

1. **Local first.** The dashboard and config live on the user's machine.
2. **Read before write.** Discovery and reading are easy; mutation is gated.
3. **Exact consent.** Approval binds to one payload hash and expires.
4. **Secrets outside config.** Environment variable names only.
5. **No arbitrary command execution.** Stdio MCP is export-only.
6. **Honest catalog.** Implemented, generic and guide connectors are labelled differently.
7. **Least privilege.** Read-only tokens, scoped API keys, dedicated bot/broker users.
8. **No telemetry.** The hub only contacts connectors the user configures, plus weather/RSS URLs the user explicitly requests.
