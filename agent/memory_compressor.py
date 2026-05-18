"""Time-tiered compression for MEMORY.md (ReMe-style lifecycle)."""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional, Tuple

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)

ENTRY_DELIMITER = "\n§\n"
_DATE_PREFIX_RE = re.compile(
    r"^\[(\d{4}-\d{2}-\d{2})\]\s*",
    re.MULTILINE,
)
_HEARTBEAT_SLUG = "opencore-memory-compression-weekly"
_CATEGORY_KEYWORDS = {
    "shopify": ("shopify", "store", "merchant", "liquid"),
    "seo": ("seo", "search console", "ranking", "keyword"),
    "github": ("github", "commit", "pull request", "pr", "issue"),
    "user": ("user", "preference", "prefers", "timezone"),
    "project": ("project", "repo", "codebase", "workspace"),
}


def _memory_paths(home: Optional[Path] = None) -> Tuple[Path, Path]:
    root = home or get_hermes_home()
    mem_dir = root / "memories"
    mem_dir.mkdir(parents=True, exist_ok=True)
    return mem_dir / "MEMORY.md", mem_dir / "memories_archive.md"


def _parse_entry_date(entry: str, fallback: datetime) -> datetime:
    match = _DATE_PREFIX_RE.match(entry.strip())
    if match:
        try:
            return datetime.strptime(match.group(1), "%Y-%m-%d").replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            pass
    return fallback


def _read_entries(path: Path) -> List[str]:
    if not path.is_file():
        return []
    try:
        raw = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raw = path.read_text(encoding="latin-1")
    if not raw.strip():
        return []
    return [e.strip() for e in raw.split(ENTRY_DELIMITER) if e.strip()]


def _write_entries(path: Path, entries: List[str]) -> None:
    from tools.memory_tool import MemoryStore

    MemoryStore._write_file(path, entries)


def _summarize_entries(entries: List[str], label: str) -> str:
    bullets = []
    for entry in entries[:12]:
        text = _DATE_PREFIX_RE.sub("", entry).strip()
        if len(text) > 160:
            text = text[:157] + "..."
        bullets.append(f"- {text}")
    if len(entries) > 12:
        bullets.append(f"- …and {len(entries) - 12} more")
    month = datetime.now(timezone.utc).strftime("%B %Y")
    return f"[{datetime.now(timezone.utc).date().isoformat()}] {label} ({month}):\n" + "\n".join(bullets)


def _categorize_entry(entry: str) -> str:
    low = entry.lower()
    for cat, keys in _CATEGORY_KEYWORDS.items():
        if any(k in low for k in keys):
            return cat
    return "general"


def compress_memories_7d(
    *,
    home: Optional[Path] = None,
    now: Optional[datetime] = None,
) -> int:
    """Merge adjacent memories older than 7 days into short combined notes."""
    memory_path, _ = _memory_paths(home)
    entries = _read_entries(memory_path)
    if len(entries) < 2:
        return 0

    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=7)
    file_mtime = datetime.fromtimestamp(
        memory_path.stat().st_mtime, tz=timezone.utc
    ) if memory_path.exists() else now

    dated = [(_parse_entry_date(e, file_mtime), e) for e in entries]
    kept: List[str] = []
    merged = 0
    i = 0
    while i < len(dated):
        dt, entry = dated[i]
        if dt > cutoff:
            kept.append(entry)
            i += 1
            continue
        group = [entry]
        j = i + 1
        while j < len(dated) and dated[j][0] <= cutoff:
            group.append(dated[j][1])
            j += 1
        if len(group) >= 2:
            kept.append(_summarize_entries(group, "Compressed week-old memories"))
            merged += len(group) - 1
        else:
            kept.append(group[0])
        i = j

    if merged:
        _write_entries(memory_path, kept)
        logger.info("Memory compressor: 7d tier merged %d entries", merged)
    return merged


def compress_memories_30d(
    *,
    home: Optional[Path] = None,
    now: Optional[datetime] = None,
) -> int:
    """Roll memories older than 30 days into category summaries."""
    memory_path, _ = _memory_paths(home)
    entries = _read_entries(memory_path)
    if not entries:
        return 0

    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=30)
    file_mtime = datetime.fromtimestamp(
        memory_path.stat().st_mtime, tz=timezone.utc
    ) if memory_path.exists() else now

    recent: List[str] = []
    buckets: dict[str, List[str]] = {}
    for entry in entries:
        dt = _parse_entry_date(entry, file_mtime)
        if dt > cutoff:
            recent.append(entry)
        else:
            buckets.setdefault(_categorize_entry(entry), []).append(entry)

    if not buckets:
        return 0

    summaries: List[str] = []
    for cat, group in sorted(buckets.items()):
        summaries.append(
            _summarize_entries(group, f"Monthly {cat} memory summary")
        )
    _write_entries(memory_path, recent + summaries)
    removed = sum(len(g) for g in buckets.values()) - len(summaries)
    logger.info("Memory compressor: 30d tier summarized %d entries", removed)
    return removed


def compress_memories_90d(
    *,
    home: Optional[Path] = None,
    now: Optional[datetime] = None,
) -> int:
    """Archive memories older than 90 days to memories_archive.md."""
    memory_path, archive_path = _memory_paths(home)
    entries = _read_entries(memory_path)
    if not entries:
        return 0

    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=90)
    file_mtime = datetime.fromtimestamp(
        memory_path.stat().st_mtime, tz=timezone.utc
    ) if memory_path.exists() else now

    keep: List[str] = []
    archive: List[str] = _read_entries(archive_path)
    moved = 0
    for entry in entries:
        if _parse_entry_date(entry, file_mtime) <= cutoff:
            archive.append(entry)
            moved += 1
        else:
            keep.append(entry)

    if moved:
        _write_entries(memory_path, keep)
        _write_entries(archive_path, archive)
        logger.info("Memory compressor: 90d tier archived %d entries", moved)
    return moved


def run_all_memory_compression(*, home: Optional[Path] = None) -> dict:
    """Run 7d → 30d → 90d compression tiers in order."""
    stats = {
        "merged_7d": compress_memories_7d(home=home),
        "summarized_30d": compress_memories_30d(home=home),
        "archived_90d": compress_memories_90d(home=home),
    }
    try:
        from agent.memory_enhanced import get_vector_memory

        vm = get_vector_memory()
        if vm:
            stats["vector_decayed"] = vm.decay_old_memories(inactive_days=30)
    except Exception as exc:
        logger.debug("Vector decay during compression skipped: %s", exc)
    return stats


def ensure_weekly_memory_compression_job() -> Optional[str]:
    """Register a weekly cron job for memory compression (idempotent)."""
    from cron.jobs import create_job, list_jobs, update_job

    jobs = list_jobs(include_disabled=True)
    for job in jobs:
        if job.get("heartbeat_slug") == _HEARTBEAT_SLUG or (
            job.get("source") == "heartbeat"
            and "memory compression" in (job.get("name") or "").lower()
        ):
            return job["id"]

    prompt = (
        "Run OpenCore memory lifecycle maintenance by importing and calling "
        "run_all_memory_compression() from agent.memory_compressor. "
        "Apply all tiers (7-day merge, 30-day category summaries, 90-day archive). "
        "Reply with a one-line summary of the returned stats dict."
    )
    job = create_job(
        prompt=prompt,
        schedule="0 4 * * 0",
        name="OpenCore memory compression (weekly)",
        deliver="local",
    )
    update_job(
        job["id"],
        {
            "source": "heartbeat",
            "heartbeat_slug": _HEARTBEAT_SLUG,
            "schedule_display": "every sunday at 04:00",
        },
    )
    return job["id"]
