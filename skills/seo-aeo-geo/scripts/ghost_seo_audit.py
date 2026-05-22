#!/usr/bin/env python3
"""Run Ghost CMS SEO audit (JSON to stdout)."""

from __future__ import annotations

import json
import sys

from services.ghost_cms.seo_feed import run_ghost_seo_audit


def main() -> int:
    try:
        report = run_ghost_seo_audit()
        print(json.dumps(report, indent=2, default=str))
        return 0
    except Exception as exc:
        print(json.dumps({"success": False, "error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
