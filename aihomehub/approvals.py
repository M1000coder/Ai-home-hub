from __future__ import annotations

import hashlib
import json
import secrets
import threading
import time

from .security import HubError, redact

HIGH_RISK_HOME_DOMAINS = {"lock", "alarm_control_panel", "cover", "climate", "water_heater", "siren", "valve"}
HIGH_RISK_SERVICES = {"unlock", "disarm", "open_cover", "open", "turn_on", "set_temperature", "set_hvac_mode"}


def action_risk(kind: str, payload: dict) -> str:
    if kind == "home_service":
        domain = str(payload.get("domain", ""))
        service = str(payload.get("service", ""))
        if domain in HIGH_RISK_HOME_DOMAINS or service in HIGH_RISK_SERVICES:
            return "high"
        return "medium"
    if kind in {"mqtt_publish", "mcp_call"}:
        return "high"
    return "medium"


class ApprovalStore:
    """Exact-action approvals. Nothing here executes by itself."""

    def __init__(self, ttl_seconds: int = 600):
        self.ttl = ttl_seconds
        self.lock = threading.Lock()
        self.items: dict[str, dict] = {}

    def propose(self, kind: str, instance_id: str, payload: dict, summary: str = "") -> dict:
        if kind not in {"home_service", "generic_write", "webhook", "mqtt_publish", "mcp_call"}:
            raise HubError("Unknown action kind.")
        if not isinstance(payload, dict):
            raise HubError("Action payload must be an object.")
        canonical = json.dumps({"kind": kind, "instance_id": instance_id, "payload": payload}, sort_keys=True, ensure_ascii=False)
        item = {
            "id": secrets.token_urlsafe(9),
            "kind": kind,
            "instance_id": instance_id,
            "payload": payload,
            "summary": summary[:240] or kind.replace("_", " "),
            "risk": action_risk(kind, payload),
            "hash": hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16],
            "created_at": time.time(),
            "expires_at": time.time() + self.ttl,
            "status": "pending",
        }
        with self.lock:
            self._prune()
            self.items[item["id"]] = item
        return self.public(item)

    def _prune(self) -> None:
        now = time.time()
        for item in self.items.values():
            if item["status"] == "pending" and item["expires_at"] < now:
                item["status"] = "expired"

    def public(self, item: dict) -> dict:
        return redact({k: v for k, v in item.items()})

    def list(self) -> list[dict]:
        with self.lock:
            self._prune()
            return [self.public(x) for x in sorted(self.items.values(), key=lambda x: x["created_at"], reverse=True)]

    def claim(self, approval_id: str, confirmation: str = "") -> dict:
        with self.lock:
            self._prune()
            item = self.items.get(approval_id)
            if not item:
                raise HubError("Approval not found.")
            if item["status"] != "pending":
                raise HubError(f"Approval is already {item['status']}.")
            if item["risk"] == "high" and confirmation.strip() != f"APPROVE {approval_id}":
                raise HubError(f"High-risk action: type APPROVE {approval_id} to confirm the exact action.")
            item["status"] = "approved"
            return dict(item)

    def finish(self, approval_id: str, ok: bool) -> None:
        with self.lock:
            if approval_id in self.items:
                self.items[approval_id]["status"] = "done" if ok else "failed"

    def reject(self, approval_id: str) -> dict:
        with self.lock:
            self._prune()
            item = self.items.get(approval_id)
            if not item:
                raise HubError("Approval not found.")
            if item["status"] != "pending":
                raise HubError(f"Approval is already {item['status']}.")
            item["status"] = "rejected"
            return self.public(item)
