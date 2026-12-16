from __future__ import annotations

import base64
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from . import mqtt as mqtt_client
from .security import HubError, redact, secret_from_env, validate_url

MAX_RESPONSE = 2_000_000


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise HubError("Redirects are blocked for connector APIs; configure the final URL.")


_OPENER = urllib.request.build_opener(_NoRedirect)


def http_json(method: str, url: str, *, headers: dict | None = None, body=None, timeout: float = 20, allow_private: bool = True):
    validate_url(url, allow_private=allow_private)
    data = None
    final_headers = {"Accept": "application/json", "User-Agent": "AI-Home-Hub/1.0"}
    if headers:
        final_headers.update(headers)
    if body is not None:
        if isinstance(body, (dict, list)):
            data = json.dumps(body).encode("utf-8")
            final_headers.setdefault("Content-Type", "application/json")
        elif isinstance(body, str):
            data = body.encode("utf-8")
        else:
            data = bytes(body)
    req = urllib.request.Request(url, data=data, headers=final_headers, method=method.upper())
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            raw = resp.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise HubError("Connector response is too large.")
            text = raw.decode("utf-8", errors="replace")
            if not text.strip():
                return {"ok": True, "status": resp.status}
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return {"ok": True, "status": resp.status, "text": text[:20000]}
    except urllib.error.HTTPError as exc:
        raw = exc.read(20000).decode("utf-8", errors="replace") if exc.fp else ""
        raise HubError(f"Connector returned HTTP {exc.code}: {redact(raw)[:500]}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise HubError(f"Connector unreachable: {redact(str(exc))[:300]}") from exc


def http_text(method: str, url: str, *, headers: dict | None = None, body=None, timeout: float = 20, allow_private: bool = True) -> str:
    validate_url(url, allow_private=allow_private)
    data = body.encode("utf-8") if isinstance(body, str) else body
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "AI-Home-Hub/1.0", **(headers or {})}, method=method.upper())
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            raw = resp.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise HubError("Connector response is too large.")
            return raw.decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        raise HubError(f"Connector returned HTTP {exc.code}.") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise HubError(f"Connector unreachable: {redact(str(exc))[:300]}") from exc


def _env(instance: dict, key: str, required: bool = False) -> str:
    return secret_from_env((instance.get("env") or {}).get(key), required=required)


def _base(instance: dict) -> str:
    base = str(instance.get("base_url") or "").rstrip("/")
    if not base:
        raise HubError("This connector needs a base URL.")
    return base


def _openai_base(instance: dict) -> str:
    base = _base(instance)
    return base if base.endswith("/v1") else base + "/v1"


def test_instance(instance: dict) -> dict:
    ctype = instance.get("type")
    local = bool(instance.get("local_network", True))
    if ctype == "demo":
        return {"ok": True, "message": "Demo Brain is ready offline."}
    if ctype == "ollama":
        data = http_json("GET", _base(instance) + "/api/tags", allow_private=local)
        return {"ok": True, "models": [m.get("name") for m in data.get("models", [])][:50]}
    if ctype == "openai-compatible":
        token = _env(instance, "api_key")
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        data = http_json("GET", _openai_base(instance) + "/models", headers=headers, allow_private=local)
        return {"ok": True, "models": [m.get("id") for m in data.get("data", [])][:50]}
    if ctype == "home-assistant":
        token = _env(instance, "token", required=True)
        data = http_json("GET", _base(instance) + "/api/", headers={"Authorization": f"Bearer {token}"}, allow_private=local)
        return {"ok": True, "message": data.get("message", "Home Assistant reachable")}
    if ctype == "github":
        return {"ok": True, "repos": github_repos(instance, limit=5)}
    if ctype == "jellyfin":
        data = http_json("GET", _base(instance) + "/System/Info/Public", allow_private=local)
        return {"ok": True, "server": data.get("ServerName"), "version": data.get("Version")}
    if ctype == "nextcloud":
        return {"ok": True, "files": nextcloud_list(instance)[:20]}
    if ctype == "mqtt":
        return {"ok": True, "message": "MQTT is configured. Publishing still requires exact-action approval."}
    if ctype == "mcp-http":
        return {"ok": True, "tools": mcp_tools(instance)}
    if ctype in {"generic-rest", "webhook", "rss", "open-meteo"}:
        return {"ok": True, "message": "Configured. Use a read action to verify the endpoint."}
    return {"ok": True, "message": "Guide connector configured; follow its setup notes."}


def chat(instance: dict, messages: list[dict], model: str = "") -> dict:
    ctype = instance.get("type")
    local = bool(instance.get("local_network", True))
    clean = []
    for msg in messages[-30:]:
        role = str(msg.get("role", "user"))
        if role not in {"system", "user", "assistant"}:
            role = "user"
        clean.append({"role": role, "content": str(msg.get("content", ""))[:20000]})
    chosen = model or instance.get("model") or ""
    if ctype == "demo":
        last = clean[-1]["content"] if clean else ""
        return {"model": "demo", "text": demo_reply(last)}
    if ctype == "ollama":
        if not chosen:
            raise HubError("Choose an Ollama model first.")
        data = http_json("POST", _base(instance) + "/api/chat", body={"model": chosen, "messages": clean, "stream": False}, allow_private=local, timeout=120)
        return {"model": chosen, "text": (data.get("message") or {}).get("content", "")}
    if ctype == "openai-compatible":
        if not chosen:
            raise HubError("Choose a model first.")
        token = _env(instance, "api_key")
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        data = http_json("POST", _openai_base(instance) + "/chat/completions", headers=headers, body={"model": chosen, "messages": clean}, allow_private=local, timeout=120)
        choices = data.get("choices") or []
        text = ((choices[0].get("message") or {}).get("content", "") if choices else "")
        return {"model": chosen, "text": text}
    if ctype == "anthropic-compatible":
        if not chosen:
            raise HubError("Choose a model first.")
        token = _env(instance, "api_key")
        system = "\n".join(m["content"] for m in clean if m["role"] == "system")
        turns = [m for m in clean if m["role"] != "system"] or [{"role": "user", "content": "Hello"}]
        headers = {"anthropic-version": "2023-06-01"}
        if token:
            headers["x-api-key"] = token
        data = http_json("POST", _base(instance) + "/v1/messages", headers=headers, body={"model": chosen, "max_tokens": 2048, "system": system, "messages": turns}, allow_private=local, timeout=120)
        text = "".join(part.get("text", "") for part in data.get("content", []) if isinstance(part, dict))
        return {"model": chosen, "text": text}
    if ctype == "gemini":
        if not chosen:
            raise HubError("Choose a Gemini model first.")
        token = _env(instance, "api_key", required=True)
        prompt = "\n\n".join(f"{m['role']}: {m['content']}" for m in clean)
        url = _base(instance) + f"/v1beta/models/{urllib.parse.quote(chosen, safe='')}:generateContent"
        data = http_json("POST", url, headers={"x-goog-api-key": token}, body={"contents": [{"parts": [{"text": prompt}]}]}, allow_private=False, timeout=120)
        candidates = data.get("candidates") or []
        parts = (((candidates[0].get("content") or {}).get("parts") or []) if candidates else [])
        return {"model": chosen, "text": "".join(p.get("text", "") for p in parts if isinstance(p, dict))}
    raise HubError("This connector is not a chat model. Choose an AI model connector.")


def demo_reply(text: str) -> str:
    low = text.lower()
    if any(word in low for word in ["light", "lamp", "home", "house", "maison", "lumière", "lumiere"]):
        return ("Demo plan: I would first read Home Assistant entities, show the exact light and service, "
                "then wait for your approval before changing anything. Connect Home Assistant and a local model to make this real.")
    if any(word in low for word in ["github", "repo", "code"]):
        return "Demo plan: connect GitHub read-only, list repositories, then let a coding agent propose changes. Writes stay behind approval."
    if any(word in low for word in ["weather", "météo", "meteo"]):
        return "Demo plan: use the Open-Meteo card with coordinates you choose. No API key is needed for non-commercial use."
    return ("I am the offline Demo Brain. Connect Ollama, LM Studio, llama.cpp or another model, "
            "then I can route the same request to a real AI while keeping home actions behind approval.")


def home_entities(instance: dict, domain: str = "") -> list[dict]:
    token = _env(instance, "token", required=True)
    data = http_json("GET", _base(instance) + "/api/states", headers={"Authorization": f"Bearer {token}"}, allow_private=bool(instance.get("local_network", True)))
    out = []
    for item in data if isinstance(data, list) else []:
        entity_id = str(item.get("entity_id", ""))
        if domain and not entity_id.startswith(domain + "."):
            continue
        attrs = item.get("attributes") or {}
        out.append({
            "entity_id": entity_id,
            "state": item.get("state"),
            "name": attrs.get("friendly_name") or entity_id,
            "unit": attrs.get("unit_of_measurement"),
            "domain": entity_id.split(".")[0] if "." in entity_id else "",
            "device_class": attrs.get("device_class"),
            "battery_level": attrs.get("battery_level"),
            "last_changed": item.get("last_changed"),
        })
    return out[:500]


def execute_action(instance: dict, kind: str, payload: dict) -> dict:
    local = bool(instance.get("local_network", True))
    if kind == "home_service":
        if instance.get("type") != "home-assistant":
            raise HubError("Home actions require a Home Assistant connector.")
        domain = str(payload.get("domain", ""))
        service = str(payload.get("service", ""))
        if not re.fullmatch(r"[a-z0-9_]+", domain) or not re.fullmatch(r"[a-z0-9_]+", service):
            raise HubError("Invalid Home Assistant domain/service.")
        data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
        token = _env(instance, "token", required=True)
        result = http_json("POST", f"{_base(instance)}/api/services/{domain}/{service}", headers={"Authorization": f"Bearer {token}"}, body=data, allow_private=local)
        return {"ok": True, "changed": result if isinstance(result, list) else []}
    if kind == "generic_write":
        method = str(payload.get("method", "POST")).upper()
        if method not in {"POST", "PUT", "PATCH", "DELETE"}:
            raise HubError("Generic write method must be POST, PUT, PATCH or DELETE.")
        path = str(payload.get("path", ""))
        if not path.startswith("/") or ".." in path:
            raise HubError("Generic write path must start with / and stay inside the connector base URL.")
        token = _env(instance, "token") or _env(instance, "api_key")
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        return {"ok": True, "result": redact(http_json(method, _base(instance) + path, headers=headers, body=payload.get("body") or {}, allow_private=local))}
    if kind == "webhook":
        url = _env(instance, "webhook_url") or str(payload.get("url") or instance.get("base_url") or "")
        if not url:
            raise HubError("Webhook URL must be stored in an environment variable or connector base URL.")
        body = payload.get("body") if isinstance(payload.get("body"), dict) else {"text": str(payload.get("text", ""))[:2000]}
        # ntfy accepts plain text; most chat webhooks accept JSON. JSON is the safe common denominator.
        return {"ok": True, "result": redact(http_json("POST", url, body=body, allow_private=local))}
    if kind == "mqtt_publish":
        username = _env(instance, "username")
        password = _env(instance, "password")
        return mqtt_client.publish(
            str(instance.get("base_url") or ""),
            str(payload.get("topic", "")),
            str(payload.get("payload", ""))[:10000],
            username=username,
            password=password,
            retain=bool(payload.get("retain", False)),
            allow_private=local,
        )
    if kind == "mcp_call":
        return {"ok": True, "result": redact(mcp_call(instance, str(payload.get("tool", "")), payload.get("arguments") or {}))}
    raise HubError("Unknown action kind.")


def generic_read(instance: dict, path: str) -> dict:
    if not path.startswith("/") or ".." in path:
        raise HubError("Read path must start with / and stay inside the connector base URL.")
    token = _env(instance, "token") or _env(instance, "api_key")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return redact(http_json("GET", _base(instance) + path, headers=headers, allow_private=bool(instance.get("local_network", True))))


def github_repos(instance: dict, owner: str = "", limit: int = 30) -> list[dict]:
    token = _env(instance, "token")
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    owner = owner or str((instance.get("options") or {}).get("owner") or "")
    if owner:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", owner):
            raise HubError("Invalid GitHub owner.")
        url = f"{_base(instance)}/users/{owner}/repos?per_page={min(limit,100)}&sort=updated"
    elif token:
        url = f"{_base(instance)}/user/repos?per_page={min(limit,100)}&sort=updated"
    else:
        raise HubError("Enter a GitHub owner for public repositories, or set a token environment variable for your own repos.")
    data = http_json("GET", url, headers=headers, allow_private=bool(instance.get("local_network", False)))
    return [{
        "name": r.get("full_name"), "private": r.get("private"), "description": r.get("description"),
        "language": r.get("language"), "stars": r.get("stargazers_count"), "updated_at": r.get("updated_at"),
        "url": r.get("html_url"),
    } for r in data if isinstance(r, dict)][:limit]


def jellyfin_items(instance: dict, limit: int = 30) -> list[dict]:
    token = _env(instance, "api_key", required=True)
    headers = {"Authorization": f'MediaBrowser Token="{token}", Client="AI Home Hub", Device="Hub", DeviceId="ai-home-hub", Version="1.0.0"'}
    url = _base(instance) + f"/Items?Recursive=true&Limit={min(limit,100)}&SortBy=DateCreated&SortOrder=Descending"
    data = http_json("GET", url, headers=headers, allow_private=bool(instance.get("local_network", True)))
    return [{"name": i.get("Name"), "type": i.get("Type"), "year": i.get("ProductionYear"), "id": i.get("Id")} for i in data.get("Items", [])]


def nextcloud_list(instance: dict) -> list[str]:
    username = str((instance.get("options") or {}).get("username") or "")
    if not username:
        raise HubError("Set the Nextcloud username in connector options.")
    password = _env(instance, "app_password", required=True)
    auth = base64.b64encode(f"{username}:{password}".encode()).decode()
    url = _base(instance) + f"/remote.php/dav/files/{urllib.parse.quote(username)}/"
    text = http_text("PROPFIND", url, headers={"Authorization": f"Basic {auth}", "Depth": "1", "Content-Type": "application/xml"}, body='<?xml version="1.0"?><d:propfind xmlns:d="DAV:"><d:prop><d:displayname/></d:prop></d:propfind>', allow_private=bool(instance.get("local_network", True)))
    names = []
    try:
        root = ET.fromstring(text)
        for elem in root.iter():
            if elem.tag.endswith("displayname") and elem.text:
                names.append(elem.text)
    except ET.ParseError:
        pass
    return names[:200]


def weather(latitude: float, longitude: float) -> dict:
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise HubError("Invalid coordinates.")
    query = urllib.parse.urlencode({
        "latitude": latitude, "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "forecast_days": 5, "timezone": "auto",
    })
    return http_json("GET", "https://api.open-meteo.com/v1/forecast?" + query, allow_private=False)


def rss(url: str) -> list[dict]:
    text = http_text("GET", url, allow_private=False)
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise HubError("That URL did not return valid RSS/Atom XML.") from exc
    items = []
    for elem in root.iter():
        if elem.tag.endswith("item") or elem.tag.endswith("entry"):
            title = link = summary = ""
            for child in elem:
                tag = child.tag.rsplit("}", 1)[-1]
                if tag == "title":
                    title = child.text or ""
                elif tag == "link":
                    link = child.text or child.attrib.get("href", "")
                elif tag in {"description", "summary"}:
                    summary = re.sub("<[^>]+>", " ", child.text or "")[:500]
            if title:
                items.append({"title": title[:240], "link": link[:500], "summary": summary.strip()})
        if len(items) >= 30:
            break
    return items


def _mcp_rpc(instance: dict, method: str, params: dict) -> dict:
    token = _env(instance, "token") or _env(instance, "api_key")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    data = http_json("POST", _base(instance), headers=headers, body=body, allow_private=bool(instance.get("local_network", True)))
    if isinstance(data, dict) and data.get("error"):
        raise HubError("MCP server error: " + str(redact(data["error"]))[:500])
    return data.get("result", data) if isinstance(data, dict) else {"result": data}


def mcp_tools(instance: dict) -> list[dict]:
    result = _mcp_rpc(instance, "tools/list", {})
    tools = result.get("tools", []) if isinstance(result, dict) else []
    return [{"name": t.get("name"), "description": str(t.get("description", ""))[:500]} for t in tools if isinstance(t, dict)][:200]


def mcp_call(instance: dict, tool: str, arguments: dict) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", tool or ""):
        raise HubError("Invalid MCP tool name.")
    if not isinstance(arguments, dict):
        raise HubError("MCP arguments must be an object.")
    return _mcp_rpc(instance, "tools/call", {"name": tool, "arguments": arguments})


def home_summary(instance: dict) -> dict:
    """Group Home Assistant entities and surface safety-relevant states. Read-only."""
    entities = home_entities(instance)
    by_domain: dict[str, list[dict]] = {}
    for entity in entities:
        by_domain.setdefault(entity.get("domain") or "other", []).append(entity)
    alerts = []
    for entity in entities:
        domain, state = entity.get("domain"), str(entity.get("state") or "").lower()
        if domain == "alarm_control_panel" and state in {"triggered", "arming", "pending"}:
            alerts.append({"level": "critical" if state == "triggered" else "warning", "entity_id": entity["entity_id"], "message": f"Alarm {entity['name']} is {state}."})
        elif domain == "lock" and state == "unlocked":
            alerts.append({"level": "warning", "entity_id": entity["entity_id"], "message": f"Lock {entity['name']} is unlocked."})
        elif domain == "cover" and state == "open":
            alerts.append({"level": "info", "entity_id": entity["entity_id"], "message": f"Cover {entity['name']} is open."})
        elif domain in {"binary_sensor", "sensor"} and entity.get("device_class") in {"smoke", "gas", "carbon_monoxide", "moisture"} and state == "on":
            alerts.append({"level": "critical", "entity_id": entity["entity_id"], "message": f"{entity['name']} reports {entity.get('device_class')}."})
        battery = entity.get("battery_level")
        if isinstance(battery, (int, float)) and battery <= 20:
            alerts.append({"level": "info", "entity_id": entity["entity_id"], "message": f"{entity['name']} battery is {battery:g}%."})
    order = {"critical": 0, "warning": 1, "info": 2}
    alerts.sort(key=lambda a: order.get(a["level"], 3))
    return {
        "total": len(entities),
        "domains": {domain: {"count": len(items), "on": sum(1 for i in items if str(i.get("state")).lower() in {"on", "open", "unlocked", "playing", "home"}), "entities": items[:60]} for domain, items in sorted(by_domain.items())},
        "alerts": alerts[:50],
        "note": "Read-only summary. Arm/disarm, lock/unlock and cover actions still require exact approval; high-risk actions require typed confirmation.",
    }
