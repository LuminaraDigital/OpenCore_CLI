#!/usr/bin/env python3
"""Register ghost-cms MCP server in ~/.luminara/config.yaml."""

from __future__ import annotations

import json
import sys

from services.ghost_cms.mcp_setup import ensure_ghost_mcp_server


def main() -> int:
    force = "--force" in sys.argv
    try:
        result = ensure_ghost_mcp_server(force=force)
        print(json.dumps(result, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"success": False, "error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
