import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from aihomehub import connectors, mqtt
from aihomehub.approvals import ApprovalStore
from aihomehub.config import ConfigStore, load_catalog
from aihomehub.security import HubError, redact, validate_url
from aihomehub.server import HubApp


class FakeAPI(BaseHTTPRequestHandler):
    calls = []

    def log_message(self, *args):
        return

    def _json(self, data):
        raw = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        FakeAPI.calls.append(("GET", self.path, dict(self.headers)))
        if self.path == "/api/tags":
            return self._json({"models": [{"name": "tiny"}]})
        if self.path == "/api/states":
            return self._json([{"entity_id": "light.kitchen", "state": "off", "attributes": {"friendly_name": "Kitchen"}}])
        if self.path.startswith("/users/example/repos"):
            return self._json([{"full_name": "example/demo", "private": False, "description": "Demo", "language": "Python", "stargazers_count": 3, "updated_at": "2026-01-01", "html_url": "https://example.invalid/demo"}])
        return self._json({"ok": True})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length) or b"{}")
        FakeAPI.calls.append(("POST", self.path, body))
        if self.path == "/api/chat":
            return self._json({"message": {"content": "hello from fake model"}})
        if self.path.startswith("/api/services/"):
            return self._json([{"entity_id": "light.kitchen", "state": "on"}])
        if self.path == "/mcp":
            if body.get("method") == "tools/list":
                return self._json({"jsonrpc": "2.0", "id": 1, "result": {"tools": [{"name": "read_status", "description": "Read"}]}})
            return self._json({"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": "done"}]}})
        return self._json({"ok": True})


class HubTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeAPI)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        os.environ["HA_TOKEN"] = "test-token-not-real"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def base(self):
        return f"http://127.0.0.1:{self.port}"

    def test_catalog_is_large_and_honest(self):
        catalog = load_catalog()
        self.assertGreaterEqual(len(catalog), 70)
        self.assertEqual(len({c["id"] for c in catalog}), len(catalog))
        self.assertTrue(all(c["status"] in {"built-in", "generic", "guide"} for c in catalog))
        self.assertTrue(all(c.get("free") and c.get("setup") for c in catalog))

    def test_config_stores_env_names_not_secrets(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = ConfigStore(tmp)
            item = store.add_instance({"template_id": "home-assistant", "instance_id": "home", "base_url": self.base(), "env": {"token": "HA_TOKEN"}})
            self.assertEqual(item["env"]["token"], "HA_TOKEN")
            self.assertNotIn("test-token-not-real", Path(tmp, "config.json").read_text())
            with self.assertRaises(HubError):
                store.add_instance({"template_id": "generic-rest", "instance_id": "bad", "base_url": self.base(), "options": {"api_key": "nope"}})

    def test_ssrf_and_redaction(self):
        with self.assertRaises(HubError):
            validate_url("http://169.254.169.254/latest/meta-data", allow_private=True)
        with self.assertRaises(HubError):
            validate_url("http://127.0.0.1:8765", allow_private=False)
        self.assertNotIn("abc123456789", str(redact({"token": "abc123456789", "text": "Bearer abc123456789"})))

    def test_ollama_and_home_and_github_adapters(self):
        ollama = {"id": "ollama", "type": "ollama", "base_url": self.base(), "model": "tiny", "local_network": True, "env": {}}
        self.assertEqual(connectors.test_instance(ollama)["models"], ["tiny"])
        self.assertEqual(connectors.chat(ollama, [{"role": "user", "content": "hi"}])["text"], "hello from fake model")
        home = {"id": "home", "type": "home-assistant", "base_url": self.base(), "local_network": True, "env": {"token": "HA_TOKEN"}}
        self.assertEqual(connectors.home_entities(home)[0]["entity_id"], "light.kitchen")
        github = {"id": "gh", "type": "github", "base_url": self.base(), "local_network": True, "env": {}, "options": {"owner": "example"}}
        self.assertEqual(connectors.github_repos(github)[0]["name"], "example/demo")

    def test_approval_gate_exact_and_high_risk(self):
        store = ApprovalStore()
        low = store.propose("home_service", "home", {"domain": "light", "service": "turn_on", "data": {"entity_id": "light.kitchen"}})
        self.assertEqual(low["risk"], "high")  # turn_on is intentionally conservative
        with self.assertRaises(HubError):
            store.claim(low["id"], "yes")
        claimed = store.claim(low["id"], f"APPROVE {low['id']}")
        self.assertEqual(claimed["status"], "approved")
        with self.assertRaises(HubError):
            store.claim(low["id"], f"APPROVE {low['id']}")

    def test_app_action_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = HubApp(tmp)
            app.route("POST", "/api/instances", {}, {"template_id": "home-assistant", "instance_id": "home", "base_url": self.base(), "env": {"token": "HA_TOKEN"}})
            proposed = app.route("POST", "/api/actions/propose", {}, {"kind": "home_service", "instance_id": "home", "payload": {"domain": "light", "service": "turn_on", "data": {"entity_id": "light.kitchen"}}, "summary": "Kitchen on"})["approval"]
            result = app.route("POST", f"/api/approvals/{proposed['id']}/approve", {}, {"confirmation": f"APPROVE {proposed['id']}"})
            self.assertTrue(result["ok"])
            self.assertTrue(any(call[1] == "/api/services/light/turn_on" for call in FakeAPI.calls))

    def test_mcp_tools_and_call_adapter(self):
        instance = {"id": "mcp", "type": "mcp-http", "base_url": self.base() + "/mcp", "local_network": True, "env": {}}
        self.assertEqual(connectors.mcp_tools(instance)[0]["name"], "read_status")
        self.assertIn("content", connectors.mcp_call(instance, "read_status", {}))

    def test_mqtt_packet_encoding(self):
        connect = mqtt.build_connect("hub", "user", "pass")
        publish = mqtt.build_publish("home/light/set", "ON", retain=True)
        self.assertEqual(connect[0], 0x10)
        self.assertIn(b"MQTT", connect)
        self.assertEqual(publish[0], 0x31)
        self.assertIn(b"home/light/set", publish)
        with self.assertRaises(HubError):
            mqtt.build_publish("home/+/set", "ON")

    def test_rss_parser(self):
        xml = """<rss><channel><item><title>Hello</title><link>https://example.invalid/a</link><description>World</description></item></channel></rss>"""
        original = connectors.http_text
        connectors.http_text = lambda *a, **k: xml
        try:
            self.assertEqual(connectors.rss("https://example.invalid/feed")[0]["title"], "Hello")
        finally:
            connectors.http_text = original

    def test_ui_and_docs_exist(self):
        html = (ROOT / "web" / "index.html").read_text()
        self.assertIn("AI Home Hub", html)
        self.assertIn("Approvals", html)
        self.assertTrue((ROOT / "docs" / "SECURITY.md").exists())
        self.assertTrue((ROOT / "skill" / "SKILL.md").exists())


if __name__ == "__main__":
    unittest.main()


class MasterclassV2Tests(unittest.TestCase):
    def test_catalog_schema_steps_and_breadth(self):
        import json as _json
        catalog = _json.loads((ROOT / "catalog" / "connectors.json").read_text())["connectors"]
        self.assertGreaterEqual(len(catalog), 120)
        ids = [c["id"] for c in catalog]
        self.assertEqual(len(ids), len(set(ids)))
        for c in catalog:
            self.assertIn(c["status"], {"built-in", "generic", "guide"})
            self.assertGreaterEqual(len(c.get("steps", [])), 4, c["id"])
            self.assertTrue(c["free"] and c["setup"] and c["capabilities"], c["id"])
        names = " ".join(c["name"].lower() for c in catalog)
        for needle in ["openai", "deepseek", "mistral", "groq", "openrouter", "grok", "home assistant", "alarmo", "openhab", "matter", "whisper", "piper"]:
            self.assertIn(needle, names)

    def test_home_summary_alerts(self):
        original = connectors.home_entities
        connectors.home_entities = lambda instance, domain="": [
            {"entity_id": "alarm_control_panel.home", "domain": "alarm_control_panel", "name": "Home alarm", "state": "triggered"},
            {"entity_id": "lock.front", "domain": "lock", "name": "Front lock", "state": "unlocked"},
            {"entity_id": "binary_sensor.smoke", "domain": "binary_sensor", "name": "Smoke", "state": "on", "device_class": "smoke"},
            {"entity_id": "sensor.batt", "domain": "sensor", "name": "Sensor", "state": "12", "battery_level": 12},
            {"entity_id": "light.kitchen", "domain": "light", "name": "Kitchen", "state": "on"},
        ]
        try:
            summary = connectors.home_summary({"id": "ha", "type": "home-assistant"})
        finally:
            connectors.home_entities = original
        self.assertEqual(summary["total"], 5)
        levels = [a["level"] for a in summary["alerts"]]
        self.assertEqual(levels[:2], ["critical", "critical"])
        self.assertIn("warning", levels)
        self.assertEqual(summary["domains"]["light"]["on"], 1)

    def test_masterclass_ui_and_docs(self):
        html = (ROOT / "web" / "index.html").read_text()
        js = (ROOT / "web" / "app.js").read_text()
        css = (ROOT / "web" / "styles.css").read_text()
        for marker in ["wizard", "palette", "themeBtn", "loadSummary", "dialogSteps", "Skip to content"]:
            self.assertIn(marker, html + js)
        self.assertIn('data-theme="light"', css)
        self.assertTrue((ROOT / "docs" / "COMPATIBILITY.md").exists())
        self.assertTrue((ROOT / "docs" / "STEP_BY_STEP.md").exists())
        self.assertIn("121", (ROOT / "README.md").read_text())
