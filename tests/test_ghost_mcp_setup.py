"""Ghost MCP configuration helpers."""

from __future__ import annotations

import yaml

from services.ghost_cms.mcp_setup import (
    GHOST_MCP_SERVER_NAME,
    ensure_ghost_mcp_server,
    ghost_mcp_stdio_config,
)


def test_stdio_config_maps_env():
    cfg = ghost_mcp_stdio_config()
    assert cfg["command"] == "npx"
    assert "@antoinefamibelle/ghost-mcp" in cfg["args"][1]
    assert cfg["env"]["GHOST_API_URL"] == "${GHOST_URL}"
    assert cfg["supports_parallel_tool_calls"] is True


def test_ensure_ghost_mcp_server(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    cfg_path = home / "config.yaml"
    cfg_path.write_text("mcp_servers: {}\n", encoding="utf-8")
    monkeypatch.setenv("HERMES_HOME", str(home))

    out = ensure_ghost_mcp_server()
    assert out["server"] == GHOST_MCP_SERVER_NAME
    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    assert GHOST_MCP_SERVER_NAME in raw["mcp_servers"]
    out2 = ensure_ghost_mcp_server()
    assert out2["action"] == "skipped"
