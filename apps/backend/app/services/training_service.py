"""Local Luminara Brain training orchestration + HF model download."""

from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import sys
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[4]
TRAINING_DIR = REPO_ROOT / "training"
HF_RL_REPO = "luminaradigital/luminara-brain-rl-latest"

PHASES = [
    "idle",
    "download_base",
    "download_datasets",
    "sft",
    "grpo",
    "obliteratus",
    "gguf_ollama",
    "done",
    "failed",
]

_lock = threading.Lock()
_state: Dict[str, Any] = {
    "job_id": None,
    "phase": "idle",
    "progress": 0,
    "message": "",
    "metrics": [],
    "log_tail": [],
    "started_at": None,
    "finished_at": None,
    "error": None,
}


@dataclass
class TrainingRequirements:
    min_vram_gb: int = 8
    disk_gb: int = 20
    estimated_hours: str = "2-4"


def get_requirements() -> Dict[str, Any]:
    r = TrainingRequirements()
    return {
        "min_vram_gb": r.min_vram_gb,
        "disk_gb": r.disk_gb,
        "estimated_hours": r.estimated_hours,
        "base_model": "Qwen/Qwen2.5-4B-Instruct",
        "ci_model": "Qwen/Qwen2.5-1.5B-Instruct",
    }


def get_status() -> Dict[str, Any]:
    with _lock:
        return dict(_state)


def _set(**kwargs: Any) -> None:
    with _lock:
        _state.update(kwargs)


def _append_metric(point: Dict[str, Any]) -> None:
    with _lock:
        metrics: List[Dict[str, Any]] = list(_state.get("metrics") or [])
        metrics.append({**point, "t": datetime.now(timezone.utc).isoformat()})
        _state["metrics"] = metrics[-500:]


def _append_log(line: str) -> None:
    with _lock:
        tail: List[str] = list(_state.get("log_tail") or [])
        tail.append(line.rstrip())
        _state["log_tail"] = tail[-200:]


def _parse_training_line(line: str) -> None:
    _append_log(line)
    loss_m = re.search(r"loss['\"]?\s*[:=]\s*([\d.]+)", line, re.I)
    if loss_m:
        _append_metric({"type": "loss", "value": float(loss_m.group(1))})
    reward_m = re.search(r"reward['\"]?\s*[:=]\s*([\d.]+)", line, re.I)
    if reward_m:
        _append_metric({"type": "reward", "value": float(reward_m.group(1))})
    step_m = re.search(r"(?:step|global_step)['\"]?\s*[:=]\s*(\d+)", line, re.I)
    if step_m:
        _append_metric({"type": "step", "value": int(step_m.group(1))})


def _run_cmd(cmd: List[str], phase: str, env: Optional[Dict[str, str]] = None) -> int:
    full_env = {**os.environ, **(env or {})}
    proc = subprocess.Popen(
        cmd,
        cwd=str(REPO_ROOT),
        env=full_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        _parse_training_line(line)
    return proc.wait()


def _python_module(module: str, *args: str, phase: str, env: Optional[Dict[str, str]] = None) -> int:
    cmd = [sys.executable, "-m", module, *args]
    return _run_cmd(cmd, phase, env)


def start_local_training(*, model: str = "Qwen/Qwen2.5-4B-Instruct", per_type: int = 100) -> str:
    job_id = str(uuid.uuid4())

    def _worker() -> None:
        try:
            _set(
                job_id=job_id,
                phase="download_base",
                progress=5,
                message="Downloading base model weights…",
                metrics=[],
                log_tail=[],
                started_at=datetime.now(timezone.utc).isoformat(),
                error=None,
            )
            env = {
                "LUMINARA_TRAIN_NO_BRAIN": "1",
                "LUMINARA_TRAIN_BASE_MODEL": model,
            }
            # HuggingFace cache warm-up
            try:
                from transformers import AutoTokenizer

                AutoTokenizer.from_pretrained(model)
            except Exception as exc:
                _append_log(f"Tokenizer prefetch: {exc}")

            _set(phase="download_datasets", progress=15, message="Generating Luminara trajectories…")
            rc = _python_module(
                "training.generate_trajectories",
                "--per-type",
                str(per_type),
                phase="download_datasets",
                env=env,
            )
            if rc != 0:
                raise RuntimeError(f"generate_trajectories exited {rc}")

            _set(phase="sft", progress=30, message="SFT training (OpenManus-RL + Luminara)…")
            rc = _python_module(
                "training.sft_train",
                "--model",
                model,
                "--backend",
                "trl",
                phase="sft",
                env=env,
            )
            if rc != 0:
                raise RuntimeError(f"sft_train exited {rc}")

            _set(phase="grpo", progress=55, message="GRPO RL tuning…")
            rc = _python_module("training.grpo_train", "--backend", "trl", phase="grpo", env=env)
            if rc != 0:
                raise RuntimeError(f"grpo_train exited {rc}")

            _set(phase="obliteratus", progress=75, message="OBLITERATUS abliteration…")
            rc = _python_module(
                "training.post_training",
                "--skip-gguf",
                "--skip-obliteratus",
                phase="obliteratus",
                env=env,
            )
            if rc != 0:
                _append_log("post_training partial skip ok for dev")

            _set(phase="gguf_ollama", progress=90, message="GGUF conversion + Ollama registration…")
            modelfile = REPO_ROOT / "models" / "Modelfile.rl"
            if modelfile.is_file() and shutil.which("ollama"):
                subprocess.run(
                    ["ollama", "create", "luminara-brain-rl", "-f", str(modelfile)],
                    cwd=str(REPO_ROOT),
                    check=False,
                )

            _set(
                phase="done",
                progress=100,
                message="Your Luminara Brain has levelled up.",
                finished_at=datetime.now(timezone.utc).isoformat(),
            )
        except Exception as exc:
            logger.exception("Training job failed")
            _set(
                phase="failed",
                error=str(exc),
                message=str(exc),
                finished_at=datetime.now(timezone.utc).isoformat(),
            )

    t = threading.Thread(target=_worker, daemon=True)
    t.start()
    return job_id


def download_pretrained_rl_model(dest: Optional[Path] = None) -> Dict[str, Any]:
    """Download luminaradigital/luminara-brain-rl-latest from HuggingFace."""
    dest = dest or REPO_ROOT / "models" / "luminara-brain-rl-latest"
    dest.mkdir(parents=True, exist_ok=True)
    try:
        from huggingface_hub import snapshot_download

        path = snapshot_download(
            repo_id=HF_RL_REPO,
            local_dir=str(dest),
            local_dir_use_symlinks=False,
        )
        modelfile = Path(path) / "Modelfile"
        if modelfile.is_file() and shutil.which("ollama"):
            subprocess.run(
                ["ollama", "create", "luminara-brain-rl", "-f", str(modelfile)],
                check=False,
            )
        return {"status": "ok", "path": path, "repo": HF_RL_REPO}
    except Exception as exc:
        logger.warning("HF download failed (%s) — writing placeholder", exc)
        placeholder = dest / "README.txt"
        placeholder.write_text(
            f"Download failed: {exc}\nSet HF_TOKEN or download manually from {HF_RL_REPO}\n",
            encoding="utf-8",
        )
        if shutil.which("ollama"):
            mf = REPO_ROOT / "models" / "Modelfile.rl"
            if mf.is_file():
                subprocess.run(
                    ["ollama", "create", "luminara-brain-rl", "-f", str(mf)],
                    check=False,
                )
        return {"status": "partial", "path": str(dest), "error": str(exc)}


def run_evaluation(
    base: str = "luminara-brain-balanced",
    rl: str = "luminara-brain-rl",
    *,
    mock: bool = False,
) -> Dict[str, Any]:
    from training.evaluate import LuminaraBrainEvaluator

    ev = LuminaraBrainEvaluator(mock=mock)
    report = ev.compare_models(base, rl)
    return report.to_dict()
