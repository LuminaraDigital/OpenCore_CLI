"""Unit tests for agent.heartbeat."""

from __future__ import annotations

from pathlib import Path

import pytest

from agent.heartbeat import (
    build_heartbeat_prompt,
    is_ghost_content_task,
    normalize_heartbeat_schedule,
    parse_heartbeat_markdown,
    slugify,
    sync_heartbeat_cron_jobs,
)
from agent.heartbeat import HeartbeatTask


def test_slugify() -> None:
    assert slugify("Daily Marketing Report") == "daily-marketing-report"


def test_normalize_schedules() -> None:
    assert normalize_heartbeat_schedule("daily at 08:00") == "0 8 * * *"
    assert normalize_heartbeat_schedule("daily at 9am") == "0 9 * * *"
    assert normalize_heartbeat_schedule("every monday at 09:00") == "0 9 * * 1"
    assert normalize_heartbeat_schedule("every monday at 7am") == "0 7 * * 1"
    assert normalize_heartbeat_schedule("every 4 hours") == "every 4h"
    assert normalize_heartbeat_schedule("first tuesday of month at 9am") == "0 9 1-7 * 2"


def test_parse_compact_field_format() -> None:
    content = """
## ghost-weekly-seo-post
schedule: every monday at 7am
description: Write SEO post and publish to Ghost.
notify: telegram:12345
Enabled: true
"""
    tasks = parse_heartbeat_markdown(content)
    assert len(tasks) == 1
    assert tasks[0].slug == "ghost-weekly-seo-post"
    assert tasks[0].notify == "telegram:12345"


def test_ghost_prompt_enrichment() -> None:
    task = HeartbeatTask(
        name="ghost-weekly-seo-post",
        schedule="every monday at 7am",
        description="Publish SEO article.",
        notify="telegram:1",
    )
    assert is_ghost_content_task(task)
    prompt = build_heartbeat_prompt(task)
    assert "ghost_publish" in prompt
    assert "ghost-publisher" in prompt


def test_parse_markdown_skips_html_comments() -> None:
    content = """
# Header

<!--
## Hidden Task
- Schedule: daily at 08:00
- Description: Should not appear.
- Enabled: true
-->

## Visible Task
- Schedule: every 2h
- Description: Do the thing.
- Notify: telegram
- Enabled: true
"""
    tasks = parse_heartbeat_markdown(content)
    assert len(tasks) == 1
    assert tasks[0].name == "Visible Task"
    assert tasks[0].notify == "telegram"
    assert tasks[0].enabled is True


def test_sync_creates_and_removes_jobs(tmp_path: Path, monkeypatch) -> None:
    home = tmp_path / ".opencore"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))

    hb = home / "HEARTBEAT.md"
    hb.write_text(
        """## Test Cron Task
- Schedule: every 30m
- Description: Say hello briefly.
- Enabled: true
""",
        encoding="utf-8",
    )

    stats = sync_heartbeat_cron_jobs(hb)
    assert stats["created"] == 1

    from cron.jobs import list_jobs

    jobs = list_jobs(include_disabled=True)
    assert any(j.get("heartbeat_slug") == "test-cron-task" for j in jobs)

    hb.write_text(
        """## Test Cron Task
- Schedule: every 30m
- Description: Say hello briefly.
- Enabled: false
""",
        encoding="utf-8",
    )
    stats2 = sync_heartbeat_cron_jobs(hb)
    assert stats2["removed"] == 1
    jobs2 = list_jobs(include_disabled=True)
    assert not any(j.get("heartbeat_slug") == "test-cron-task" for j in jobs2)
