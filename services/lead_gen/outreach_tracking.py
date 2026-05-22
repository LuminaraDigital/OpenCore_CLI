"""Open pixel + click redirect tracking (openoutreach-style, Luminara-native)."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
from typing import Any, Dict, Optional, Tuple
from urllib.parse import quote, urlencode

_LINK_RE = re.compile(r'href="(https?://[^"]+)"', re.I)


def tracking_base_url() -> Optional[str]:
    return (os.environ.get("LUMINARA_TRACKING_BASE_URL") or "").strip().rstrip("/") or None


def make_token(
    *,
    lead_id: str,
    profile_id: str,
    step_index: int = 1,
    approval_id: Optional[str] = None,
) -> str:
    payload = {
        "l": lead_id,
        "p": profile_id,
        "s": step_index,
        "a": approval_id,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    sig = hashlib.sha256(
        (os.environ.get("LUMINARA_TRACKING_SECRET", "luminara-dev") + raw.decode()).encode()
    ).hexdigest()[:12]
    blob = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    return f"{blob}.{sig}"


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        part, sig = token.rsplit(".", 1)
        pad = "=" * (-len(part) % 4)
        raw = base64.urlsafe_b64decode(part + pad)
        payload = json.loads(raw.decode("utf-8"))
        check = hashlib.sha256(
            (os.environ.get("LUMINARA_TRACKING_SECRET", "luminara-dev") + raw.decode()).encode()
        ).hexdigest()[:12]
        if check != sig:
            return None
        return payload
    except (ValueError, json.JSONDecodeError):
        return None


def inject_tracking(
    html_body: str,
    *,
    token: str,
    base_url: str,
) -> str:
    """Append 1×1 pixel and rewrite https links through click tracker."""
    pixel = (
        f'<img src="{base_url}/outreach/tracking/open/{quote(token)}.png" '
        f'width="1" height="1" alt="" style="display:block;width:1px;height:1px;border:0;" />'
    )
    if "</body>" in html_body.lower():
        html_body = re.sub(
            r"</body>",
            f"{pixel}</body>",
            html_body,
            count=1,
            flags=re.I,
        )
    else:
        html_body += pixel

    def _click_wrap(match: re.Match) -> str:
        url = match.group(1)
        if "outreach/tracking/click" in url:
            return match.group(0)
        dest = f"{base_url}/outreach/tracking/click/{quote(token)}?{urlencode({'u': url})}"
        return f'href="{dest}"'

    return _LINK_RE.sub(_click_wrap, html_body)


def tracking_enabled() -> bool:
    return bool(tracking_base_url())
