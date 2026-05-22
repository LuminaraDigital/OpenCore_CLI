#!/usr/bin/env python3
"""Trigger Luminara weekly intelligence via the desktop FastAPI backend."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_URL = "http://127.0.0.1:8742/intelligence/run-weekly"


def main() -> int:
    base = os.environ.get("LUMINARA_API_URL", "http://127.0.0.1:8742").rstrip("/")
    profile_id = os.environ.get("LUMINARA_PROFILE_ID", "").strip()
    url = f"{base}/intelligence/run-weekly"
    if profile_id:
        url = f"{url}?profile_id={profile_id}"

    req = urllib.request.Request(url, method="POST", data=b"")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            body = resp.read().decode("utf-8")
            print(body)
            return 0
    except urllib.error.HTTPError as exc:
        err = exc.read().decode("utf-8", errors="replace")
        print(json.dumps({"error": err, "status": exc.code}), file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(json.dumps({"error": str(exc.reason)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
