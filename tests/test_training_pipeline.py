"""Luminara training pipeline — trajectories, rewards, merge."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from training.config import TRAJECTORY_COUNTS
from training.data_pipeline import _read_jsonl, prepare_luminara_training_data
from training.generate_trajectories import generate_all_trajectories, generate_trajectory
from training.grpo_train import build_grpo_dataset
from training.react_format import has_react_format
from training.rewards import (
    combined_reward,
    luminara_accuracy_reward,
    luminara_format_reward,
    luminara_specificity_reward,
)


@pytest.fixture
def training_data_dir(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setattr("training.config.DATA_DIR", data)
    monkeypatch.setattr("training.config.LUMINARA_TRAJECTORIES_JSONL", data / "luminara_trajectories.jsonl")
    monkeypatch.setattr("training.config.COMBINED_TRAIN_JSONL", data / "combined_train.jsonl")
    monkeypatch.setattr("training.config.GRPO_DATASET_JSONL", data / "luminara_grpo_dataset.jsonl")
    return data


def test_generate_500_trajectories(training_data_dir):
    os.environ["LUMINARA_TRAIN_NO_BRAIN"] = "1"
    rows = generate_all_trajectories(counts={"lead_qualification": 2, "email_personalisation": 2})
    assert len(rows) == 4
    for row in rows:
        assert "conversations" in row
        assert len(row["conversations"]) >= 3
        assistant_msgs = [t for t in row["conversations"] if t["role"] == "assistant"]
        assert any(has_react_format(t["content"]) for t in assistant_msgs)


def test_trajectory_types_cover_five_task_types():
    os.environ["LUMINARA_TRAIN_NO_BRAIN"] = "1"
    total = sum(TRAJECTORY_COUNTS.values())
    assert total == 500
    rows = generate_all_trajectories(counts={k: 1 for k in TRAJECTORY_COUNTS})
    types = {r["metadata"]["task_type"] for r in rows}
    assert types == set(TRAJECTORY_COUNTS.keys())


def test_react_format_rewards():
    good = "Think: analyse reviews.\nAct: check_google_reviews\n```\nquery\n```"
    bad = "Here is my answer without structure."
    assert luminara_format_reward(good) == 1.0
    assert luminara_format_reward(bad) == 0.1
    assert luminara_specificity_reward("CPA $89, ROAS 2.1 on 2026-05-01") >= 0.66


def test_lead_qualification_accuracy_reward():
    out = "fit_score=8, reasoning='ICP match'"
    ref = "Fit score: 7/10"
    assert luminara_accuracy_reward(out, ref, "lead_qualification") == 1.0
    assert luminara_accuracy_reward("fit_score=3", ref, "lead_qualification") == 0.3


def test_combined_reward_weights():
    out = "Think: I noticed Your clinic's 47 reviews.\nAct: answer\nfit_score=8"
    ref = "fit_score=8"
    score = combined_reward(out, ref, "lead_qualification")
    assert 0.5 <= score <= 1.0


def test_prepare_training_data_luminara_only(training_data_dir, monkeypatch):
    out = training_data_dir / "luminara_trajectories.jsonl"
    rows = generate_all_trajectories(counts={"lead_qualification": 3})
    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")

    monkeypatch.setattr(
        "training.data_pipeline.download_openmanus_dataset",
        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("offline")),
    )
    combined = prepare_luminara_training_data(
        luminara_path=out,
        output_path=training_data_dir / "combined_train.jsonl",
        include_openmanus=True,
    )
    assert len(combined) == 3
    assert (training_data_dir / "combined_train.jsonl").is_file()


def test_build_grpo_dataset(training_data_dir):
    path = training_data_dir / "luminara_trajectories.jsonl"
    row = generate_trajectory("follow_up_scoring", {"index": 1})
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    grpo = build_grpo_dataset(path, training_data_dir / "grpo.jsonl")
    assert len(grpo) == 1
    assert "prompt" in grpo[0]
    assert "reference" in grpo[0]
    assert grpo[0]["task_type"] == "follow_up_scoring"
