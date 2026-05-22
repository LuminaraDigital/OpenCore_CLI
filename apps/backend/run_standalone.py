"""
PyInstaller entrypoint — runs the FastAPI control plane without a visible console.

Usage (dev): python apps/backend/run_standalone.py
Packaged: luminara-backend.exe (spawned by Electron)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _bootstrap_paths() -> None:
    backend_dir = Path(__file__).resolve().parent
    repo_root = backend_dir.parent.parent

    if getattr(sys, "frozen", False):
        meipass = Path(getattr(sys, "_MEIPASS"))
        os.chdir(meipass)
        sys.path.insert(0, str(meipass))
        os.environ.setdefault("LUMINARA_PACKAGED", "1")
    else:
        sys.path.insert(0, str(repo_root))
        sys.path.insert(0, str(backend_dir))


_bootstrap_paths()

from app.main import run  # noqa: E402

if __name__ == "__main__":
    run()
