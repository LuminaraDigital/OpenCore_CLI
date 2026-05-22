"""GRPO RL tuning with Luminara marketing reward functions."""

from __future__ import annotations

import argparse
import logging
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from training.config import (
    GRPO_DATASET_JSONL,
    GRPO_DEFAULTS,
    RL_OUTPUT_DIR,
    SFT_OUTPUT_DIR,
)
from training.data_pipeline import _read_jsonl, _write_jsonl
from training.rewards import REWARD_REGISTRY, combined_reward

logger = logging.getLogger(__name__)


def build_grpo_dataset(
    luminara_jsonl: Path,
    output_path: Path = GRPO_DATASET_JSONL,
) -> List[Dict[str, Any]]:
    """GRPO rows: prompt + reference completion + task_type."""
    rows_in = list(_read_jsonl(luminara_jsonl))
    grpo_rows: List[Dict[str, Any]] = []
    for row in rows_in:
        conv = row.get("conversations", [])
        if len(conv) < 2:
            continue
        prompt_parts = []
        for turn in conv[:-1]:
            prompt_parts.append(f"{turn['role']}: {turn['content']}")
        grpo_rows.append(
            {
                "id": row.get("id"),
                "prompt": "\n".join(prompt_parts),
                "reference": conv[-1]["content"],
                "task_type": row.get("metadata", {}).get("task_type", "lead_qualification"),
            }
        )
    _write_jsonl(output_path, grpo_rows)
    return grpo_rows


def _openmanus_grpo_available() -> bool:
    try:
        import openmanus_rl  # noqa: F401

        return True
    except ImportError:
        return False


def run_openmanus_grpo(
    *,
    model_path: Path,
    dataset_path: Path,
    output_dir: Path,
    reward_names: List[str],
    hyperparams: Dict[str, Any],
) -> int:
    cmd = [
        sys.executable,
        "-m",
        "openmanus_rl.grpo",
        "--model_name_or_path",
        str(model_path),
        "--dataset_name",
        str(dataset_path),
        "--reward_funcs",
        *reward_names,
        "--output_dir",
        str(output_dir),
        "--num_train_epochs",
        str(hyperparams["num_train_epochs"]),
        "--grpo_k",
        str(hyperparams["grpo_k"]),
    ]
    logger.info("Running OpenManus-RL GRPO: %s", " ".join(cmd))
    return subprocess.call(cmd)


def run_trl_grpo(
    *,
    model_path: Path,
    grpo_rows: List[Dict[str, Any]],
    output_dir: Path,
    hyperparams: Dict[str, Any],
) -> None:
    """TRL GRPO with inline reward callables."""
    from datasets import Dataset
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import GRPOConfig, GRPOTrainer

    ds = Dataset.from_list(grpo_rows)

    tokenizer = AutoTokenizer.from_pretrained(str(model_path), trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        str(model_path), trust_remote_code=True, torch_dtype="auto"
    )

    def reward_fn(completions, **kwargs):
        batch = kwargs.get("prompt") or kwargs.get("prompts") or []
        refs = kwargs.get("reference") or kwargs.get("references") or []
        types = kwargs.get("task_type") or kwargs.get("task_types") or []
        scores = []
        for i, completion in enumerate(completions):
            ref = refs[i] if i < len(refs) else ""
            task = types[i] if i < len(types) else "lead_qualification"
            text = completion[0]["content"] if isinstance(completion, list) else str(completion)
            scores.append(combined_reward(text, ref, task))
        return scores

    config = GRPOConfig(
        output_dir=str(output_dir),
        num_train_epochs=hyperparams["num_train_epochs"],
        per_device_train_batch_size=1,
        num_generations=hyperparams["grpo_k"],
        logging_steps=5,
        save_steps=50,
        report_to="none",
    )

    trainer = GRPOTrainer(
        model=model,
        reward_funcs=reward_fn,
        args=config,
        train_dataset=ds,
        processing_class=tokenizer,
    )
    trainer.train()
    trainer.save_model(str(output_dir))


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="Luminara GRPO training")
    parser.add_argument("--model", type=Path, default=SFT_OUTPUT_DIR)
    parser.add_argument("--luminara-data", type=Path, default=GRPO_DATASET_JSONL.parent / "luminara_trajectories.jsonl")
    parser.add_argument("--output-dir", type=Path, default=RL_OUTPUT_DIR)
    parser.add_argument(
        "--reward-funcs",
        nargs="+",
        default=["luminara_accuracy", "luminara_format", "luminara_specificity"],
    )
    parser.add_argument("--backend", choices=("auto", "openmanus", "trl"), default="auto")
    args = parser.parse_args()

    luminara_path = args.luminara_data
    if not luminara_path.is_file():
        luminara_path = Path(__file__).parent / "data" / "luminara_trajectories.jsonl"

    grpo_rows = build_grpo_dataset(luminara_path, GRPO_DATASET_JSONL)
    hyperparams = dict(GRPO_DEFAULTS)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for name in args.reward_funcs:
        if name not in REWARD_REGISTRY and name not in (
            "luminara_accuracy",
            "luminara_format",
            "luminara_specificity",
        ):
            logger.warning("Unknown reward function: %s", name)

    backend = args.backend
    if backend == "auto":
        backend = "openmanus" if _openmanus_grpo_available() else "trl"

    if backend == "openmanus":
        rc = run_openmanus_grpo(
            model_path=args.model,
            dataset_path=GRPO_DATASET_JSONL,
            output_dir=args.output_dir,
            reward_names=args.reward_funcs,
            hyperparams=hyperparams,
        )
        if rc == 0:
            return
        logger.warning("OpenManus GRPO failed, falling back to TRL")

    run_trl_grpo(
        model_path=args.model,
        grpo_rows=grpo_rows,
        output_dir=args.output_dir,
        hyperparams=hyperparams,
    )
    logger.info("GRPO complete: %s", args.output_dir)


if __name__ == "__main__":
    main()
