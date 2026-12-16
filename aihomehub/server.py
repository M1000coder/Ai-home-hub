from __future__ import annotations

import json
import mimetypes
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import connectors
from .approvals import ApprovalStore
from .config import ROOT, ConfigStore, load_catalog
from .security import HubError, redact

WEB = ROOT / "web"


class HubApp:
    def __init__(self, data_dir=None):
        self.store = ConfigStore(data_dir)
        self.approvals = ApprovalStore()

    def route(self, method: str, path: str, query: dict, payload: dict):
        if method == "GET" and path == "/api/health":
            return {"ok": True, "name": "AI Home Hub", "version": "2.0.0", "demo": True}
        if method == "GET" and path == "/api/catalog":
            return {"connectors": load_catalog()}
        if method == "GET" and path == "/api/instances":
            return {"instances": redact(self.store.instances()), "mcp_servers": redact(self.store.mcp_servers())}
        if method == "POST" and path == "/api/instances":
            return {"instance": self.store.add_instance(payload)}
        if method == "DELETE" and path.startswith("/api/instances/"):
            self.store.remove_instance(path.rsplit("/", 1)[-1])
            return {"ok": True}
        if method == "POST" and path == "/api/mcp-servers":
            return {"server": self.store.add_mcp_server(payload)}
        if method == "GET" and path == "/api/export/config":
            return self.store.public_config()
        if method == "GET" and path == "/api/export/mcp":
            return self.store.export_mcp()
        if method == "POST" and path == "/api/test":
            instance = self.store.get_instance(str(payload.get("instance_id", "")))
            result = connectors.test_instance(instance)
            self.store.audit("connector_tested", {"instance_id": instance["id"], "ok": True})
            return redact(result)
        if method == "POST" and path == "/api/chat":
            instance = self.store.get_instance(str(payload.get("instance_id", "")))
            result = connectors.chat(instance, list(payload.get("messages") or []), str(payload.get("model") or ""))
            self.store.audit("chat", {"instance_id": instance["id"], "model": result.get("model")})
            return redact(result)
        if method == "POST" and path == "/api/compare":
            ids = [str(x) for x in list(payload.get("instance_ids") or [])[:3]]
            if not ids:
                raise HubError("Choose at least one model connector.")
            answers = []
            for instance_id in ids:
                instance = self.store.get_instance(instance_id)
                try:
                    answers.append({"instance_id": instance_id, **connectors.chat(instance, list(payload.get("messages") or []), str(payload.get("model") or ""))})
                except Exception as exc:  # keep other models usable
                    answers.append({"instance_id": instance_id, "error": str(redact(str(exc)))})
            return {"answers": redact(answers)}
        if method == "GET" and path == "/api/home/entities":
            instance = self.store.get_instance(query.get("instance_id", [""])[0])
            return {"entities": connectors.home_entities(instance, query.get("domain", [""])[0])}
        if method == "GET" and path == "/api/home/summary":
            instance = self.store.get_instance(query.get("instance_id", [""])[0])
            return connectors.home_summary(instance)
        if method == "GET" and path == "/api/github/repos":
            instance = self.store.get_instance(query.get("instance_id", [""])[0])
            return {"repos": connectors.github_repos(instance, query.get("owner", [""])[0])}
        if method == "GET" and path == "/api/jellyfin/items":
            instance = self.store.get_instance(query.get("instance_id", [""])[0])
            return {"items": connectors.jellyfin_items(instance)}
        if method == "GET" and path == "/api/nextcloud/files":
            instance = self.store.get_instance(query.get("instance_id", [""])[0])
            return {"files": connectors.nextcloud_list(instance)}
        if method == "POST" and path == "/api/generic-read":
            instance = self.store.get_instance(str(payload.get("instance_id", "")))
            return {"result": connectors.generic_read(instance, str(payload.get("path", "/")))}
        if method == "GET" and path == "/api/weather":
            return connectors.weather(float(query.get("latitude", ["0"])[0]), float(query.get("longitude", ["0"])[0]))
        if method == "POST" and path == "/api/rss":
            return {"items": connectors.rss(str(payload.get("url", "")))}
        if method == "POST" and path == "/api/mcp/tools":
            instance = self.store.get_instance(str(payload.get("instance_id", "")))
            return {"tools": connectors.mcp_tools(instance)}
        if method == "POST" and path == "/api/actions/propose":
            instance_id = str(payload.get("instance_id", ""))
            self.store.get_instance(instance_id)  # validate before approval exists
            item = self.approvals.propose(str(payload.get("kind", "")), instance_id, dict(payload.get("payload") or {}), str(payload.get("summary") or ""))
            self.store.audit("action_proposed", {"approval_id": item["id"], "kind": item["kind"], "risk": item["risk"], "hash": item["hash"]})
            return {"approval": item}
        if method == "GET" and path == "/api/approvals":
            return {"approvals": self.approvals.list()}
        match = re.fullmatch(r"/api/approvals/([^/]+)/(approve|reject)", path)
        if method == "POST" and match:
            approval_id, verb = match.groups()
            if verb == "reject":
                item = self.approvals.reject(approval_id)
                self.store.audit("action_rejected", {"approval_id": approval_id})
                return {"approval": item}
            item = self.approvals.claim(approval_id, str(payload.get("confirmation") or ""))
            try:
                instance = self.store.get_instance(item["instance_id"])
                result = connectors.execute_action(instance, item["kind"], item["payload"])
            except Exception as exc:
                self.approvals.finish(approval_id, False)
                self.store.audit("action_failed", {"approval_id": approval_id, "error": str(exc)[:300]})
                raise
            self.approvals.finish(approval_id, True)
            self.store.audit("action_executed", {"approval_id": approval_id, "kind": item["kind"], "hash": item["hash"]})
            return {"ok": True, "result": redact(result)}
        if method == "GET" and path == "/api/audit":
            return {"events": self.store.audit_tail()}
        raise HubError("Route not found.")


def make_handler(app: HubApp):
    class Handler(BaseHTTPRequestHandler):
        server_version = "AIHomeHub/1.0"

        def log_message(self, fmt, *args):
            return

        def _send_json(self, status: int, data: dict):
            raw = json.dumps(redact(data), ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(raw)

        def _authorized(self) -> bool:
            token = os.environ.get("AI_HOME_HUB_TOKEN", "")
            if not token:
                return True
            supplied = self.headers.get("X-Hub-Token", "") or self.headers.get("Authorization", "").removeprefix("Bearer ").strip()
            return supplied == token

        def _handle(self, method: str):
            parsed = urlparse(self.path)
            path = parsed.path
            if path.startswith("/api/") and path != "/api/health" and not self._authorized():
                return self._send_json(401, {"error": "Hub token required."})
            if method in {"POST", "DELETE"}:
                origin = self.headers.get("Origin", "")
                if origin and urlparse(origin).netloc != self.headers.get("Host", ""):
                    return self._send_json(403, {"error": "Cross-origin request blocked."})
            payload = {}
            if method == "POST":
                length = int(self.headers.get("Content-Length") or 0)
                if length > 1_000_000:
                    return self._send_json(413, {"error": "Request too large."})
                raw = self.rfile.read(length) if length else b"{}"
                try:
                    payload = json.loads(raw.decode("utf-8") or "{}")
                except json.JSONDecodeError:
                    return self._send_json(400, {"error": "Invalid JSON."})
                if not isinstance(payload, dict):
                    return self._send_json(400, {"error": "JSON object required."})
            try:
                if path.startswith("/api/"):
                    return self._send_json(200, app.route(method, path, parse_qs(parsed.query), payload))
                return self._static(path)
            except HubError as exc:
                return self._send_json(400, {"error": str(redact(str(exc)))})
            except Exception as exc:
                return self._send_json(500, {"error": "Hub error: " + str(redact(str(exc)))[:300]})

        def _static(self, path: str):
            if path == "/":
                path = "/index.html"
            target = (WEB / path.lstrip("/")).resolve()
            if WEB.resolve() not in target.parents and target != WEB.resolve():
                return self._send_json(404, {"error": "Not found."})
            if not target.is_file():
                return self._send_json(404, {"error": "Not found."})
            raw = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mimetypes.guess_type(target.name)[0] or "application/octet-stream")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            self._handle("GET")

        def do_POST(self):
            self._handle("POST")

        def do_DELETE(self):
            self._handle("DELETE")

    return Handler


def serve(host: str = "127.0.0.1", port: int = 8765, data_dir=None) -> None:
    if host not in {"127.0.0.1", "localhost", "::1"} and not os.environ.get("AI_HOME_HUB_TOKEN"):
        raise SystemExit("Refusing non-local bind without AI_HOME_HUB_TOKEN. Set a long random token first.")
    app = HubApp(data_dir)
    server = ThreadingHTTPServer((host, port), make_handler(app))
    print(f"AI Home Hub: http://{host}:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
