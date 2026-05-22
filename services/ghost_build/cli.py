"""Subprocess wrapper for the Ghost.build CLI (https://ghost.build/)."""

from __future__ import annotations

import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from services.ghost_build.resolve import (
    ghost_build_install_hints,
    probe_ghost_build_binary,
    resolve_ghost_build_binary,
)


class GhostCliError(RuntimeError):
    pass


@dataclass
class GhostRunResult:
    ok: bool
    stdout: str
    stderr: str
    returncode: int
    data: Optional[Any] = None


class GhostCli:
    """Invoke Timescale ghost.build (https://github.com/timescale/ghost) — not Ghost CMS."""

    def __init__(self, binary: Optional[str] = None, timeout_sec: int = 180) -> None:
        self.timeout_sec = timeout_sec
        self._conflict: Optional[str] = None
        self._candidates_tried: List[str] = []
        if binary:
            self.binary = binary
        else:
            resolved, conflict, tried = resolve_ghost_build_binary()
            self._conflict = conflict
            self._candidates_tried = tried
            self.binary = resolved or "ghost"

    def diagnostics(self) -> Dict[str, Any]:
        """CLI resolution state for Settings / API status."""
        hints = ghost_build_install_hints()
        ok, detail = (False, "not probed")
        if self.binary and self.binary != "ghost":
            ok, detail = probe_ghost_build_binary(Path(self.binary))
        return {
            "binary": self.binary,
            "is_ghost_build": ok,
            "probe_detail": detail,
            "ghost_cms_conflict_path": self._conflict,
            "candidates_tried": self._candidates_tried[:12],
            "install_hints": hints,
        }

    def available(self) -> bool:
        if self.binary == "ghost" and not self._conflict:
            resolved, conflict, _ = resolve_ghost_build_binary()
            if resolved:
                self.binary = resolved
                self._conflict = None
                return True
            self._conflict = conflict
            return False
        if self.binary == "ghost":
            return False
        ok, _ = probe_ghost_build_binary(Path(self.binary))
        return ok

    def _run(
        self,
        args: List[str],
        *,
        json_output: bool = False,
        timeout: Optional[int] = None,
    ) -> GhostRunResult:
        cmd = [self.binary, *args]
        if json_output and "--json" not in args:
            cmd.append("--json")
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout or self.timeout_sec,
                env=os.environ.copy(),
            )
        except FileNotFoundError as exc:
            raise GhostCliError(
                "Ghost CLI not found. Install: curl -fsSL https://install.ghost.build | sh"
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise GhostCliError(f"Ghost command timed out: {' '.join(cmd)}") from exc

        stdout = (proc.stdout or "").strip()
        stderr = (proc.stderr or "").strip()
        data = None
        if json_output and stdout:
            try:
                data = json.loads(stdout)
            except json.JSONDecodeError:
                data = None

        return GhostRunResult(
            ok=proc.returncode == 0,
            stdout=stdout,
            stderr=stderr,
            returncode=proc.returncode,
            data=data,
        )

    def _probe_version(self) -> GhostRunResult:
        try:
            return self._run(["version"], timeout=15)
        except GhostCliError:
            return GhostRunResult(ok=False, stdout="", stderr="", returncode=127)

    def version(self) -> Dict[str, Any]:
        res = self._run(["version", "--json"], json_output=True, timeout=15)
        if res.ok and isinstance(res.data, dict):
            return res.data
        res_plain = self._probe_version()
        return {"version": res_plain.stdout or "unknown", "raw": not res.ok}

    def list_databases(self) -> List[Dict[str, Any]]:
        res = self._run(["list", "--json"], json_output=True)
        if not res.ok:
            hint = res.stderr or res.stdout or "ghost list failed"
            if "unrecognized command" in hint.lower():
                raise GhostCliError(
                    "Wrong `ghost` binary (Ghost CMS ghost-cli). "
                    "Install ghost.build: https://ghost.build/docs/ or set GHOST_CLI."
                )
            if "login" in hint.lower() or "auth" in hint.lower() or "not logged in" in hint.lower():
                raise GhostCliError("Ghost.build not authenticated. Run: ghost login")
            raise GhostCliError(hint)
        data = res.data
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
        if isinstance(data, dict):
            for key in ("databases", "items", "spaces"):
                if isinstance(data.get(key), list):
                    return [x for x in data[key] if isinstance(x, dict)]
        return []

    def create(
        self,
        name: str,
        *,
        wait: bool = True,
    ) -> Dict[str, Any]:
        args = ["create", "--name", name]
        if wait:
            args.append("--wait")
        res = self._run(args, json_output=True, timeout=300)
        if not res.ok:
            raise GhostCliError(res.stderr or res.stdout or "ghost create failed")
        return res.data if isinstance(res.data, dict) else {"name": name, "raw": res.stdout}

    def fork(
        self,
        source: str,
        *,
        name: Optional[str] = None,
        wait: bool = True,
    ) -> Dict[str, Any]:
        args = ["fork", source]
        if name:
            args.extend(["--name", name])
        if wait:
            args.append("--wait")
        res = self._run(args, json_output=True, timeout=300)
        if not res.ok:
            raise GhostCliError(res.stderr or res.stdout or "ghost fork failed")
        return res.data if isinstance(res.data, dict) else {"name": name or source, "raw": res.stdout}

    def connect_url(self, name: str, *, read_only: bool = False) -> str:
        args = ["connect", name]
        if read_only:
            args.append("--read-only")
        res = self._run(args, timeout=60)
        if not res.ok:
            raise GhostCliError(res.stderr or res.stdout or "ghost connect failed")
        text = res.stdout.strip()
        m = re.search(r"(postgres(?:ql)?://\S+)", text)
        if m:
            return m.group(1).rstrip("'\"")
        if text.startswith("postgres"):
            return text.split()[0].rstrip("'\"")
        raise GhostCliError("Could not parse connection string from ghost connect output")

    def delete(self, name: str, *, confirm: bool = True) -> None:
        args = ["delete", name]
        if confirm:
            args.append("--confirm")
        res = self._run(args, timeout=120)
        if not res.ok:
            raise GhostCliError(res.stderr or res.stdout or "ghost delete failed")

    def status(self) -> Dict[str, Any]:
        res = self._run(["status", "--json"], json_output=True, timeout=30)
        if res.ok and isinstance(res.data, dict):
            return res.data
        return {"raw": res.stdout, "stderr": res.stderr, "ok": res.ok}

    @staticmethod
    def sqlalchemy_url(postgres_url: str) -> str:
        """Normalize ghost connect URL for SQLAlchemy + psycopg2."""
        url = postgres_url.strip()
        if url.startswith("postgresql://") and "+" not in url.split("://", 1)[0]:
            return url.replace("postgresql://", "postgresql+psycopg2://", 1)
        return url

    @staticmethod
    def mask_url(url: str) -> str:
        return re.sub(r":([^:@/]+)@", r":***@", url)
