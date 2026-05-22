"""Ghost.build CLI wrapper tests (mocked subprocess)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from services.ghost_build.cli import GhostCli, GhostCliError
from services.ghost_build.registry import GhostRegistry, load_registry, save_registry


def test_registry_roundtrip(tmp_path):
    reg = GhostRegistry(main_database="luminara-main")
    reg.record_fork("fork-a", "luminara-main")
    save_registry(tmp_path, reg)
    loaded = load_registry(tmp_path)
    assert loaded.main_database == "luminara-main"
    assert loaded.forks[0].name == "fork-a"


def test_sqlalchemy_url_normalizes():
    url = "postgresql://user:pass@host/db"
    assert GhostCli.sqlalchemy_url(url).startswith("postgresql+psycopg2://")


def test_mask_url_hides_password():
    masked = GhostCli.mask_url("postgresql://u:secret@h/db")
    assert "secret" not in masked
    assert "***" in masked


@patch("services.ghost_build.cli.subprocess.run")
def test_list_databases_json(mock_run):
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout=json.dumps([{"name": "luminara-main"}]),
        stderr="",
    )
    cli = GhostCli(binary="C:/Programs/Ghost/ghost.exe")
    dbs = cli.list_databases()
    assert dbs[0]["name"] == "luminara-main"


@patch("services.ghost_build.cli.subprocess.run")
def test_create_raises_on_failure(mock_run):
    mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="quota exceeded")
    cli = GhostCli(binary="C:/Programs/Ghost/ghost.exe")
    with pytest.raises(GhostCliError, match="quota"):
        cli.create("test-db", wait=False)
