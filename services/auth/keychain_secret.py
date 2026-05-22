"""JWT signing secret — never stored in SQLite or .env files committed to disk."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

_SECRET_CACHE: str | None = None


def _luminara_home() -> Path:
    raw = os.environ.get("LUMINARA_HOME") or os.environ.get("HERMES_HOME")
    if raw:
        return Path(raw)
    return Path.home() / ".luminara"


def get_jwt_secret() -> str:
    """
    Resolution order:
    1. LUMINARA_JWT_SECRET (set by Electron main from OS-safe storage)
    2. ~/.luminara/auth/jwt_secret (plaintext local file, dev fallback)
    3. Generate and persist a dev-only secret
    """
    global _SECRET_CACHE
    if _SECRET_CACHE:
        return _SECRET_CACHE

    env = os.environ.get("LUMINARA_JWT_SECRET", "").strip()
    if env:
        _SECRET_CACHE = env
        return env

    path = _luminara_home() / "auth" / "jwt_secret"
    if path.is_file():
        _SECRET_CACHE = path.read_text(encoding="utf-8").strip()
        return _SECRET_CACHE

    path.parent.mkdir(parents=True, exist_ok=True)
    generated = secrets.token_urlsafe(48)
    path.write_text(generated, encoding="utf-8")
    try:
        import stat

        path.chmod(stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass
    _SECRET_CACHE = generated
    return generated
