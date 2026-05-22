"""Ghost CMS MCP server configuration for OpenCore / Hermes."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict

GHOST_MCP_SERVER_NAME = "ghost-cms"
GHOST_MCP_NPM_PACKAGE = "@antoinefamibelle/ghost-mcp"
GHOST_MCP_REPO = "https://github.com/antoinefamibelle/ghost-mcp-flamby"

# Stdio transport (official package — 47 tools). Maps OpenCore .env → Ghost MCP env.
GHOST_MCP_STDIO_CONFIG: Dict[str, Any] = {
    "command": "npx",
    "args": ["-y", GHOST_MCP_NPM_PACKAGE],
    "env": {
        "GHOST_API_URL": "${GHOST_URL}",
        "GHOST_ADMIN_API_KEY": "${GHOST_ADMIN_API_KEY}",
        "GHOST_API_VERSION": "v5.0",
    },
    "timeout": 120,
    "connect_timeout": 60,
    "supports_parallel_tool_calls": True,
}


def ghost_mcp_stdio_config(*, enabled: bool = True) -> Dict[str, Any]:
    """Return config fragment for ``mcp_servers.ghost-cms``."""
    cfg = deepcopy(GHOST_MCP_STDIO_CONFIG)
    if not enabled:
        cfg["enabled"] = False
    return cfg


def ensure_ghost_mcp_server(*, force: bool = False) -> Dict[str, Any]:
    """
    Merge ``ghost-cms`` into ``~/.luminara/config.yaml`` (or active HERMES_HOME).

    Idempotent unless ``force=True``.
    """
    from hermes_cli.config import load_config, save_config

    config = load_config()
    servers = config.setdefault("mcp_servers", {})
    if GHOST_MCP_SERVER_NAME in servers and not force:
        return {
            "action": "skipped",
            "server": GHOST_MCP_SERVER_NAME,
            "config": servers[GHOST_MCP_SERVER_NAME],
        }
    servers[GHOST_MCP_SERVER_NAME] = ghost_mcp_stdio_config()
    save_config(config)
    return {
        "action": "created" if force or True else "updated",
        "server": GHOST_MCP_SERVER_NAME,
        "config": servers[GHOST_MCP_SERVER_NAME],
        "test_command": f"hermes mcp test {GHOST_MCP_SERVER_NAME}",
    }


def ghost_mcp_self_host_config(
    *,
    node_path: str = "node",
    index_js: str = "/opt/ghost-mcp-flamby/dist/index.js",
) -> Dict[str, Any]:
    """Config for a cloned ghost-mcp-flamby repo on the VPS."""
    return {
        "command": node_path,
        "args": [index_js],
        "env": {
            "GHOST_API_URL": "${GHOST_URL}",
            "GHOST_ADMIN_API_KEY": "${GHOST_ADMIN_API_KEY}",
            "GHOST_API_VERSION": "v5.0",
        },
        "timeout": 120,
        "connect_timeout": 60,
        "supports_parallel_tool_calls": True,
    }
