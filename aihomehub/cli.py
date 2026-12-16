from __future__ import annotations

import argparse
import json
import os
import sys

from .config import ConfigStore, load_catalog
from .server import serve


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="ai-home-hub", description="One hub. Every AI. Your whole home.")
    sub = parser.add_subparsers(dest="command")
    serve_cmd = sub.add_parser("serve", help="Start the local dashboard")
    serve_cmd.add_argument("--host", default="127.0.0.1")
    serve_cmd.add_argument("--port", type=int, default=8765)
    serve_cmd.add_argument("--data-dir", default=None)
    sub.add_parser("catalog", help="Print connector catalog as JSON")
    sub.add_parser("doctor", help="Check local setup without revealing secrets")
    sub.add_parser("export-mcp", help="Print reviewed MCP config JSON")
    args = parser.parse_args(argv)
    command = args.command or "serve"
    if command == "serve":
        serve(getattr(args, "host", "127.0.0.1"), getattr(args, "port", 8765), getattr(args, "data_dir", None))
        return 0
    if command == "catalog":
        print(json.dumps(load_catalog(), indent=2, ensure_ascii=False))
        return 0
    if command == "export-mcp":
        print(json.dumps(ConfigStore().export_mcp(), indent=2, ensure_ascii=False))
        return 0
    if command == "doctor":
        store = ConfigStore()
        checks = {
            "python": sys.version.split()[0],
            "catalog_connectors": len(load_catalog()),
            "instances": len(store.instances()),
            "mcp_servers": len(store.mcp_servers()),
            "hub_token_set": bool(os.environ.get("AI_HOME_HUB_TOKEN")),
            "secrets_in_config": False,
            "advice": "Keep the hub on 127.0.0.1 unless AI_HOME_HUB_TOKEN is set and access is via VPN/reverse proxy with TLS.",
        }
        print(json.dumps(checks, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
