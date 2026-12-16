from __future__ import annotations

import secrets
import socket
import ssl

from .security import HubError, validate_mqtt_url


def _enc_len(n: int) -> bytes:
    out = bytearray()
    while True:
        digit = n % 128
        n //= 128
        if n:
            digit |= 0x80
        out.append(digit)
        if not n:
            return bytes(out)


def _enc_str(value: str) -> bytes:
    raw = value.encode("utf-8")
    if len(raw) > 65535:
        raise HubError("MQTT string is too long.")
    return len(raw).to_bytes(2, "big") + raw


def build_connect(client_id: str, username: str = "", password: str = "", keepalive: int = 30) -> bytes:
    flags = 0x02  # clean session
    payload = _enc_str(client_id)
    if username:
        flags |= 0x80
        payload += _enc_str(username)
        if password:
            flags |= 0x40
            payload += _enc_str(password)
    variable = _enc_str("MQTT") + bytes([4, flags]) + int(keepalive).to_bytes(2, "big")
    body = variable + payload
    return b"\x10" + _enc_len(len(body)) + body


def build_publish(topic: str, payload: str | bytes, *, retain: bool = False) -> bytes:
    if not topic or "+" in topic or "#" in topic or len(topic) > 512:
        raise HubError("MQTT publish topic must be concrete, without + or # wildcards.")
    raw = payload.encode("utf-8") if isinstance(payload, str) else bytes(payload)
    if len(raw) > 256_000:
        raise HubError("MQTT payload is too large.")
    body = _enc_str(topic) + raw
    return bytes([0x31 if retain else 0x30]) + _enc_len(len(body)) + body


def _read_packet(sock: socket.socket) -> bytes:
    first = sock.recv(1)
    if not first:
        raise HubError("MQTT broker closed the connection.")
    multiplier = 1
    remaining = 0
    while True:
        digit = sock.recv(1)
        if not digit:
            raise HubError("MQTT broker closed the connection.")
        remaining += (digit[0] & 127) * multiplier
        if not digit[0] & 128:
            break
        multiplier *= 128
        if multiplier > 128 ** 3:
            raise HubError("Invalid MQTT packet length.")
    data = b""
    while len(data) < remaining:
        chunk = sock.recv(min(4096, remaining - len(data)))
        if not chunk:
            raise HubError("MQTT broker closed the connection.")
        data += chunk
    return first + data


def publish(url: str, topic: str, payload: str, *, username: str = "", password: str = "", retain: bool = False, allow_private: bool = True, timeout: float = 8) -> dict:
    host, port, use_tls = validate_mqtt_url(url, allow_private=allow_private)
    client_id = "ai-home-hub-" + secrets.token_hex(4)
    raw_sock = socket.create_connection((host, port), timeout=timeout)
    sock = ssl.create_default_context().wrap_socket(raw_sock, server_hostname=host) if use_tls else raw_sock
    try:
        sock.settimeout(timeout)
        sock.sendall(build_connect(client_id, username, password))
        connack = _read_packet(sock)
        if len(connack) < 4 or connack[0] >> 4 != 2 or connack[3] != 0:
            raise HubError("MQTT broker refused the connection. Check broker user/password and ACLs.")
        sock.sendall(build_publish(topic, payload, retain=retain))
        sock.sendall(b"\xe0\x00")
    finally:
        try:
            sock.close()
        except OSError:
            pass
    return {"published": True, "topic": topic, "bytes": len(payload.encode("utf-8")), "qos": 0, "retain": retain}
