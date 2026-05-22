"""Enable native CMS in ~/.luminara/.env (no Ghost VPS). Comments out GHOST_* keys."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "backend"))

from app.config import get_luminara_home  # noqa: E402
from app.env_loader import upsert_env_var  # noqa: E402

GHOST_KEYS = frozenset(
    {
        "GHOST_URL",
        "GHOST_ADMIN_API_KEY",
        "GHOST_CONTENT_API_KEY",
    }
)


def _comment_ghost_lines(env_file: Path) -> int:
    if not env_file.is_file():
        return 0
    lines = env_file.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    changed = 0
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            out.append(line)
            continue
        key, _, _ = stripped.partition("=")
        if key.strip() in GHOST_KEYS:
            if not stripped.startswith("#"):
                out.append(f"# {line}")
                changed += 1
            else:
                out.append(line)
            continue
        out.append(line)
    if changed:
        env_file.write_text("\n".join(out) + "\n", encoding="utf-8")
    return changed


def main() -> int:
    upsert_env_var("LUMINARA_CMS_MODE", "native")
    env_file = get_luminara_home() / ".env"
    commented = _comment_ghost_lines(env_file)
    print(f"Set LUMINARA_CMS_MODE=native in {env_file}")
    if commented:
        print(f"Commented {commented} Ghost key(s) — native CMS active without VPS")
    else:
        print("No active GHOST_URL/GHOST_* lines to comment (already unset or commented)")
    print("Restart backend/gateway so agents pick up the change.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
