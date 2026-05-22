"""Workspace tables registry — honest empty/live rows."""

from __future__ import annotations

import pytest

from services.luminara_tables.registry import TABLE_SCHEMAS, list_tables, query_table


def test_list_tables_catalog():
    tables = list_tables()
    ids = {t["id"] for t in tables}
    assert ids == set(TABLE_SCHEMAS.keys())


def test_query_leads_empty_db(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / ".luminara"))
    db_file = tmp_path / "test.db"
    monkeypatch.setenv("LUMINARA_DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    from app.db.session import init_db, session_scope

    init_db()
    with session_scope() as db:
        result = query_table("leads", db_session=db, profile_id="default", limit=10)
    assert result["source"] == "live"
    assert result["rows"] == []
    assert result["row_count"] == 0
