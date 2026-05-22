#!/usr/bin/env python3
"""Gate Ghost posts as paid (members-only). Default: first 5 public published posts."""

from __future__ import annotations

import argparse
import json
import sys

from services.ghost_cms.gate_posts import gate_posts_batch


def main() -> int:
    parser = argparse.ArgumentParser(description="Gate Ghost CMS posts as paid content")
    parser.add_argument(
        "--limit",
        type=int,
        default=5,
        help="Max posts to gate when auto-selecting (default 5)",
    )
    parser.add_argument(
        "--post-id",
        action="append",
        default=[],
        help="Post UUID (repeatable)",
    )
    parser.add_argument(
        "--slug",
        action="append",
        default=[],
        help="Post slug (repeatable)",
    )
    parser.add_argument(
        "--visibility",
        default="public",
        help="Only auto-select posts with this visibility (default public)",
    )
    args = parser.parse_args()

    try:
        result = gate_posts_batch(
            post_ids=args.post_id or None,
            slugs=args.slug or None,
            limit=args.limit,
            visibility_filter=args.visibility,
        )
        print(json.dumps(result, indent=2))
        return 0 if result.get("success") else 1
    except Exception as exc:
        print(json.dumps({"success": False, "error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
