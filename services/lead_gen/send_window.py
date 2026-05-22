"""Send-window guard — queue follow-ups only inside business hours."""

from __future__ import annotations

import os
from datetime import datetime, time, timedelta
from typing import List, Optional, Union
from zoneinfo import ZoneInfo

# Mon=0 .. Sun=6 (cold-cli send_days)
_WEEKDAY_NAMES = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def _parse_hhmm(raw: str) -> time:
    h, m = raw.strip().split(":", 1)
    return time(hour=int(h), minute=int(m))


def _normalize_send_days(send_days: Optional[Union[List[str], List[int], str]]) -> Optional[List[int]]:
    if not send_days:
        return None
    if isinstance(send_days, str):
        parts = [p.strip().lower()[:3] for p in send_days.split(",") if p.strip()]
        out: List[int] = []
        for p in parts:
            for i, name in enumerate(_WEEKDAY_NAMES):
                if name.startswith(p) or p == name:
                    out.append(i)
                    break
        return sorted(set(out)) if out else None
    out2: List[int] = []
    for d in send_days:
        if isinstance(d, int):
            out2.append(d % 7)
        else:
            s = str(d).strip().lower()[:3]
            for i, name in enumerate(_WEEKDAY_NAMES):
                if name.startswith(s):
                    out2.append(i)
                    break
    return sorted(set(out2)) if out2 else None


def is_send_day(
    when: Optional[datetime] = None,
    *,
    send_days: Optional[Union[List[str], List[int], str]] = None,
    tz_name: Optional[str] = None,
) -> bool:
    allowed = _normalize_send_days(send_days)
    if not allowed:
        return True
    tz_name = tz_name or os.environ.get("LUMINARA_SEND_TZ", "Australia/Melbourne")
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("UTC")
    now = when or datetime.now(tz)
    if now.tzinfo is None:
        now = now.replace(tzinfo=tz)
    else:
        now = now.astimezone(tz)
    return now.weekday() in allowed


def in_send_window(
    when: Optional[datetime] = None,
    *,
    start: Optional[str] = None,
    end: Optional[str] = None,
    tz_name: Optional[str] = None,
    send_days: Optional[Union[List[str], List[int], str]] = None,
) -> bool:
    if not is_send_day(when, send_days=send_days, tz_name=tz_name):
        return False
    tz_name = tz_name or os.environ.get("LUMINARA_SEND_TZ", "Australia/Melbourne")
    start_s = start or os.environ.get("LUMINARA_SEND_WINDOW_START", "09:00")
    end_s = end or os.environ.get("LUMINARA_SEND_WINDOW_END", "17:00")
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("UTC")
    now = when or datetime.now(tz)
    if now.tzinfo is None:
        now = now.replace(tzinfo=tz)
    else:
        now = now.astimezone(tz)
    t = now.time()
    return _parse_hhmm(start_s) <= t <= _parse_hhmm(end_s)


def next_send_slot(
    after: datetime,
    *,
    send_days: Optional[Union[List[str], List[int], str]] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
    tz_name: Optional[str] = None,
    max_days: int = 14,
) -> datetime:
    """Next datetime inside send_days + window (cold-cli scheduling)."""
    tz_name = tz_name or os.environ.get("LUMINARA_SEND_TZ", "Australia/Melbourne")
    start_s = start or os.environ.get("LUMINARA_SEND_WINDOW_START", "09:00")
    end_s = end or os.environ.get("LUMINARA_SEND_WINDOW_END", "17:00")
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("UTC")
    cur = after
    if cur.tzinfo is None:
        cur = cur.replace(tzinfo=tz)
    else:
        cur = cur.astimezone(tz)
    for _ in range(max_days * 48):
        if is_send_day(cur, send_days=send_days, tz_name=tz_name):
            t_start = _parse_hhmm(start_s)
            if cur.time() < t_start:
                cur = cur.replace(hour=t_start.hour, minute=t_start.minute, second=0, microsecond=0)
            if in_send_window(cur, start=start_s, end=end_s, tz_name=tz_name, send_days=send_days):
                return cur
        cur = (cur + timedelta(days=1)).replace(
            hour=_parse_hhmm(start_s).hour,
            minute=_parse_hhmm(start_s).minute,
            second=0,
            microsecond=0,
        )
    return cur
