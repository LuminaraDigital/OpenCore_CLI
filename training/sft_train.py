"""Supervised fine-tuning — OpenManus-RL CLI or TRL fallback."""

from __future__ import annotations

import argparse
import logging
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from training.config import (
    COMBINED_TRAIN_JSONL,
    DEFAULT_BASE_MODEL,
    HF_OPENMANUS_DATASET,
    SFT_DEFAULTS,
    SFT_OUTPUT_DIR,
)
from training.data_pipeline import (
    conversations_to_chat_text,
    prepare_luminara_training_data,
    train_val_split,
)

logger = logging.getLogger(__name__)


def _openmanus_available() -> bool:
    try:
        import openmanus_rl  # noqa: F401

        return True
    except ImportError:
        return False


def run_openmanus_sft(
    *,
    model: str,
    dataset_name: str,
    additional_dataset: Path,
    output_dir: Path,
    hyperparams: Dict[str, Any],
) -> int:
    cmd = [
        sys.executable,
        "-m",
        "openmanus_rl.sft",
        "--model_name_or_path",
        model,
        "--dataset_name",
        dataset_name,
        "--additional_dataset",
        str(additional_dataset),
        "--output_dir",
        str(output_dir),
        "--num_train_epochs",
        str(hyperparams["num_train_epochs"]),
        "--per_device_train_batch_size",
        str(hyperparams["per_device_train_batch_size"]),
        "--gradient_accumulation_steps",
        str(hyperparams["gradient_accumulation_steps"]),
        "--learning_rate",
        str(hyperparams["learning_rate"]),
        "--max_seq_length",
        str(hyperparams["max_seq_length"]),
    ]
    logger.info("Running OpenManus-RL SFT: %s", " ".join(cmd))
    return subprocess.call(cmd)


def run_trl_sft(
    *,
    model: str,
    train_rows: List[Dict[str, Any]],
    val_rows: List[Dict[str, Any]],
    output_dir: Path,
    hyperparams: Dict[str, Any],
) -> None:
    from datasets import Dataset
    from transformers import AutoModelForCausalLM, AutoTokenizer, EarlyStoppingCallback
    from trl import SFTConfig, SFTTrainer

    train_ds = Dataset.from_dict(
        {"text": [conversations_to_chat_text(r) for r in train_rows]}
    )
    eval_ds = (
        Dataset.from_dict({"text": [conversations_to_chat_text(r) for r in val_rows]})
        if val_rows
        else None
    )

    tokenizer = AutoTokenizer.from_pretrained(model, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model_obj = AutoModelForCausalLM.from_pretrained(
        model,
        trust_remote_code=True,
        torch_dtype="auto",
    )

    callbacks = []
    if eval_ds is not None:
        callbacks.append(
            EarlyStoppingCallback(
                early_stopping_patience=hyperparams.get("early_stopping_patience", 3)
            )
        )

    training_args = SFTConfig(
        output_dir=str(output_dir),
        num_train_epochs=hyperparams["num_train_epochs"],
        per_device_train_batch_size=hyperparams["per_device_train_batch_size"],
        gradient_accumulation_steps=hyperparams["gradient_accumulation_steps"],
        learning_rate=hyperparams["learning_rate"],
        max_length=hyperparams["max_seq_length"],
        save_steps=hyperparams["save_steps"],
        eval_steps=hyperparams["eval_steps"] if eval_ds else None,
        evaluation_strategy="steps" if eval_ds else "no",
        logging_steps=10,
        save_total_limit=3,
        load_best_model_at_end=bool(eval_ds),
        report_to="none",
    )

    trainer = SFTTrainer(
        model=model_obj,
        args=training_args,
        train_dataset=train_ds,
        eval_dataset=eval_ds,
        processing_class=tokenizer,
        callbacks=callbacks,
    )
    trainer.train()
    trainer.save_model(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="Luminara SFT training")
    parser.add_argument("--model", default=DEFAULT_BASE_MODEL)
    parser.add_argument("--dataset-name", default=HF_OPENMANUS_DATASET)
    parser.add_argument("--combined-data", type=Path, default=COMBINED_TRAIN_JSONL)
    parser.add_argument("--output-dir", type=Path, default=SFT_OUTPUT_DIR)
    parser.add_argument("--skip-merge", action="store_true")
    parser.add_argument("--max-openmanus", type=int, default=None)
    parser.add_argument("--backend", choices=("auto", "openmanus", "trl"), default="auto")
    args = parser.parse_args()

    if not args.skip_merge:
        prepare_luminara_training_data(
            output_path=args.combined_data,
            dataset_name=args.dataset_name,
            max_openmanus_rows=args.max_openmanus,
        )

    hyperparams = dict(SFT_DEFAULTS)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    backend = args.backend
    if backend == "auto":
        backend = "openmanus" if _openmanus_available() else "trl"

    if backend == "openmanus":
        rc = run_openmanus_sft(
            model=args.model,
            dataset_name=args.dataset_name,
            additional_dataset=args.combined_data,
            output_dir=args.output_dir,
            hyperparams=hyperparams,
        )
        if rc != 0:
            logger.warning("OpenManus SFT exited %s — falling back to TRL", rc)
            backend = "trl"
        else:
            return

    from training.data_pipeline import _read_jsonl

    rows = list(_read_jsonl(args.combined_data))
    train_rows, val_rows = train_val_split(rows)
    logger.info("TRL SFT: %d train / %d val", len(train_rows), len(val_rows))
    run_trl_sft(
        model=args.model,
        train_rows=train_rows,
        val_rows=val_rows,
        output_dir=args.output_dir,
        hyperparams=hyperparams,
    )
    logger.info("SFT complete: %s", args.output_dir)


if __name__ == "__main__":
    main()
