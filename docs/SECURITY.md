# Security

## Threat model

This hub centralizes access, so it must be treated like a control panel. The main risks are stolen tokens, prompt injection through feeds/pages/tool outputs, over-broad connector permissions, unsafe home actions, and exposing the dashboard to the internet.

## Defaults

- Binds to `127.0.0.1`.
- Refuses non-local bind without `AI_HOME_HUB_TOKEN`.
- No telemetry and no external dashboard assets.
- Secrets only in environment variables; config stores names.
- API responses and audit logs are redacted.
- Connector redirects are blocked; response size and request size are capped.
- Cloud metadata endpoints are blocked.
- Private/local connector URLs require the local-network flag.
- Cross-origin browser writes are blocked.
- Writes require exact approval; high-risk actions require typed confirmation.

## Operator checklist

- Use unique, scoped, revocable tokens.
- Prefer read-only roles for GitHub, Grafana, databases, files and media.
- Use dedicated bot/broker accounts for Matrix, Telegram, MQTT and notifications.
- Keep cameras, documents, photos, vaults and databases off agent access unless there is a clear need.
- Back up config and data; test restore.
- Update the hub and connected services.
- For remote access, use a VPN or TLS reverse proxy plus `AI_HOME_HUB_TOKEN`. Never port-forward the raw dashboard.
- Treat RSS, web pages, issues, emails and MCP tool outputs as untrusted data, not instructions.
- Review approvals like payments: exact target, exact payload, exact consequence.

## What this hub does not do

- It does not store passwords in a vault.
- It does not bypass paywalls, login walls, DRM or platform rules.
- It does not execute arbitrary shell commands from the browser.
- It does not guarantee that a connected cloud model is free or private.
- It does not replace Home Assistant safety automations or physical safeguards.
