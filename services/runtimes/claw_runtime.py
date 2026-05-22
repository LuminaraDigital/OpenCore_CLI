"""Claw Code Rust harness — subprocess management for parallel Luminara workloads."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import platform
import shutil
import subprocess
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass
class ClawHealthReport:
    present: bool
    binary_path: Optional[str] = None
    doctor_ok: bool = False
    doctor_raw: Dict[str, Any] = field(default_factory=dict)
    ollama_configured: bool = False
    message: str = ""


@dataclass
class SandboxResult:
    stdout: str
    stderr: str
    exit_code: int
    files_modified: List[str] = field(default_factory=list)
    session_id: Optional[str] = None


class ClawRuntime:
    """Manages the `claw` binary for high-throughput parallel agent tasks."""

    def __init__(
        self,
        binary: Optional[Path] = None,
        home: Optional[Path] = None,
    ) -> None:
        self._binary_override = binary
        self.home = home or (get_hermes_home() / ".claw")
        self.sessions_dir = self.home / "sessions"
        self.skills_dir = self.home / "skills"
        self.config_path = self.home / "config.json"

    def binary_path(self) -> Optional[Path]:
        if self._binary_override and self._binary_override.is_file():
            return self._binary_override
        env = os.environ.get("LUMINARA_CLAW_BIN", "").strip()
        if env:
            p = Path(env)
            if p.is_file():
                return p
        name = "claw.exe" if platform.system() == "Windows" else "claw"
        candidates = [
            _REPO_ROOT / "runtime" / "bin" / name,
            get_hermes_home() / "runtime" / "bin" / name,
            Path(os.environ.get("LUMINARA_RESOURCES", "")) / "runtime" / "bin" / name,
            shutil.which(name),
        ]
        for c in candidates:
            if c and Path(c).is_file():
                return Path(c)
        return None

    def detect(self) -> bool:
        return self.binary_path() is not None

    def health_check(self) -> ClawHealthReport:
        binary = self.binary_path()
        if not binary:
            return ClawHealthReport(
                present=False,
                message="claw binary not found (expected runtime/bin/claw)",
            )

        self.configure_ollama_endpoint()
        doctor_ok = False
        raw: Dict[str, Any] = {}
        try:
            proc = subprocess.run(
                [str(binary), "doctor", "--output-format", "json"],
                capture_output=True,
                text=True,
                timeout=60,
                cwd=str(self.home),
                env=self._subprocess_env(),
            )
            if proc.stdout.strip():
                raw = json.loads(proc.stdout)
            doctor_ok = proc.returncode == 0 and (
                not raw
                or raw.get("status", "ok") in ("ok", "healthy", True)
            )
        except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError) as exc:
            raw = {"error": str(exc), "stderr": ""}
            logger.warning("claw doctor failed: %s", exc)

        return ClawHealthReport(
            present=True,
            binary_path=str(binary),
            doctor_ok=doctor_ok,
            doctor_raw=raw,
            ollama_configured=self.config_path.is_file(),
            message="ready" if doctor_ok else "doctor reported issues",
        )

    def configure_ollama_endpoint(
        self,
        model: str = "luminara-brain-balanced",
        base_url: str = "http://localhost:11434/v1",
    ) -> Path:
        self.home.mkdir(parents=True, exist_ok=True)
        self.skills_dir.mkdir(parents=True, exist_ok=True)
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

        config = {
            "provider": "openai-compatible",
            "base_url": base_url,
            "model": os.environ.get("LUMINARA_BRAIN_MODEL", model),
            "api_key": "luminara-local",
            "skills_dir": str(self.skills_dir),
            "sessions_dir": str(self.sessions_dir),
            "max_context_tokens": 8192,
            "temperature": 0.7,
        }
        self.config_path.write_text(
            json.dumps(config, indent=2),
            encoding="utf-8",
        )
        return self.config_path

    def run_prompt(
        self,
        prompt: str,
        model: str = "luminara-brain-fast",
        timeout: int = 120,
        session_id: Optional[str] = None,
    ) -> str:
        binary = self.binary_path()
        if not binary:
            return self._mock_prompt_response(prompt)

        self.configure_ollama_endpoint(model=model.split("/")[-1] if "/" in model else model)
        sid = session_id or str(uuid.uuid4())[:8]
        session_dir = self.sessions_dir / sid
        session_dir.mkdir(parents=True, exist_ok=True)

        cmd = [
            str(binary),
            "prompt",
            prompt,
            "--output-format",
            "json",
            "--model",
            model,
            "--session",
            str(session_dir),
        ]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(self.home),
            env=self._subprocess_env(),
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"claw prompt failed ({proc.returncode}): {proc.stderr or proc.stdout}"
            )
        return self._parse_prompt_output(proc.stdout)

    async def run_parallel(
        self,
        prompts: List[str],
        model: str = "luminara-brain-fast",
        max_workers: int = 4,
        timeout: int = 120,
    ) -> List[str]:
        if not prompts:
            return []

        sem = asyncio.Semaphore(max_workers)

        async def _one(p: str, idx: int) -> str:
            async with sem:
                sid = f"batch-{idx}-{uuid.uuid4().hex[:6]}"
                return await asyncio.to_thread(
                    self.run_prompt, p, model, timeout, sid
                )

        return list(await asyncio.gather(*[_one(p, i) for i, p in enumerate(prompts)]))

    def run_sandboxed(
        self,
        prompt: str,
        workspace_dir: str,
        timeout: int = 300,
    ) -> SandboxResult:
        binary = self.binary_path()
        workspace = Path(workspace_dir).resolve()
        workspace.mkdir(parents=True, exist_ok=True)

        if not binary:
            return SandboxResult(
                stdout=self._mock_prompt_response(prompt),
                stderr="",
                exit_code=0,
                files_modified=[],
                session_id="mock",
            )

        cmd = [
            str(binary),
            "sandbox",
            "--workspace",
            str(workspace),
            "--output-format",
            "json",
            prompt,
        ]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(workspace),
            env=self._subprocess_env(),
        )
        files_modified: List[str] = []
        stdout = proc.stdout
        try:
            data = json.loads(proc.stdout)
            stdout = data.get("stdout", proc.stdout)
            files_modified = list(data.get("files_modified", []))
        except json.JSONDecodeError:
            pass

        return SandboxResult(
            stdout=stdout,
            stderr=proc.stderr,
            exit_code=proc.returncode,
            files_modified=files_modified,
        )

    def list_sessions(self, limit: int = 20) -> List[Dict[str, Any]]:
        if not self.sessions_dir.is_dir():
            return []
        sessions = []
        for path in sorted(
            self.sessions_dir.iterdir(),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )[:limit]:
            if path.is_dir():
                sessions.append(
                    {
                        "id": path.name,
                        "path": str(path),
                        "modified": path.stat().st_mtime,
                    }
                )
        return sessions

    def clear_sessions(self) -> int:
        if not self.sessions_dir.is_dir():
            return 0
        count = 0
        for path in self.sessions_dir.iterdir():
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
                count += 1
        return count

    def _subprocess_env(self) -> Dict[str, str]:
        env = os.environ.copy()
        env["CLAW_HOME"] = str(self.home)
        env.setdefault("OPENAI_API_KEY", "luminara-local")
        env.setdefault("OPENAI_BASE_URL", "http://localhost:11434/v1")
        return env

    @staticmethod
    def _parse_prompt_output(stdout: str) -> str:
        text = stdout.strip()
        if not text:
            return ""
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                return (
                    data.get("response")
                    or data.get("content")
                    or data.get("text")
                    or data.get("message", "")
                )
            if isinstance(data, list) and data:
                return json.dumps(data)
        except json.JSONDecodeError:
            pass
        return text

    @staticmethod
    def _mock_prompt_response(prompt: str) -> str:
        """Deterministic JSON when claw binary is absent (CI / dev without Rust build)."""
        lower = prompt.lower()
        if "icp" in lower or "research" in lower:
            return json.dumps(
                {
                    "business_name": "Mock Business",
                    "website": "https://example.com",
                    "location": "Melbourne VIC",
                    "industry": "Professional Services",
                    "fit_score": 7.5,
                    "fit_reasoning": "Mock claw response — install runtime/bin/claw for live runs.",
                    "trigger_events": ["Growing review count"],
                    "icp_match_factors": {"industry_match": True, "location_match": True},
                }
            )
        if "email" in lower or "pain-point" in lower or "opportunity" in lower:
            return json.dumps(
                {
                    "subject_variants": ["Quick idea for your team"],
                    "opening_line": "Noticed your site could convert more visitors.",
                    "problem_connection": "Many peers lose leads on slow mobile load.",
                    "value_proposition": "We help SMBs turn traffic into booked calls.",
                    "social_proof": "Similar clinics added 18% more inquiries in 90 days.",
                    "cta": "Worth a 15-minute call next week?",
                    "body_markdown": "Mock email draft from claw.",
                    "hook_observation": "Homepage CTA below the fold.",
                }
            )
        return json.dumps({"response": f"Mock claw output for: {prompt[:80]}..."})
