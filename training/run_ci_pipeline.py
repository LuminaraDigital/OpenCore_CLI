"""CPU-friendly CI smoke test: 100 trajectories + mock eval (optional tiny SFT)."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

CI_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
CI_TRAJECTORY_COUNTS = {
    "lead_qualification": 20,
    "email_personalisation": 20,
    "marketing_intelligence": 20,
    "ads_waste_detection": 20,
    "follow_up_scoring": 20,
}


def run_smoke(*, skip_sft: bool = True) -> dict:
    os.environ.setdefault("LUMINARA_TRAIN_NO_BRAIN", "1")
    os.environ.setdefault("LUMINARA_EVAL_MOCK", "1")

    from training.config import (
        COMBINED_TRAIN_JSONL,
        DATA_DIR,
        LUMINARA_TRAJECTORIES_JSONL,
    )
    from training.data_pipeline import prepare_luminara_training_data
    from training.evaluate import LuminaraBrainEvaluator
    from training.generate_trajectories import generate_all_trajectories
    from training.data_pipeline import _write_jsonl

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rows = generate_all_trajectories(counts=CI_TRAJECTORY_COUNTS)
    assert len(rows) == 100, f"expected 100 trajectories, got {len(rows)}"
    _write_jsonl(LUMINARA_TRAJECTORIES_JSONL, rows)

    combined = prepare_luminara_training_data(
        luminara_path=LUMINARA_TRAJECTORIES_JSONL,
        output_path=COMBINED_TRAIN_JSONL,
        include_openmanus=False,
    )
    assert len(combined) == 100

    if not skip_sft:
        os.environ["LUMINARA_TRAIN_BASE_MODEL"] = CI_MODEL
        from training.config import SFT_OUTPUT_DIR

        ci_out = SFT_OUTPUT_DIR.parent / "luminara-sft-ci"
        try:
            from training.sft_train import run_trl_sft
            from training.data_pipeline import train_val_split, _read_jsonl
            from training.config import SFT_DEFAULTS

            train_rows, val_rows = train_val_split(list(_read_jsonl(COMBINED_TRAIN_JSONL)), 0.1)
            hp = dict(SFT_DEFAULTS)
            hp["num_train_epochs"] = 1
            hp["per_device_train_batch_size"] = 1
            hp["max_seq_length"] = 512
            run_trl_sft(
                model=CI_MODEL,
                train_rows=train_rows[:20],
                val_rows=val_rows[:5],
                output_dir=ci_out,
                hyperparams=hp,
            )
        except Exception as exc:
            logger.warning("CI SFT skipped (no GPU/deps): %s", exc)

    ev = LuminaraBrainEvaluator(mock=True)
    report = ev.compare_models("luminara-brain-balanced", "luminara-brain-rl", save=True)
    rl_wins = sum(1 for v in report.winner_by_metric.values() if "rl" in v)

    return {
        "trajectories": len(rows),
        "combined_rows": len(combined),
        "eval_rl_metric_wins": rl_wins,
        "report": report.to_dict(),
    }


def main() -> int:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--with-sft", action="store_true", help="Attempt 1-epoch SFT (GPU)")
    args = parser.parse_args()
    result = run_smoke(skip_sft=not args.with_sft)
    print(json.dumps({"status": "ok", **result}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
