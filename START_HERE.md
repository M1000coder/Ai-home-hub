# Start here — no jargon

## 1. Start the hub

```bash
python3 hub.py serve
```

Open <http://127.0.0.1:8765>.

## 2. Press “Try Demo Brain”

It works offline. Ask it to plan something. It will explain the safe pattern: read first, propose, wait for approval.

## 3. Connect one real thing

Best first choices:

- **Ollama** if you want a free local AI model.
- **GitHub** if you want to see repositories read-only.
- **Home Assistant** if you want to see home entities.

When a form asks for a token, type only the environment variable **name**, for example `HA_TOKEN`. Never type the secret itself into the dashboard, a chat, or a file you might share.

## 4. Test, then read

Press **Test** on the connected instance. Then read entities, repositories or model answers. Do not start with writes.

## 5. Approve exact actions only

If you propose a home action, webhook, MQTT publish or MCP tool call, it waits in **Approvals**. Check the exact payload. Reject anything you do not understand. Locks, alarms, covers and climate need typed confirmation.

## If something fails

- Model unreachable: is Ollama/LM Studio/llama.cpp running on the same machine?
- Home Assistant 401: is `HA_TOKEN` set in the same terminal that started the hub?
- GitHub empty: enter a public owner, or set `GITHUB_TOKEN` for your own repos.
- Wrong URL: local services usually use `127.0.0.1` or a home-network name such as `homeassistant.local`.
- Payment screen: stop. This hub's core is free; an external service asking for payment is optional and separate.


Beginner walkthrough: [docs/STEP_BY_STEP.md](docs/STEP_BY_STEP.md) • Full compatibility matrix: [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)
