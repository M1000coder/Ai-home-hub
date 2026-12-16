# Step by step, for absolute beginners

You cannot break your home from this page by reading. Writes, sends and home actions always wait in **Approvals** with the exact payload shown first. Locks, alarms, covers and climate need you to type `APPROVE <id>`.

## 1. Start the hub

```bash
python3 hub.py serve
```

Open <http://127.0.0.1:8765>. The guided setup checklist is at the top; tick steps as you finish them. Press **⌘K / Ctrl+K** any time to jump anywhere.

## 2. Try Demo Brain (no account, offline)

Press **Try Demo Brain**, ask something, read the answer. This proves the page works before any real connection.

## 3. Connect one AI

Free local route first: install Ollama or LM Studio, download one model, then in the catalog press **Connect** on it and follow the numbered steps inside the dialog. Cloud route: pick OpenAI, DeepSeek, Mistral, Groq, OpenRouter, Grok, Perplexity, Qwen or *Any OpenAI-compatible API*; create the key on the provider site and expose it as the named environment variable on the hub machine — never paste the secret into this page.

## 4. Press Test

On the instance card, press **Test**. If it fails, fix one thing: is the app running? Is the base URL right? Is the environment variable set in the same terminal that launched the hub? Never widen permissions just to silence an error.

## 5. Connect your home

In Home Assistant: profile → Security → long-lived access token. Then:

```bash
export HA_TOKEN="paste-token-here"
python3 hub.py serve
```

Connect **Home Assistant**, press **Test**, then **Safety summary** to see alarms, locks, covers, hazards and low batteries grouped by domain. Read first, always.

## 6. Propose one harmless action

Pick a light, propose `light.turn_on`, open **Approvals**, read the exact payload and hash, then approve. That is the whole safety model: propose → review exact action → approve → audited execution.

## 7. Add code and agents

Connect **GitHub** read-only for repositories. Add reviewed MCP servers, export the config, and import it into Claude Code, Codex, Gemini CLI, OpenCode, goose, Cline, Cursor, Windsurf or Copilot. Review every tool a server offers before importing; stdio servers are never executed from this browser page.

## 8. Connect everything else, one at a time

Media (Jellyfin/Plex/Emby), files (Nextcloud/Seafile), notes (Joplin/Memos), automation (Node-RED/n8n/Activepieces/Huginn), monitoring, infrastructure, communication webhooks, RSS and weather all follow the same pattern: read the free/licence note, follow the dialog steps, set the secret as an environment variable, Test, read first.

## Troubleshooting

- **Connector test fails** — app not running, wrong base URL, or env var set in a different terminal. Restart the hub from the terminal where you exported the variable.
- **401/403** — token missing, expired, or too narrow. Create a fresh least-privilege token; do not paste it into the page.
- **Home action does nothing** — it is probably waiting in Approvals. Nothing runs until you approve the exact payload.
- **High-risk prompt** — locks, alarms, covers, climate, MQTT and MCP writes require typing `APPROVE <id>`. That friction is intentional.
- **Page looks wrong on phone** — use the section rail at the top; every panel stacks vertically.
