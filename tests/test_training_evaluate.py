"""Evaluation framework and CI pipeline tests."""

from __future__ import annotations

import json
import os

import pytest

from training.benchmark_tasks import all_benchmark_tasks
from training.evaluate import LuminaraBrainEvaluator
from training.run_ci_pipeline import run_smoke


@pytest.fixture
def eval_env(monkeypatch, tmp_path):
    monkeypatch.setenv("LUMINARA_EVAL_MOCK", "1")
    eval_dir = tmp_path / "eval_results"
    eval_dir.mkdir()
    monkeypatch.setattr("training.evaluate.EVAL_DIR", eval_dir)
    return eval_dir


def test_benchmark_task_counts():
    tasks = all_benchmark_tasks()
    assert len(tasks) == 50
    kinds = {t.kind for t in tasks}
    assert kinds == {"lead_qualification", "cold_email", "weekly_report"}


def test_compare_models_mock(eval_env):
    ev = LuminaraBrainEvaluator(mock=True)
    report = ev.compare_models("luminara-brain-balanced", "luminara-brain-rl")
    assert report.base_metrics.task_count == 50
    assert report.rl_metrics.task_count == 50
    assert report.rl_metrics.react_format_rate >= 0.9
    assert report.base_metrics.refusal_rate == 0.0
    assert report.rl_metrics.refusal_rate == 0.0
    paths = list(eval_env.iterdir())
    assert any(p.name.startswith("comparison_") for p in paths)


def test_rl_wins_some_metrics_in_mock(eval_env):
    ev = LuminaraBrainEvaluator(mock=True)
    report = ev.compare_models("base", "luminara-brain-rl")
    rl_wins = sum(1 for v in report.winner_by_metric.values() if "rl" in str(v))
    assert rl_wins >= 1


def test_ci_pipeline_smoke(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setattr("training.config.DATA_DIR", data)
    monkeypatch.setattr("training.config.LUMINARA_TRAJECTORIES_JSONL", data / "luminara_trajectories.jsonl")
    monkeypatch.setattr("training.config.COMBINED_TRAIN_JSONL", data / "combined_train.jsonl")
    eval_dir = tmp_path / "eval_results"
    eval_dir.mkdir()
    monkeypatch.setattr("training.evaluate.EVAL_DIR", eval_dir)

    os.environ["LUMINARA_TRAIN_NO_BRAIN"] = "1"
    os.environ["LUMINARA_EVAL_MOCK"] = "1"
    result = run_smoke(skip_sft=True)
    assert result["trajectories"] == 100
    assert result["combined_rows"] == 100
    assert result["eval_rl_metric_wins"] >= 1


def test_training_api_benchmark():
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    r = client.post("/training/evaluate/benchmark?mock=true")
    assert r.status_code == 200
    data = r.json()
    assert "base_metrics" in data
    assert data["base_metrics"]["task_count"] == 50
