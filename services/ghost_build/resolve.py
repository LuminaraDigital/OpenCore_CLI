"""Locate the Timescale ghost.build CLI and avoid Ghost CMS ghost-cli conflicts."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple


def _npm_global_root() -> Optional[Path]:
    try:
        proc = subprocess.run(
            ["npm", "root", "-g"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return Path(proc.stdout.strip())
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass
    roaming = os.environ.get("APPDATA", "")
    if roaming:
        candidate = Path(roaming) / "npm" / "node_modules"
        if candidate.is_dir():
            return candidate
    return None


def _platform_optional_pkg() -> str:
    system = sys.platform
    machine = platform.machine().lower()
    if system == "win32":
        return "cli-win32-x64"
    if system == "darwin":
        if machine in ("arm64", "aarch64"):
            return "cli-darwin-arm64"
        return "cli-darwin-x64"
    if machine in ("arm64", "aarch64"):
        return "cli-linux-arm64"
    return "cli-linux-x64"


def _ghost_build_binary_candidates() -> List[Path]:
    """Ordered search paths for ghost.build (not Ghost CMS)."""
    out: List[Path] = []

    env_bin = os.environ.get("GHOST_CLI", "").strip()
    if env_bin:
        out.append(Path(env_bin))

    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA", "")
        if local:
            out.append(Path(local) / "Programs" / "Ghost" / "ghost.exe")

    npm_root = _npm_global_root()
    if npm_root:
        opt = npm_root / "@ghost.build" / _platform_optional_pkg() / "bin" / "ghost.exe"
        if sys.platform != "win32":
            opt = npm_root / "@ghost.build" / _platform_optional_pkg() / "bin" / "ghost"
        out.append(opt)
        wrapper = npm_root / "@ghost.build" / "cli" / "bin" / "ghost"
        if sys.platform == "win32":
            wrapper = npm_root / "@ghost.build" / "cli" / "bin" / "ghost.exe"
        out.append(wrapper)

    for name in ("ghost", "ghost.exe"):
        found = shutil.which(name)
        if found:
            out.append(Path(found))

    seen: set[str] = set()
    unique: List[Path] = []
    for p in out:
        key = str(p.resolve()) if p.exists() else str(p)
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def probe_ghost_build_binary(path: Path, *, timeout: int = 20) -> Tuple[bool, str]:
    """
    Return (is_ghost_build, detail).

    ghost.build: ``ghost version`` mentions Ghost CLI Version / platform.
    Ghost CMS ghost-cli: ``Ghost-CLI version`` or rejects ``list``.
    """
    if not path.is_file():
        return False, "not found"
    try:
        ver = subprocess.run(
            [str(path), "version"],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        return False, str(exc)

    combined = f"{ver.stdout or ''}\n{ver.stderr or ''}".lower()
    if "ghost-cli version" in combined or "careers.ghost.org" in combined:
        return False, "ghost-cms-cli"
    if "ghost cli version" in combined or "platform" in combined and "go version" in combined:
        return True, "ghost.build"

    try:
        lst = subprocess.run(
            [str(path), "list", "--help"],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        return False, str(exc)

    help_text = f"{lst.stdout or ''}\n{lst.stderr or ''}".lower()
    if "unrecognized command" in help_text:
        return False, "ghost-cms-cli"
    if "list all databases" in help_text or "ghost list" in help_text:
        return True, "ghost.build"

    return False, "unknown"


def resolve_ghost_build_binary() -> Tuple[Optional[str], Optional[str], List[str]]:
    """
    Resolve ghost.build binary path.

    Returns (path, conflict_detail, candidates_tried).
    conflict_detail is set when only Ghost CMS CLI was found on PATH.
    """
    tried: List[str] = []
    cms_conflict: Optional[str] = None

    for candidate in _ghost_build_binary_candidates():
        tried.append(str(candidate))
        if not candidate.is_file():
            continue
        ok, detail = probe_ghost_build_binary(candidate)
        if ok:
            return str(candidate), None, tried
        if detail == "ghost-cms-cli" and cms_conflict is None:
            cms_conflict = str(candidate)

    return None, cms_conflict, tried


def ghost_build_install_hints() -> dict:
    if sys.platform == "win32":
        return {
            "primary": "irm https://install.ghost.build/install.ps1 | iex",
            "alternate": 'npm install -g "@ghost.build/cli"  # may conflict with Ghost CMS; prefer install.ps1',
            "env_override": r"GHOST_CLI=%LOCALAPPDATA%\Programs\Ghost\ghost.exe",
            "conflict_note": (
                "If `ghost` runs Ghost CMS (ghost-cli), install ghost.build via install.ps1 "
                "or set GHOST_CLI to the ghost.build binary path."
            ),
        }
    return {
        "primary": "curl -fsSL https://install.ghost.build | sh",
        "alternate": 'npm install -g "@ghost.build/cli"',
        "env_override": "GHOST_CLI=/path/to/ghost.build",
        "conflict_note": (
            "Ensure PATH `ghost` is Timescale ghost.build, not another `ghost` binary."
        ),
    }
