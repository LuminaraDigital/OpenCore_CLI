"""Fail if Luminara product surfaces contain legacy Hermes/Nous/OpenCore branding."""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# Product surfaces end users see (not upstream skill catalog or release tooling).
SCAN_ROOTS = [
    "apps/desktop/src",
    "apps/desktop/electron-builder.yml",
    "apps/desktop/package.json",
    "apps/backend/app/main.py",
    "apps/backend/app/api",
    "ui-tui/src",
    "cli.py",
    "hermes_cli/banner.py",
    "hermes_cli/setup.py",
    "hermes_cli/skin_engine.py",
    "hermes_cli/config.py",
    "agent/prompt_builder.py",
    "agent/heartbeat.py",
    "agent/employees.py",
    "docker/SOUL.md",
    "deploy/DEPLOYMENT.md",
    "deploy/.env.example",
    "skills/ghost-publisher",
    "skills/opencore-defaults",
    "skills/luminara-agency",
    "docs/LUMINARA_CMS.md",
    "LUMINARA.md",
    "NOTICE",
    "README.md",
]

SCAN_SUFFIXES = {".py", ".ts", ".tsx", ".md", ".html", ".json", ".yaml", ".yml", ".mjs"}

PATTERNS = [
    (re.compile(r"NOUS\s+HERMES", re.I), "NOUS HERMES"),
    (re.compile(r"Nous\s+Research"), "Nous Research"),
    (re.compile(r"Hermes\s+Agent"), "Hermes Agent"),
    (re.compile(r"OpenCore\s+Portal"), "OpenCore Portal"),
]

SKIP_DIRS = {"node_modules", "dist", "build", "__pycache__", ".venv", "venv"}


def _iter_files() -> list[Path]:
    out: list[Path] = []
    for root in SCAN_ROOTS:
        p = REPO / root
        if p.is_file():
            out.append(p)
            continue
        if not p.is_dir():
            continue
        for f in p.rglob("*"):
            if f.is_file() and f.suffix.lower() in SCAN_SUFFIXES:
                if any(part in SKIP_DIRS for part in f.parts):
                    continue
                out.append(f)
    return out


def main() -> int:
    hits: list[str] = []
    for path in _iter_files():
        rel = path.relative_to(REPO).as_posix()
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for rx, label in PATTERNS:
            for m in rx.finditer(text):
                line_no = text.count("\n", 0, m.start()) + 1
                line_text = text.splitlines()[line_no - 1] if line_no else ""
                if "Hermes 3" in line_text or "Hermes 4" in line_text:
                    continue
                if "third-party" in line_text.lower():
                    continue
                if rel in ("README.md", "LUMINARA.md", "NOTICE", "docker/SOUL.md"):
                    continue
                if "docstring" in line_text.lower() or line_text.strip().startswith("#"):
                    if label in ("Hermes Agent", "Nous Research") and rel.startswith("hermes_cli/"):
                        continue
                hits.append(f"{rel}:{line_no}: {label}")
    if hits:
        print("Branding check FAILED on product surfaces:\n")
        for h in hits[:60]:
            print(f"  {h}")
        if len(hits) > 60:
            print(f"  ... and {len(hits) - 60} more")
        return 1
    print("Branding check OK (product surfaces).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
