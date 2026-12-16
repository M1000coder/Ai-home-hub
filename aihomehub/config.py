from __future__ import annotations

import json
import os
import re
import secrets
import threading
from pathlib import Path

from .security import HubError, redact, validate_env_name, validate_url

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA = ROOT / "data"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")


def load_catalog() -> list[dict]:
    path = ROOT / "catalog" / "connectors.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return list(data.get("connectors", []))


class ConfigStore:
    def __init__(self, data_dir: str | Path | None = None):
        self.data_dir = Path(data_dir or os.environ.get("AI_HOME_HUB_DATA", DEFAULT_DATA))
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.data_dir / "config.json"
        self.audit_path = self.data_dir / "audit.jsonl"
        self.lock = threading.Lock()
        if not self.path.exists():
            self._write({"version": 1, "instances": [], "mcp_servers": []})

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {"version": 1, "instances": [], "mcp_servers": []}
        data.setdefault("instances", [])
        data.setdefault("mcp_servers", [])
        return data

    def _write(self, data: dict) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        try:
            tmp.chmod(0o600)
        except OSError:
            pass
        tmp.replace(self.path)

    def public_config(self) -> dict:
        with self.lock:
            return redact(self._read())

    def instances(self) -> list[dict]:
        with self.lock:
            return list(self._read()["instances"])

    def get_instance(self, instance_id: str) -> dict:
        for item in self.instances():
            if item.get("id") == instance_id:
                return item
        raise HubError("Connector instance not found.")

    def add_instance(self, payload: dict) -> dict:
        catalog = {c["id"]: c for c in load_catalog()}
        template_id = str(payload.get("template_id") or payload.get("id") or "").strip()
        template = catalog.get(template_id, {})
        instance_id = str(payload.get("instance_id") or template_id or "").strip().lower()
        if not ID_RE.fullmatch(instance_id):
            raise HubError("Instance id must use lowercase letters, numbers, - or _.")
        ctype = str(payload.get("type") or template.get("type") or "generic-rest").strip()
        base_url = str(payload.get("base_url") if payload.get("base_url") is not None else template.get("base_url", "")).strip()
        local_network = bool(payload.get("local_network", True))
        if base_url and ctype != "mqtt":
            validate_url(base_url, allow_private=local_network)
        env = {}
        for key, value in dict(payload.get("env") or {}).items():
            if value:
                env[str(key)] = validate_env_name(str(value))
        options = payload.get("options") if isinstance(payload.get("options"), dict) else {}
        # Options are for non-secret settings only.
        for key in list(options):
            if re.search(r"(?i)token|secret|password|api[_-]?key|authorization", str(key)):
                raise HubError("Secrets belong in environment variables, not connector options.")
        item = {
            "id": instance_id,
            "template_id": template_id or instance_id,
            "name": str(payload.get("name") or template.get("name") or instance_id)[:80],
            "type": ctype,
            "base_url": base_url.rstrip("/"),
            "model": str(payload.get("model") or "")[:160],
            "local_network": local_network,
            "enabled": bool(payload.get("enabled", True)),
            "env": env,
            "options": options,
            "capabilities": list(template.get("capabilities", [])),
            "risk": template.get("risk", "medium"),
        }
        with self.lock:
            data = self._read()
            data["instances"] = [x for x in data["instances"] if x.get("id") != instance_id] + [item]
            self._write(data)
        self.audit("instance_saved", {"instance_id": instance_id, "type": ctype})
        return redact(item)

    def remove_instance(self, instance_id: str) -> None:
        with self.lock:
            data = self._read()
            before = len(data["instances"])
            data["instances"] = [x for x in data["instances"] if x.get("id") != instance_id]
            if len(data["instances"]) == before:
                raise HubError("Connector instance not found.")
            self._write(data)
        self.audit("instance_removed", {"instance_id": instance_id})

    def add_mcp_server(self, payload: dict) -> dict:
        name = str(payload.get("name") or "").strip().lower()
        if not ID_RE.fullmatch(name):
            raise HubError("MCP server name must use lowercase letters, numbers, - or _.")
        transport = str(payload.get("transport") or "http").strip()
        if transport not in {"http", "stdio"}:
            raise HubError("MCP transport must be http or stdio.")
        item = {"name": name, "transport": transport, "url": "", "command": "", "args": [], "env": {}}
        if transport == "http":
            item["url"] = validate_url(str(payload.get("url") or ""), allow_private=bool(payload.get("local_network", True)))
        else:
            # Stored for export/review only. The hub does not execute stdio commands.
            item["command"] = str(payload.get("command") or "")[:240]
            item["args"] = [str(x)[:240] for x in list(payload.get("args") or [])[:20]]
            if not item["command"]:
                raise HubError("A stdio MCP server needs a command for export.")
        for key, value in dict(payload.get("env") or {}).items():
            if value:
                item["env"][str(key)] = validate_env_name(str(value))
        with self.lock:
            data = self._read()
            data["mcp_servers"] = [x for x in data["mcp_servers"] if x.get("name") != name] + [item]
            self._write(data)
        self.audit("mcp_server_saved", {"name": name, "transport": transport})
        return redact(item)

    def mcp_servers(self) -> list[dict]:
        with self.lock:
            return list(self._read()["mcp_servers"])

    def export_mcp(self) -> dict:
        servers = {}
        for item in self.mcp_servers():
            if item["transport"] == "http":
                servers[item["name"]] = {"type": "http", "url": item["url"]}
            else:
                servers[item["name"]] = {
                    "command": item["command"],
                    "args": item["args"],
                    "env": {k: "${" + v + "}" for k, v in item.get("env", {}).items()},
                }
        return {"mcpServers": servers, "_warning": "Review every command, URL and permission before importing. Secrets stay in environment variables."}

    def audit(self, event: str, details: dict | None = None) -> None:
        import datetime

        record = {
            "time": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "event": event,
            "details": redact(details or {}),
            "id": secrets.token_hex(6),
        }
        with self.lock:
            with self.audit_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def audit_tail(self, limit: int = 100) -> list[dict]:
        if not self.audit_path.exists():
            return []
        lines = self.audit_path.read_text(encoding="utf-8", errors="ignore").splitlines()[-max(1, min(limit, 500)):]
        out = []
        for line in lines:
            try:
                out.append(redact(json.loads(line)))
            except json.JSONDecodeError:
                continue
        return list(reversed(out))
