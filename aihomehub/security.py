from __future__ import annotations

import ipaddress
import os
import re
import socket
from urllib.parse import urlparse

ENV_NAME = re.compile(r"^[A-Z][A-Z0-9_]{1,80}$")
SECRET_PATTERNS = [
    re.compile(r"(?i)(authorization|api[_-]?key|token|password|secret)\s*[:=]\s*[^\s,;]+"),
    re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{16,}"),
]
METADATA_HOSTS = {"metadata.google.internal", "metadata", "instance-data"}
METADATA_IPS = {ipaddress.ip_address("169.254.169.254"), ipaddress.ip_address("fd00:ec2::254")}


class HubError(ValueError):
    """A safe, user-facing hub error."""


def validate_env_name(name: str) -> str:
    name = str(name or "").strip()
    if not ENV_NAME.fullmatch(name):
        raise HubError("Secret references must be environment variable names like HA_TOKEN.")
    return name


def secret_from_env(name: str | None, *, required: bool = False) -> str:
    if not name:
        if required:
            raise HubError("This connector needs a secret environment variable name.")
        return ""
    validate_env_name(name)
    value = os.environ.get(name, "")
    if required and not value:
        raise HubError(f"Environment variable {name} is not set on the hub machine.")
    return value


def redact(value):
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if k == "env" and isinstance(v, dict):
                # Config stores environment variable names, never values.
                out[k] = {ek: (ev if isinstance(ev, str) and ENV_NAME.fullmatch(ev) else "[redacted]") for ek, ev in v.items()}
            elif re.search(r"(?i)token|secret|password|api[_-]?key|authorization", str(k)):
                out[k] = "[redacted]"
            else:
                out[k] = redact(v)
        return out
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, str):
        out = value
        for pattern in SECRET_PATTERNS:
            out = pattern.sub(lambda m: (m.group(1) + "=[redacted]") if m.lastindex else "[redacted]", out)
        return out
    return value


def _host_ips(host: str):
    try:
        return {ipaddress.ip_address(host)}
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        return set()
    ips = set()
    for info in infos:
        try:
            ips.add(ipaddress.ip_address(info[4][0]))
        except ValueError:
            continue
    return ips


def validate_url(url: str, *, allow_private: bool = False, schemes=("http", "https")) -> str:
    url = str(url or "").strip()
    parsed = urlparse(url)
    if parsed.scheme not in schemes or not parsed.hostname:
        raise HubError("URL must be a valid http(s) URL.")
    if parsed.username or parsed.password:
        raise HubError("Never put usernames, passwords or tokens inside a URL.")
    host = parsed.hostname.lower().rstrip(".")
    if host in METADATA_HOSTS:
        raise HubError("Cloud metadata endpoints are blocked.")
    ips = _host_ips(host)
    if ips & METADATA_IPS:
        raise HubError("Cloud metadata endpoints are blocked.")
    if not allow_private:
        for ip in ips:
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
                raise HubError("Private/local URLs require this connector to be marked as a local-network connector.")
    return url.rstrip("/")


def validate_mqtt_url(url: str, *, allow_private: bool = True) -> tuple[str, int, bool]:
    parsed = urlparse(str(url or "").strip())
    if parsed.scheme not in {"mqtt", "mqtts"} or not parsed.hostname:
        raise HubError("MQTT URL must look like mqtt://host:1883 or mqtts://host:8883.")
    if parsed.username or parsed.password:
        raise HubError("Never put MQTT credentials inside the URL; use environment variables.")
    host = parsed.hostname.lower().rstrip(".")
    if host in METADATA_HOSTS:
        raise HubError("Cloud metadata endpoints are blocked.")
    ips = _host_ips(host)
    if ips & METADATA_IPS:
        raise HubError("Cloud metadata endpoints are blocked.")
    if not allow_private and any(ip.is_private or ip.is_loopback or ip.is_link_local for ip in ips):
        raise HubError("Private MQTT brokers require local-network permission.")
    return parsed.hostname, parsed.port or (8883 if parsed.scheme == "mqtts" else 1883), parsed.scheme == "mqtts"
