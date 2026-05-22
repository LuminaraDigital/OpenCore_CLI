"""Tests for agent.memory_compressor."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent.memory_compressor import (
    ENTRY_DELIMITER,
    compress_memories_90d,
    compress_memories_7d,
)


def test_compress_90d_archives(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    mem_dir = tmp_path / "memories"
    mem_dir.mkdir()
    memory = mem_dir / "MEMORY.md"
    old = "[2000-01-01] Legacy Shopify note"
    recent = f"[{(datetime.now(timezone.utc).date().isoformat())}] Fresh note"
    memory.write_text(old + ENTRY_DELIMITER + recent, encoding="utf-8")

    moved = compress_memories_90d(
        home=tmp_path,
        now=datetime(2026, 5, 18, tzinfo=timezone.utc),
    )
    assert moved == 1
    assert "Legacy" not in memory.read_text(encoding="utf-8")
    archive = mem_dir / "memories_archive.md"
    assert archive.is_file()
    assert "Legacy" in archive.read_text(encoding="utf-8")


def test_compress_7d_merges_old(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    mem_dir = tmp_path / "memories"
    mem_dir.mkdir()
    memory = mem_dir / "MEMORY.md"
    old1 = "[2000-01-01] First old"
    old2 = "[2000-01-02] Second old"
    memory.write_text(old1 + ENTRY_DELIMITER + old2, encoding="utf-8")
    merged = compress_memories_7d(
        home=tmp_path,
        now=datetime(2026, 5, 18, tzinfo=timezone.utc),
    )
    assert merged >= 1
    assert "Compressed week-old" in memory.read_text(encoding="utf-8")
