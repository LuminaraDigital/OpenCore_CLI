#!/usr/bin/env python3
"""Cron: weekly Ghost MRR + churn summary → Telegram + MEMORY.md."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request


def main() -> int:
    base = os.environ.get("LUMINARA_API_URL", "http://127.0.0.1:8742").rstrip("/")
    send = os.environ.get("GHOST_REVENUE_SEND_TELEGRAM", "1").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    url = f"{base}/ghost-monetisation/weekly-report"
    body = json.dumps({"send_telegram": send, "write_memory": True}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            print(resp.read().decode("utf-8"))
            return 0
    except urllib.error.HTTPError as exc:
        print(exc.read().decode("utf-8", errors="replace"), file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(str(exc.reason), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
