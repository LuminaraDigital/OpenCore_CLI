"""Luminara OpenManus-RL training configuration."""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TRAINING_DIR = Path(__file__).resolve().parent
DATA_DIR = TRAINING_DIR / "data"
CHECKPOINTS_DIR = TRAINING_DIR / "checkpoints"
MODELS_DIR = REPO_ROOT / "models"

DEFAULT_BASE_MODEL = os.environ.get(
    "LUMINARA_TRAIN_BASE_MODEL", "Qwen/Qwen2.5-4B-Instruct"
)
HF_OPENMANUS_DATASET = os.environ.get(
    "LUMINARA_OPENMANUS_DATASET", "CharlieDreemur/OpenManus-RL"
)

LUMINARA_TRAJECTORIES_JSONL = DATA_DIR / "luminara_trajectories.jsonl"
COMBINED_TRAIN_JSONL = DATA_DIR / "combined_train.jsonl"
GRPO_DATASET_JSONL = DATA_DIR / "luminara_grpo_dataset.jsonl"

SFT_OUTPUT_DIR = CHECKPOINTS_DIR / "luminara-sft"
RL_OUTPUT_DIR = CHECKPOINTS_DIR / "luminara-rl"

GGUF_OUTPUT = MODELS_DIR / "luminara-brain-rl.gguf"
GGUF_FINAL = MODELS_DIR / "luminara-brain-final.gguf"
OLLAMA_MODELFILE = MODELS_DIR / "Modelfile.luminara-brain-final"

TRAJECTORY_COUNTS = {
    "lead_qualification": 100,
    "email_personalisation": 100,
    "marketing_intelligence": 100,
    "ads_waste_detection": 100,
    "follow_up_scoring": 100,
}

SFT_DEFAULTS = {
    "num_train_epochs": 3,
    "per_device_train_batch_size": 4,
    "gradient_accumulation_steps": 4,
    "learning_rate": 2e-5,
    "max_seq_length": 4096,
    "save_steps": 100,
    "eval_steps": 100,
    "early_stopping_patience": 3,
}

GRPO_DEFAULTS = {
    "num_train_epochs": 2,
    "grpo_k": 4,
}
