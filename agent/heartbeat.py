"""OpenClaw-style HEARTBEAT.md — declarative autonomous tasks for Luminara Agent.

``~/.luminara/HEARTBEAT.md`` (profile-aware via ``get_hermes_home()``) lists
scheduled tasks. The gateway syncs enabled entries into the cron job store on
startup and periodically while the cron ticker runs.
"""

from __future__ import annotations

import logging
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from hermes_constants import display_hermes_home, get_hermes_home

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent
HEARTBEAT_FILENAME = "HEARTBEAT.md"
EXAMPLE_RELATIVE = Path("skills/opencore-defaults/HEARTBEAT.md.example")

_WEEKDAYS = {
    "monday": 1,
    "tuesday": 2,
    "wednesday": 3,
    "thursday": 4,
    "friday": 5,
    "saturday": 6,
    "sunday": 0,
}

_FIELD_RE = re.compile(
    r"^(?:-\s*)?(Schedule|Description|Notify|Enabled|Skills)\s*:\s*(.*)$",
    re.IGNORECASE,
)
_GHOST_CRON_SKILLS = ["ghost-publisher", "seo-aeo-geo", "luminara-agency"]
_GHOST_CRON_TOOLSETS = ["skills", "web", "search", "file", "memory", "terminal"]
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)


@dataclass(frozen=True)
class HeartbeatTask:
    """One task block from HEARTBEAT.md."""

    name: str
    schedule: str
    description: str
    notify: Optional[str] = None
    enabled: bool = True
    slug: str = ""
    skills: Optional[List[str]] = None

    def __post_init__(self) -> None:
        if not self.slug:
            object.__setattr__(self, "slug", slugify(self.name))


def heartbeat_path() -> Path:
    return get_hermes_home() / HEARTBEAT_FILENAME


def example_path() -> Path:
    return REPO_ROOT / EXAMPLE_RELATIVE


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or "task"


def _parse_bool(value: str) -> bool:
    text = value.strip().lower()
    if text in {"1", "true", "yes", "on", "enabled"}:
        return True
    if text in {"0", "false", "no", "off", "disabled"}:
        return False
    return bool(text)


def _parse_time_parts(hour_str: str, minute_str: Optional[str], ampm: Optional[str]) -> Tuple[int, int]:
    hour = int(hour_str)
    minute = int(minute_str) if minute_str else 0
    if ampm:
        ap = ampm.lower()
        if ap == "pm" and hour < 12:
            hour += 12
        if ap == "am" and hour == 12:
            hour = 0
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"Invalid time: {hour_str}:{minute_str or '00'} {ampm or ''}".strip())
    return hour, minute


def normalize_heartbeat_schedule(raw: str) -> str:
    """Convert HEARTBEAT.md schedule phrases into cron ``parse_schedule`` input."""
    text = raw.strip()
    low = text.lower()

    daily = re.match(
        r"^daily\s+at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\s*$",
        low,
    )
    if daily:
        hour, minute = _parse_time_parts(daily.group(1), daily.group(2), daily.group(3))
        return f"{minute} {hour} * * *"

    weekly = re.match(
        r"^every\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s+at\s+"
        r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\s*$",
        low,
    )
    if weekly:
        dow = _WEEKDAYS[weekly.group(1)]
        hour, minute = _parse_time_parts(weekly.group(2), weekly.group(3), weekly.group(4))
        return f"{minute} {hour} * * {dow}"

    every_hours = re.match(r"^every\s+(\d+)\s+hours?\s*$", low)
    if every_hours:
        return f"every {every_hours.group(1)}h"

    every_minutes = re.match(r"^every\s+(\d+)\s+minutes?\s*$", low)
    if every_minutes:
        return f"every {every_minutes.group(1)}m"

    first_dom = re.match(
        r"^first\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s+of\s+"
        r"(?:the\s+)?month\s+at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\s*$",
        low,
    )
    if first_dom:
        dow = _WEEKDAYS[first_dom.group(1)]
        hour, minute = _parse_time_parts(
            first_dom.group(2), first_dom.group(3), first_dom.group(4)
        )
        return f"{minute} {hour} 1-7 * {dow}"

    # Pass through: cron expr, ``every 2h``, ISO timestamps, etc.
    return text


def parse_heartbeat_markdown(content: str) -> List[HeartbeatTask]:
    """Parse HEARTBEAT.md into task definitions (including disabled tasks)."""
    cleaned = _HTML_COMMENT_RE.sub("", content)
    tasks: List[HeartbeatTask] = []
    sections = re.split(r"(?m)^##\s+", cleaned)
    for section in sections:
        section = section.strip()
        if not section:
            continue
        lines = section.splitlines()
        name = lines[0].strip()
        if not name or name.startswith("#"):
            continue

        fields: Dict[str, str] = {}
        current_key: Optional[str] = None
        for line in lines[1:]:
            if not line.strip():
                continue
            match = _FIELD_RE.match(line)
            if match:
                current_key = match.group(1).lower()
                fields[current_key] = match.group(2).strip()
            elif current_key == "description" and line.startswith((" ", "\t")):
                fields["description"] += " " + line.strip()
            elif line.startswith("- "):
                current_key = None
            elif current_key == "description":
                fields["description"] = (
                    fields.get("description", "") + " " + line.strip()
                ).strip()

        schedule = fields.get("schedule", "").strip()
        description = fields.get("description", "").strip()
        if not schedule or not description:
            continue

        notify_raw = fields.get("notify", "").strip()
        notify = notify_raw or None
        enabled = _parse_bool(fields.get("enabled", "true"))
        skills_raw = fields.get("skills", "").strip()
        skills_list: Optional[List[str]] = None
        if skills_raw:
            skills_list = [s.strip() for s in re.split(r"[,;]", skills_raw) if s.strip()]

        tasks.append(
            HeartbeatTask(
                name=name,
                schedule=schedule,
                description=description,
                notify=notify,
                enabled=enabled,
                skills=skills_list,
            )
        )
    return tasks


def load_heartbeat_tasks(path: Optional[Path] = None) -> List[HeartbeatTask]:
    """Load tasks from HEARTBEAT.md; missing file returns an empty list."""
    path = path or heartbeat_path()
    if not path.is_file():
        return []
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        content = path.read_text(encoding="latin-1")
    return parse_heartbeat_markdown(content)


def _open_path_in_editor(target: Path) -> None:
    import os
    import sys

    editor = os.getenv("EDITOR") or os.getenv("VISUAL")
    if not editor:
        import shutil

        candidates = (
            ["notepad", "code", "vim", "vi", "nano"]
            if sys.platform == "win32"
            else ["nano", "vim", "vi", "code", "notepad"]
        )
        for cmd in candidates:
            if shutil.which(cmd):
                editor = cmd
                break
    if not editor:
        logger.info("No editor found; edit %s manually", target)
        return
    subprocess.run([editor, str(target)], check=False)


def install_heartbeat_template(dest: Optional[Path] = None) -> Path:
    """Copy the bundled example to the user's home if missing."""
    dest = dest or heartbeat_path()
    dest.parent.mkdir(parents=True, exist_ok=True)
    src = example_path()
    if not src.is_file():
        raise FileNotFoundError(f"HEARTBEAT example missing: {src}")
    if not dest.exists():
        shutil.copy2(src, dest)
    return dest


def offer_heartbeat_setup() -> bool:
    """Setup-wizard step: optional HEARTBEAT.md bootstrap + editor."""
    from hermes_cli.setup import (
        print_header,
        print_info,
        print_success,
        prompt_yes_no,
    )

    print()
    print_header("Automated Daily Tasks (HEARTBEAT.md)")
    print_info(
        "Luminara can proactively run tasks on a schedule without you asking."
    )
    print_info(
        "Examples: daily marketing reports, price alerts, SEO checks, GitHub summaries."
    )
    if not prompt_yes_no(
        "Would you like to set up automated daily tasks? (HEARTBEAT.md)",
        default=True,
    ):
        return False

    dest = install_heartbeat_template()
    print_success(f"HEARTBEAT.md ready at {display_hermes_home()}/{HEARTBEAT_FILENAME}")
    print_info("Uncomment a task block and set Enabled: true, then save the file.")
    print_info("Opening HEARTBEAT.md in your editor…")
    _open_path_in_editor(dest)

    try:
        stats = sync_heartbeat_cron_jobs()
        if stats.get("created") or stats.get("updated"):
            print_success(
                f"Synced {stats.get('created', 0)} new and "
                f"{stats.get('updated', 0)} updated cron job(s) from HEARTBEAT.md"
            )
        else:
            print_info(
                "No enabled tasks yet — enable tasks in HEARTBEAT.md and restart the gateway."
            )
    except Exception as exc:
        logger.debug("HEARTBEAT sync after setup failed: %s", exc)
        print_info(
            f"Could not sync cron jobs yet ({exc}). "
            "Run after enabling tasks: gateway restart or `hermes cron tick`."
        )
    return True


def is_ghost_content_task(task: HeartbeatTask) -> bool:
    slug = (task.slug or "").lower()
    name = (task.name or "").lower()
    return slug.startswith("ghost-") or "ghost cms" in name or "ghost publish" in name


def build_heartbeat_prompt(task: HeartbeatTask) -> str:
    """Assemble cron agent prompt with Ghost CMS and delivery hints."""
    prompt = task.description.strip()
    if is_ghost_content_task(task):
        prompt = (
            "Scheduled Ghost CMS content task for Luminara Digital.\n\n"
            "Required:\n"
            "- Load skills `ghost-publisher` and `seo-aeo-geo` (plus any task Skills).\n"
            "- Use `ghost_publish` to draft or publish (native CMS default — "
            "LUMINARA_CMS_MODE=native or leave GHOST_URL unset; external Ghost optional).\n"
            "- For long SEO articles delegate to `seo-specialist` via `delegate_task`, then publish.\n"
            "- Set meta_title, meta_description, tags, and visibility on every post.\n"
            "- Read MEMORY.md for case-study source material when relevant.\n"
            "- Confirm success with post URL from `ghost_publish`; do not claim publish without tool proof.\n\n"
            f"Task:\n{prompt}"
        )
    if task.notify:
        prompt += (
            f"\n\nDeliver a short summary via {task.notify} using the send_message tool "
            "when appropriate."
        )
    return prompt


def _heartbeat_job_index(jobs: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    index: Dict[str, Dict[str, Any]] = {}
    for job in jobs:
        slug = job.get("heartbeat_slug")
        if slug:
            index[str(slug)] = job
        elif job.get("source") == "heartbeat" and job.get("name"):
            index[slugify(str(job["name"]))] = job
    return index


def sync_heartbeat_cron_jobs(path: Optional[Path] = None) -> Dict[str, int]:
    """Register enabled HEARTBEAT.md tasks as cron jobs; remove stale heartbeat jobs."""
    from cron.jobs import create_job, list_jobs, remove_job, update_job
    from cron.jobs import parse_schedule

    tasks = load_heartbeat_tasks(path)
    enabled = [t for t in tasks if t.enabled]
    enabled_slugs = {t.slug for t in enabled}

    jobs = list_jobs(include_disabled=True)
    existing = _heartbeat_job_index(jobs)

    stats = {"created": 0, "updated": 0, "removed": 0, "skipped": 0}

    for task in enabled:
        cron_schedule = normalize_heartbeat_schedule(task.schedule)
        try:
            parse_schedule(cron_schedule)
        except ValueError as exc:
            logger.warning(
                "HEARTBEAT task %r: invalid schedule %r (%s)",
                task.name,
                task.schedule,
                exc,
            )
            stats["skipped"] += 1
            continue

        deliver = (task.notify or "local").strip().lower()
        prompt = build_heartbeat_prompt(task)
        skills = list(task.skills or [])
        if is_ghost_content_task(task):
            for s in _GHOST_CRON_SKILLS:
                if s not in skills:
                    skills.append(s)

        job = existing.get(task.slug)
        if job:
            updates: Dict[str, Any] = {
                "name": task.name[:80],
                "prompt": prompt,
                "schedule": cron_schedule,
                "schedule_display": task.schedule,
                "deliver": deliver,
                "enabled": True,
                "state": "scheduled",
                "source": "heartbeat",
                "heartbeat_slug": task.slug,
                "skills": skills or None,
                "enabled_toolsets": _GHOST_CRON_TOOLSETS
                if is_ghost_content_task(task)
                else job.get("enabled_toolsets"),
            }
            if job.get("paused_at") and job.get("state") == "paused":
                updates.pop("state", None)
            current_schedule = job.get("schedule_display") or ""
            if (
                job.get("prompt") == updates["prompt"]
                and current_schedule == task.schedule
                and job.get("deliver") == deliver
                and job.get("name") == updates["name"]
            ):
                continue
            update_job(job["id"], updates)
            stats["updated"] += 1
            logger.info("HEARTBEAT: updated cron job for %r (%s)", task.name, task.slug)
        else:
            created = create_job(
                prompt=prompt,
                schedule=cron_schedule,
                name=task.name[:80],
                deliver=deliver,
                skills=skills or None,
                enabled_toolsets=_GHOST_CRON_TOOLSETS
                if is_ghost_content_task(task)
                else None,
            )
            update_job(
                created["id"],
                {
                    "source": "heartbeat",
                    "heartbeat_slug": task.slug,
                    "schedule_display": task.schedule,
                },
            )
            existing[task.slug] = created
            stats["created"] += 1
            logger.info(
                "HEARTBEAT: created cron job %s for %r",
                created["id"],
                task.name,
            )

    for slug, job in existing.items():
        if slug not in enabled_slugs:
            if remove_job(job["id"]):
                stats["removed"] += 1
                logger.info("HEARTBEAT: removed cron job for slug %r", slug)

    return stats
