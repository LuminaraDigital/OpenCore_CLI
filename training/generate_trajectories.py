"""Generate 500 Luminara marketing ReAct trajectories."""

from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from training.config import LUMINARA_TRAJECTORIES_JSONL, TRAJECTORY_COUNTS
from training.data_pipeline import _write_jsonl
from training.trajectory_templates import (
    AU_BUSINESSES,
    GENERATORS,
    ads_waste_trajectory,
    email_personalisation_trajectory,
    follow_up_scoring_trajectory,
    lead_qualification_trajectory,
    marketing_intelligence_trajectory,
)

logger = logging.getLogger(__name__)


def generate_trajectory(task_type: str, example_data: Dict[str, Any]) -> Dict[str, Any]:
    """Build one ReAct trajectory for a task type."""
    idx = int(example_data.get("index", 0))
    if task_type == "lead_qualification":
        biz = example_data.get("business") or AU_BUSINESSES[idx % len(AU_BUSINESSES)]
        return lead_qualification_trajectory(idx, tuple(biz))
    if task_type == "email_personalisation":
        biz = example_data.get("business") or AU_BUSINESSES[idx % len(AU_BUSINESSES)]
        return email_personalisation_trajectory(idx, tuple(biz))
    if task_type == "marketing_intelligence":
        return marketing_intelligence_trajectory(idx)
    if task_type == "ads_waste_detection":
        return ads_waste_trajectory(idx)
    if task_type == "follow_up_scoring":
        return follow_up_scoring_trajectory(idx)
    raise ValueError(f"Unknown task_type: {task_type}")


def _maybe_brain_enhance(row: Dict[str, Any], task_type: str) -> Dict[str, Any]:
    """Optional: refine last assistant turn via Luminara Brain (Ollama)."""
    if os.environ.get("LUMINARA_TRAIN_NO_BRAIN", "").lower() in ("1", "true", "yes"):
        return row
    try:
        from services.lead_gen.brain_client import LuminaraBrainClient

        client = LuminaraBrainClient()
        conv = row["conversations"]
        last_user = next(
            (t["content"] for t in reversed(conv) if t["role"] == "user"),
            "",
        )
        prompt = (
            f"Improve the final ReAct assistant message for {task_type}. "
            f"Keep Think:/Act: format. Context:\n{last_user[:1500]}"
        )
        enhanced = client.complete_text(prompt, temperature=0.3)
        if enhanced and "Think:" in enhanced:
            conv[-1] = {"role": "assistant", "content": enhanced.strip()}
    except Exception as exc:
        logger.debug("Brain enhancement skipped: %s", exc)
    return row


def generate_all_trajectories(
    *,
    use_brain: bool = False,
    counts: Optional[Dict[str, int]] = None,
) -> List[Dict[str, Any]]:
    counts = counts or TRAJECTORY_COUNTS
    rows: List[Dict[str, Any]] = []
    global_idx = 0
    for task_type, n in counts.items():
        for i in range(n):
            data = {"index": global_idx, "task_type": task_type}
            row = generate_trajectory(task_type, data)
            if use_brain and global_idx % 10 == 0:
                row = _maybe_brain_enhance(row, task_type)
            rows.append(row)
            global_idx += 1
    return rows


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="Generate Luminara ReAct trajectories")
    parser.add_argument(
        "--output",
        type=Path,
        default=LUMINARA_TRAJECTORIES_JSONL,
    )
    parser.add_argument(
        "--use-brain",
        action="store_true",
        help="Use Ollama Luminara Brain to refine every 10th trajectory",
    )
    parser.add_argument("--per-type", type=int, default=None, help="Override count per type")
    args = parser.parse_args()

    counts = None
    if args.per_type is not None:
        counts = {k: args.per_type for k in TRAJECTORY_COUNTS}

    rows = generate_all_trajectories(use_brain=args.use_brain, counts=counts)
    n = _write_jsonl(args.output, rows)
    reviewed = sum(1 for r in rows if r.get("metadata", {}).get("reviewed"))
    logger.info(
        "Wrote %d trajectories to %s (%d marked reviewed ~10%%)",
        n,
        args.output,
        reviewed,
    )


if __name__ == "__main__":
    main()
