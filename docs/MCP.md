# MCP guide

Model Context Protocol servers expose tools, resources and prompts to AI hosts. That power is useful and dangerous: a tool can read files, call APIs, write code or control devices depending on the server.

## In this hub

- Add HTTP MCP servers to discover tools.
- Every `tools/call` becomes an exact-action approval.
- Add stdio MCP servers only to export configuration for another host.
- The hub never executes browser-supplied stdio commands.
- Export with `python3 hub.py export-mcp` or the dashboard button.

## Before importing any MCP server

Check:

1. Who publishes it and what licence applies?
2. What command or URL will run?
3. Which files, accounts, devices and network destinations can it reach?
4. Which tools write, delete, send, publish or execute?
5. Can it run read-only or with a scoped token?
6. How do you revoke access and remove it?
7. Does it send data to a cloud service? Is that free, and under what terms?

Prefer official or well-reviewed servers, pin versions where possible, and keep host approvals enabled.
