"""Ghost.build integration — optional Postgres forks for Luminara (SQLite unchanged by default)."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.config import get_settings
from services.ghost_build.cli import GhostCli, GhostCliError
from services.ghost_build.registry import GhostRegistry, load_registry, save_registry


def _using_postgres(database_url: str) -> bool:
    u = (database_url or "").lower()
    return u.startswith("postgresql") or u.startswith("postgres://")


class GhostService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.home = self.settings.home
        self.cli = GhostCli()
        self.registry = load_registry(self.home)

    def status(self) -> Dict[str, Any]:
        """Probe CLI, auth, registry, and current Luminara DB backend."""
        diag = self.cli.diagnostics()
        installed = self.cli.available()
        version: Dict[str, Any] = {}
        databases: List[Dict[str, Any]] = []
        auth_ok = False
        err: Optional[str] = None
        hints = diag.get("install_hints") or {}

        if installed:
            try:
                version = self.cli.version()
            except GhostCliError as exc:
                err = str(exc)
            try:
                databases = self.cli.list_databases()
                auth_ok = True
            except GhostCliError as exc:
                err = str(exc)
        elif diag.get("ghost_cms_conflict_path"):
            err = (
                f"PATH `ghost` is Ghost CMS (ghost-cli) at {diag['ghost_cms_conflict_path']}. "
                f"{hints.get('conflict_note', 'Install ghost.build or set GHOST_CLI.')}"
            )

        db_url = self.settings.database_url
        return {
            "ghost_cli_installed": installed,
            "ghost_cli_path": self.cli.binary,
            "ghost_cli_kind": "ghost.build" if installed else (
                "ghost-cms-conflict" if diag.get("ghost_cms_conflict_path") else "missing"
            ),
            "ghost_cms_conflict_path": diag.get("ghost_cms_conflict_path"),
            "ghost_version": version,
            "authenticated": auth_ok,
            "error": err,
            "install_hint": hints.get("primary", "curl -fsSL https://install.ghost.build | sh"),
            "install_hint_windows": hints.get("primary"),
            "install_hint_env": hints.get("env_override"),
            "login_hint": "ghost login",
            "registry": self.registry.to_dict(),
            "luminara_database_backend": "postgres" if _using_postgres(db_url) else "sqlite",
            "luminara_database_url_masked": GhostCli.mask_url(db_url)
            if _using_postgres(db_url)
            else db_url,
            "main_database_registered": self.registry.main_database,
            "docs_url": "https://ghost.build/docs/",
        }

    def list_databases(self) -> Dict[str, Any]:
        return {"databases": self.cli.list_databases(), "registry": self.registry.to_dict()}

    def ensure_main(self, name: Optional[str] = None) -> Dict[str, Any]:
        """Create + register main Luminara Ghost DB if missing."""
        main = (name or self.registry.main_database or "luminara-main").strip()
        existing = {str(d.get("name") or d.get("id") or "") for d in self.cli.list_databases()}
        created = False
        if main not in existing and main.lower() not in {x.lower() for x in existing}:
            self.cli.create(main, wait=True)
            created = True
        self.registry.main_database = main
        save_registry(self.home, self.registry)
        url = self.cli.connect_url(main)
        sqlalchemy_url = GhostCli.sqlalchemy_url(url)
        return {
            "main_database": main,
            "created": created,
            "connection_url_masked": GhostCli.mask_url(sqlalchemy_url),
            "env_line": f"LUMINARA_DATABASE_URL={sqlalchemy_url}",
            "next_steps": [
                "Add the env line to ~/.luminara/.env (optional — SQLite still works without this)",
                "pip install psycopg2-binary  # if not already installed",
                "Restart the Luminara backend",
            ],
        }

    def fork_snapshot(
        self,
        *,
        source: Optional[str] = None,
        name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Fork main (or named source) for safe experiments / PR previews."""
        src = (source or self.registry.main_database or "luminara-main").strip()
        if not name:
            ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
            name = f"luminara-fork-{ts}"
        result = self.cli.fork(src, name=name, wait=True)
        self.registry.record_fork(name, src)
        save_registry(self.home, self.registry)
        url = self.cli.connect_url(name)
        sqlalchemy_url = GhostCli.sqlalchemy_url(url)
        return {
            "source": src,
            "fork_name": name,
            "ghost_result": result,
            "connection_url_masked": GhostCli.mask_url(sqlalchemy_url),
            "env_line": f"LUMINARA_DATABASE_URL={sqlalchemy_url}",
            "hint": "Point a preview backend at this URL; drop the fork when done.",
        }

    def connect(self, name: str, *, read_only: bool = False) -> Dict[str, Any]:
        url = self.cli.connect_url(name, read_only=read_only)
        sqlalchemy_url = GhostCli.sqlalchemy_url(url)
        return {
            "name": name,
            "connection_url": sqlalchemy_url,
            "connection_url_masked": GhostCli.mask_url(sqlalchemy_url),
            "read_only": read_only,
            "env_line": f"LUMINARA_DATABASE_URL={sqlalchemy_url}",
        }

    def delete_database(self, name: str) -> Dict[str, Any]:
        if name == self.registry.main_database:
            raise ValueError(
                f"Refusing to delete registered main database '{name}'. "
                "Change main_database in ghost_registry.json first."
            )
        self.cli.delete(name, confirm=True)
        self.registry.forks = [f for f in self.registry.forks if f.name != name]
        if self.registry.last_fork == name:
            self.registry.last_fork = None
        save_registry(self.home, self.registry)
        return {"deleted": name}

    def apply_env_preview(self, name: str) -> Dict[str, Any]:
        """Write a suggested env snippet file — does not modify .env automatically."""
        info = self.connect(name)
        snippet_path = self.home / "ghost_connection.env.snippet"
        snippet_path.write_text(
            "# Generated by Luminara Ghost integration — merge into ~/.luminara/.env if desired\n"
            f"{info['env_line']}\n",
            encoding="utf-8",
        )
        return {
            "snippet_path": str(snippet_path),
            "env_line": info["env_line"],
            "connection_url_masked": info["connection_url_masked"],
            "note": "Restart backend after merging into .env",
        }

    def promote_fork_hint(self, fork_name: str) -> Dict[str, Any]:
        """Instructions only — no automatic promotion."""
        return {
            "fork_name": fork_name,
            "steps": [
                f"ghost connect {fork_name}",
                "Copy LUMINARA_DATABASE_URL into ~/.luminara/.env",
                "Restart backend",
                f"When satisfied, optionally delete old forks via POST /ghost/delete",
            ],
        }

    def mcp_config_snippet(self) -> Dict[str, Any]:
        try:
            from services.ghost_cms.mcp_setup import (
                GHOST_MCP_NPM_PACKAGE,
                GHOST_MCP_REPO,
                GHOST_MCP_SERVER_NAME,
                ghost_mcp_stdio_config,
            )

            cms_mcp = ghost_mcp_stdio_config()
        except ImportError:
            cms_mcp = {}
            GHOST_MCP_SERVER_NAME = "ghost-cms"
            GHOST_MCP_NPM_PACKAGE = "@antoinefamibelle/ghost-mcp"
            GHOST_MCP_REPO = "https://github.com/antoinefamibelle/ghost-mcp-flamby"
        return {
            "ghost_cms_mcp": {
                "server_name": GHOST_MCP_SERVER_NAME,
                "package": GHOST_MCP_NPM_PACKAGE,
                "repo": GHOST_MCP_REPO,
                "config": cms_mcp,
                "setup_cli": f"hermes mcp add {GHOST_MCP_SERVER_NAME} --preset ghost-cms",
                "docs": "docs/GHOST_MCP.md",
            },
            "ghost_build_mcp": {
                "command": "ghost",
                "args": ["mcp"],
                "hint": "Timescale ghost.build CLI MCP (Postgres) — not Ghost CMS.",
            },
        }

    def health_enrichment(self) -> Dict[str, Any]:
        """Small block for /diagnostics/health-check — never fails the request."""
        try:
            s = self.status()
            return {
                "ghost_available": s.get("ghost_cli_installed"),
                "ghost_authenticated": s.get("authenticated"),
                "luminara_db_backend": s.get("luminara_database_backend"),
            }
        except Exception as exc:
            return {"ghost_available": False, "ghost_error": str(exc)}
