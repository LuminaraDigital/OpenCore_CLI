"""Load ~/.luminara/.env into os.environ for the desktop backend."""

from __future__ import annotations

import os
from pathlib import Path

from app.config import get_luminara_home

_LOADED = False


def load_home_env(*, override: bool = False) -> int:
    """Parse LUMINARA_HOME/.env. Returns number of keys applied."""
    global _LOADED
    home = get_luminara_home()
    env_file = home / ".env"
    if not env_file.is_file():
        return 0

    count = 0
    for line in env_file.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" not in stripped:
            continue
        key, _, raw = stripped.partition("=")
        key = key.strip()
        if not key:
            continue
        val = raw.strip()
        if (val.startswith('"') and val.endswith('"')) or (
            val.startswith("'") and val.endswith("'")
        ):
            val = val[1:-1]
        if not override and key in os.environ and os.environ[key]:
            continue
        if val:
            os.environ[key] = val
            count += 1

    try:
        from services.lead_gen.gmail_imap import apply_gmail_app_password_env

        apply_gmail_app_password_env()
    except Exception:
        pass

    _LOADED = True
    return count


def upsert_env_var(key: str, value: str) -> None:
    """Set or replace one key in ~/.luminara/.env (creates file if missing)."""
    home = get_luminara_home()
    env_file = home / ".env"
    home.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    if env_file.is_file():
        lines = env_file.read_text(encoding="utf-8").splitlines()
    key = key.strip()
    val = value.strip()
    out: list[str] = []
    replaced = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#") or "=" not in stripped:
            out.append(line)
            continue
        k, _, _ = stripped.partition("=")
        if k.strip() == key:
            out.append(f"{key}={val}")
            replaced = True
        else:
            out.append(line)
    if not replaced:
        if out and out[-1].strip():
            out.append("")
        out.append(f"{key}={val}")
    env_file.write_text("\n".join(out) + "\n", encoding="utf-8")
    if val:
        os.environ[key] = val


def google_oauth_configured() -> bool:
    load_home_env()
    cid = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "").strip()
    secret = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()
    return bool(cid and secret and cid != "CONFIGURE_GOOGLE_OAUTH_CLIENT_ID")
