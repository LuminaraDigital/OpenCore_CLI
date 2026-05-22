"""Luminara Desktop backend configuration."""

from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

# Repo root (OpenCore_CLI) for shared services / Business DNA
REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Bootstrap business_dna_schema from packages/business-dna-schema
_bds_dir = REPO_ROOT / "packages" / "business-dna-schema"
if _bds_dir.is_dir() and "business_dna_schema" not in sys.modules:
    import importlib.util

    _spec = importlib.util.spec_from_file_location(
        "business_dna_schema",
        _bds_dir / "__init__.py",
        submodule_search_locations=[str(_bds_dir)],
    )
    if _spec and _spec.loader:
        _mod = importlib.util.module_from_spec(_spec)
        sys.modules["business_dna_schema"] = _mod
        _spec.loader.exec_module(_mod)

APP_VERSION = "1.0.0"
API_HOST = "127.0.0.1"
API_PORT = int(os.environ.get("LUMINARA_BACKEND_PORT", "8742"))

# CORS: localhost / 127.0.0.1 only (any port) + explicit Vite dev ports
CORS_ORIGIN_REGEX = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"
CORS_ALLOW_ORIGINS = (
    "http://127.0.0.1:5173",
    "http://localhost:5173",
)


def get_luminara_home() -> Path:
    for key in ("LUMINARA_HOME", "OPENCORE_HOME", "HERMES_HOME"):
        raw = os.environ.get(key)
        if raw:
            return Path(raw).expanduser().resolve()
    return Path.home() / ".luminara"


def get_database_path(home: Path | None = None) -> Path:
    root = home or get_luminara_home()
    db_dir = root / "desktop"
    db_dir.mkdir(parents=True, exist_ok=True)
    return db_dir / "luminara.db"


@lru_cache
def get_settings() -> "Settings":
    return Settings()


def reload_settings() -> "Settings":
    """Clear cached settings after ~/.luminara/.env changes."""
    get_settings.cache_clear()
    return get_settings()


class Settings:
    def __init__(self) -> None:
        self.home = get_luminara_home()
        self.database_url = os.environ.get(
            "LUMINARA_DATABASE_URL",
            f"sqlite:///{get_database_path(self.home).as_posix()}",
        )
        try:
            from services.ollama_endpoint import get_configured_ollama_base

            self.ollama_base_url = get_configured_ollama_base()
        except Exception:
            self.ollama_base_url = os.environ.get(
                "OLLAMA_HOST", "http://127.0.0.1:11434"
            ).rstrip("/")
        self.qdrant_url = os.environ.get(
            "QDRANT_URL", "http://127.0.0.1:6333"
        ).rstrip("/")
        self.qdrant_api_key = os.environ.get("QDRANT_API_KEY", "").strip()
        self.qdrant_cluster_id = os.environ.get("QDRANT_CLUSTER_ID", "").strip()
        self.hermes_profile = os.environ.get("LUMINARA_PROFILE", "default")
        self.logs_dir = self.home / "logs"
        self.logs_dir.mkdir(parents=True, exist_ok=True)
