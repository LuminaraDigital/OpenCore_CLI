"""Merge CharlieDreemur/OpenManus-RL with Luminara marketing trajectories."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from training.config import (
    COMBINED_TRAIN_JSONL,
    DATA_DIR,
    HF_OPENMANUS_DATASET,
    LUMINARA_TRAJECTORIES_JSONL,
)
from training.react_format import build_trajectory

logger = logging.getLogger(__name__)


def _ensure_data_dir() -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR


def _read_jsonl(path: Path) -> Iterator[Dict[str, Any]]:
    if not path.is_file():
        return iter(())
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                logger.warning("Skipping invalid JSONL line in %s", path)


def _write_jsonl(path: Path, rows: List[Dict[str, Any]]) -> int:
    _ensure_data_dir()
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(rows)


def _normalize_openmanus_row(raw: Dict[str, Any], index: int) -> Optional[Dict[str, Any]]:
    """Map HF OpenManus-RL rows to {id, conversations} schema."""
    if "conversations" in raw and isinstance(raw["conversations"], list):
        return {
            "id": raw.get("id") or f"openmanus_{index}",
            "conversations": raw["conversations"],
            "metadata": {"source": "openmanus-rl"},
        }

    messages = raw.get("messages") or raw.get("conversation")
    if isinstance(messages, list):
        return {
            "id": raw.get("id") or f"openmanus_{index}",
            "conversations": messages,
            "metadata": {"source": "openmanus-rl"},
        }

    # AgentTraj-style: prompt + response fields
    prompt = raw.get("prompt") or raw.get("instruction") or raw.get("input")
    response = raw.get("response") or raw.get("output") or raw.get("completion")
    if prompt and response:
        return build_trajectory(
            raw.get("id") or f"openmanus_{index}",
            [
                {"role": "user", "content": str(prompt)},
                {"role": "assistant", "content": str(response)},
            ],
            metadata={"source": "openmanus-rl"},
        )

    text = raw.get("text")
    if text:
        return build_trajectory(
            f"openmanus_{index}",
            [{"role": "user", "content": "Complete the agent task."}, {"role": "assistant", "content": str(text)}],
            metadata={"source": "openmanus-rl"},
        )
    return None


def download_openmanus_dataset(
    dataset_name: str = HF_OPENMANUS_DATASET,
    *,
    split: str = "train",
    max_rows: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Load base ReAct dataset from Hugging Face."""
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise RuntimeError(
            "Install training extras: pip install opencore-cli[luminara-training]"
        ) from exc

    logger.info("Loading HuggingFace dataset %s", dataset_name)
    ds = load_dataset(dataset_name, split=split, trust_remote_code=True)
    rows: List[Dict[str, Any]] = []
    for i, item in enumerate(ds):
        if max_rows is not None and i >= max_rows:
            break
        norm = _normalize_openmanus_row(dict(item), i)
        if norm:
            rows.append(norm)
    logger.info("Normalized %d OpenManus-RL rows", len(rows))
    return rows


def load_luminara_trajectories(path: Path = LUMINARA_TRAJECTORIES_JSONL) -> List[Dict[str, Any]]:
    return list(_read_jsonl(path))


def prepare_luminara_training_data(
    *,
    luminara_path: Path = LUMINARA_TRAJECTORIES_JSONL,
    output_path: Path = COMBINED_TRAIN_JSONL,
    dataset_name: str = HF_OPENMANUS_DATASET,
    include_openmanus: bool = True,
    max_openmanus_rows: Optional[int] = None,
    max_luminara_rows: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Merge CharlieDreemur/OpenManus-RL + Luminara JSONL into unified ReAct training set.

    Returns the in-memory dataset and writes ``output_path``.
    """
    combined: List[Dict[str, Any]] = []

    if include_openmanus:
        try:
            combined.extend(
                download_openmanus_dataset(
                    dataset_name, max_rows=max_openmanus_rows
                )
            )
        except Exception as exc:
            logger.warning(
                "OpenManus-RL download skipped (%s). Using Luminara trajectories only.",
                exc,
            )

    luminara = load_luminara_trajectories(luminara_path)
    if max_luminara_rows is not None:
        luminara = luminara[:max_luminara_rows]
    combined.extend(luminara)

    if not combined:
        raise FileNotFoundError(
            f"No training rows. Generate trajectories first: "
            f"python -m training.generate_trajectories"
        )

    count = _write_jsonl(output_path, combined)
    logger.info("Wrote %d combined training rows to %s", count, output_path)
    return combined


def train_val_split(
    rows: List[Dict[str, Any]], val_ratio: float = 0.05
) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    n = max(1, int(len(rows) * val_ratio))
    return rows[n:], rows[:n]


def conversations_to_chat_text(row: Dict[str, Any]) -> str:
    """Flatten conversations for SFT text field."""
    parts = []
    for turn in row.get("conversations", []):
        role = turn.get("role", "user")
        content = turn.get("content", "")
        parts.append(f"<|{role}|>\n{content}")
    return "\n".join(parts)
