#!/usr/bin/env python3
"""Create Luminara Insider + Agency Partner tiers (requires Ghost + Stripe)."""

from __future__ import annotations

import json
import sys

from services.ghost_cms.tiers import ensure_luminara_tiers


def main() -> int:
    try:
        result = ensure_luminara_tiers(currency="aud")
        print(json.dumps(result, indent=2))
        return 0 if not result.get("errors") else 1
    except Exception as exc:
        print(json.dumps({"success": False, "error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
