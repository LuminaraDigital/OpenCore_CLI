"""ghost.build binary resolution (Ghost CMS conflict avoidance)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from services.ghost_build.resolve import (
    probe_ghost_build_binary,
    resolve_ghost_build_binary,
)


def test_probe_rejects_ghost_cms_output():
    ok, detail = probe_ghost_build_binary(Path("/nonexistent"))
    assert ok is False
    assert detail == "not found"


@patch("services.ghost_build.resolve.subprocess.run")
def test_probe_accepts_ghost_build_version(mock_run):
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout="Ghost CLI Version  v0.14.1\nGo Version go1.26.3\nPlatform windows/amd64\n",
        stderr="",
    )
    with patch("pathlib.Path.is_file", return_value=True):
        ok, detail = probe_ghost_build_binary(Path("C:/Programs/Ghost/ghost.exe"))
    assert ok is True
    assert detail == "ghost.build"


@patch("services.ghost_build.resolve.subprocess.run")
def test_probe_rejects_ghost_cms(mock_run):
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout="Love open source? Ghost-CLI version: 1.29.3\n",
        stderr="",
    )
    with patch("pathlib.Path.is_file", return_value=True):
        ok, detail = probe_ghost_build_binary(Path("C:/npm/ghost.cmd"))
    assert ok is False
    assert detail == "ghost-cms-cli"


def test_resolve_prefers_ghost_build(tmp_path, monkeypatch):
    build = tmp_path / "ghost.exe"
    cms = tmp_path / "cms.cmd"
    build.write_bytes(b"build")
    cms.write_bytes(b"cms")

    def fake_candidates():
        return [build, cms]

    probes = []

    def fake_probe(path, **kwargs):
        probes.append(path)
        if path == build:
            return True, "ghost.build"
        return False, "ghost-cms-cli"

    monkeypatch.setattr(
        "services.ghost_build.resolve._ghost_build_binary_candidates",
        fake_candidates,
    )
    monkeypatch.setattr(
        "services.ghost_build.resolve.probe_ghost_build_binary",
        fake_probe,
    )
    path, conflict, _ = resolve_ghost_build_binary()
    assert path == str(build)
    assert conflict is None
    assert probes == [build]
