#!/usr/bin/env python3
"""Cron script: unified outreach tick (follow-ups + window + blacklist stats)."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request


def main() -> int:
    base = os.environ.get("LUMINARA_API_URL", "http://127.0.0.1:8742").rstrip("/")
    profile_id = os.environ.get("LUMINARA_PROFILE_ID", os.environ.get("LUMINARA_PROFILE", "default"))
    url = f"{base}/leads/outreach/tick"
    payload = json.dumps({"profile_id": profile_id}).encode("utf-8")
    req = urllib.request.Request(
        url, method="POST", data=payload, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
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
