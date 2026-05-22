"""Apply QDRANT_* lines from a local secrets file into ~/.luminara/.env (never commit that file)."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "backend"))

from app.env_loader import upsert_env_var  # noqa: E402

ALLOWED = frozenset({"QDRANT_URL", "QDRANT_API_KEY", "QDRANT_CLUSTER_ID"})


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python scripts/apply_qdrant_env.py <path-to-local-secrets-file>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"File not found: {path}", file=sys.stderr)
        return 2
    applied = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, val = stripped.partition("=")
        key, val = key.strip(), val.strip()
        if key not in ALLOWED or not val:
            continue
        upsert_env_var(key, val)
        applied += 1
    print(f"Updated {applied} Qdrant key(s) in ~/.luminara/.env")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
