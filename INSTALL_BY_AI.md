# Install by AI / app

AI Home Hub is the center. Other AIs connect to it as model endpoints, MCP hosts, or readers of this repository's skill and docs.

| App | Best route | Notes |
|---|---|---|
| Ollama | Built-in Ollama adapter | Local, free runtime; check model licence. |
| LM Studio | OpenAI-compatible adapter | Start its local server; check app/model terms. |
| llama.cpp | OpenAI-compatible adapter | Run `llama-server`; check model licence. |
| LocalAI / Jan / GPT4All / vLLM | OpenAI-compatible adapter | Local first; verify each model. |
| Claude Code | Export MCP config | Review every MCP server before import; plan-dependent. |
| Codex | Export MCP config | Keep approvals on; plan-dependent. |
| Gemini CLI | Export MCP config | Free-tier quotas change; verify. |
| Aider / Continue | Point at Ollama/local endpoint | Open-source tools; local models keep it free. |
| Cursor / Windsurf / Copilot | Reviewed MCP servers + repo instructions | Plan-dependent; least privilege. |
| ChatGPT / Claude / Gemini web | Paste `prompts/TAC_PROMPT.txt` or upload docs/skill where supported | Web chats do not directly control your home through this repo. |
| Home Assistant | Built-in adapter | Long-lived token in environment; exact approvals. |
| Node-RED / n8n | Generic REST/webhooks | Secure editors; workflows can run code. Verify n8n licence. |
| MQTT / Zigbee2MQTT | Built-in MQTT publish | Dedicated broker user; approval per publish. |

## Copy-paste prompt

Use `prompts/TAC_PROMPT.txt` in any AI chat. It tells the assistant to guide one step at a time, keep secrets out of chat, prefer free/local routes, and never execute home actions without exact approval.


Beginner walkthrough: [docs/STEP_BY_STEP.md](docs/STEP_BY_STEP.md) • Full compatibility matrix: [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)
