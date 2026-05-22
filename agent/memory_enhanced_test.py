"""Tests for agent.memory_enhanced."""

from __future__ import annotations

from pathlib import Path

import pytest

from agent.memory_enhanced import VectorMemory, _text_relevance


@pytest.fixture
def vector_db(tmp_path: Path, monkeypatch) -> VectorMemory:
    db = tmp_path / "state.db"
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    return VectorMemory(db_path=db, enabled=True)


def test_add_and_text_retrieve(vector_db: VectorMemory) -> None:
    vector_db.add_memory("User prefers Shopify Liquid templates", category="user_pref")
    vector_db.add_memory("Deployed cron on Sundays", category="project")
    hits = vector_db.retrieve_relevant("Shopify liquid", top_k=2)
    assert len(hits) >= 1
    assert "Shopify" in hits[0]["content"]


def test_decay_reduces_importance(vector_db: VectorMemory) -> None:
    row_id = vector_db.add_memory("Old fact", importance=0.8)
    stale = "2000-01-01T00:00:00+00:00"
    with vector_db._connect() as conn:
        conn.execute(
            "UPDATE memory_vectors SET created_at = ?, last_accessed = ? WHERE id = ?",
            (stale, stale, row_id),
        )
        conn.commit()
    n = vector_db.decay_old_memories(inactive_days=30)
    assert n >= 1
    with vector_db._connect() as conn:
        imp = conn.execute(
            "SELECT importance FROM memory_vectors WHERE id = ?",
            (row_id,),
        ).fetchone()[0]
    assert imp < 0.8


def test_text_relevance() -> None:
    assert _text_relevance("shopify theme", "User works on Shopify projects") > 0.3
