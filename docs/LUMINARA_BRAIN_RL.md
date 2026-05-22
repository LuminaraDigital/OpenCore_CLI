# Luminara Brain RL — Technical Guide

Luminara Brain RL combines **OpenManus-RL** supervised fine-tuning, **GRPO** reinforcement tuning with marketing-specific rewards, and **OBLITERATUS** abliteration into a local model served via Ollama.

## What RL training adds vs base OBLITERATUS

| Capability | Base OBLITERATUS | RL-trained + OBLITERATUS |
|------------|------------------|---------------------------|
| Refusal rate on marketing tasks | ~0% (abliterated) | ~0% (re-abliterated after fine-tune) |
| ReAct structure (`Think:` / `Act:`) | Inconsistent | Trained on 73MB+ OpenManus + 500 Luminara trajectories |
| Lead fit score reasoning | Heuristic | Step-by-step tool-style reasoning |
| Email specificity | Variable | Rewarded for named observations |
| Weekly anomaly recall | Variable | Trained on intel trajectories |

OBLITERATUS alone removes guardrails; **OpenManus-RL teaches how to think**. The combined pipeline does both.

## Pipeline overview

```
CharlieDreemur/OpenManus-RL (HF)
        +
Luminara trajectories (500 × ReAct JSONL)
        ↓
   SFT (training/sft_train.py)
        ↓
   GRPO + luminara_* rewards (training/grpo_train.py)
        ↓
   GGUF export (llama.cpp)
        ↓
   OBLITERATUS obliterate (CLI subprocess)
        ↓
   ollama create luminara-brain-rl -f models/Modelfile.rl
```

## Quick start (developers)

```bash
pip install -e ".[luminara-training]"

# Generate 500 marketing trajectories
python -m training.generate_trajectories

# Merge datasets
python -c "from training.data_pipeline import prepare_luminara_training_data; prepare_luminara_training_data()"

# SFT + GRPO (GPU)
python -m training.sft_train --model Qwen/Qwen2.5-4B-Instruct
python -m training.grpo_train

# Export + abliterate + Ollama
python -m training.post_training --checkpoint training/checkpoints/luminara-rl

# Register (if not done by post_training)
ollama create luminara-brain-rl -f ./models/Modelfile.rl

# Benchmark: base vs RL
python -m training.evaluate --base luminara-brain-balanced --rl luminara-brain-rl
# Reports: training/eval_results/comparison_<timestamp>.json
```

## CI smoke test (CPU-friendly)

Uses **100 trajectories** and **Qwen2.5-1.5B** (optional 1-epoch SFT with `--with-sft`):

```bash
python -m training.run_ci_pipeline
```

Set `LUMINARA_EVAL_MOCK=1` for evaluation without Ollama.

## Benchmark suite

`training/evaluate.py` — class `LuminaraBrainEvaluator`:

| Task bucket | Count | Metrics |
|-------------|-------|---------|
| Lead qualification | 20 | Fit score accuracy (±1 vs ground truth) |
| Cold email | 20 | Personalisation proxy (`I noticed` / specific observation) |
| Weekly report | 10 | Anomaly keyword recall |

Also measured for both models:

- **ReAct format adherence** — `%` with `Think:` + `Act:`
- **Specificity score** — numbers, dates, currency density
- **Refusal rate** — should stay ~0% post-OBLITERATUS

```python
from training.evaluate import LuminaraBrainEvaluator

report = LuminaraBrainEvaluator().compare_models(
    "luminara-brain-balanced",
    "luminara-brain-rl",
)
```

## Generating more Luminara trajectories

```bash
python -m training.generate_trajectories --per-type 100
# Optional: refine every 10th via Ollama
python -m training.generate_trajectories --use-brain
```

Output: `training/data/luminara_trajectories.jsonl`

Each row:

```json
{
  "id": "luminara_lead_0001",
  "conversations": [
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "Think: ...\nAct: ..."},
    {"role": "user", "content": "Tool Output: ..."}
  ],
  "metadata": {"task_type": "lead_qualification", "reviewed": true}
}
```

### Contributing trajectories

1. Add JSONL rows under `training/data/contrib/` (one file per contributor).
2. Ensure `metadata.task_type` is one of: `lead_qualification`, `email_personalisation`, `marketing_intelligence`, `ads_waste_detection`, `follow_up_scoring`.
3. Mark human-reviewed rows with `"reviewed": true`.
4. Open a PR; maintainers merge into the next quarterly dataset publish on HuggingFace (`luminaradigital/luminara-brain-rl-latest`).

## Desktop: Upgrade Your Luminara Brain

**Settings → Upgrade Your Luminara Brain**

- **Download Latest RL Model** — pulls `luminaradigital/luminara-brain-rl-latest` and runs `ollama create luminara-brain-rl`.
- **Train Locally** — 6-phase pipeline with live loss/reward chart (Recharts + `/training/stream` SSE).

Requirements: 8GB VRAM (4B), ~20GB disk, ~2–4 hours.

## Rollback

If RL quality regresses:

```bash
ollama cp luminara-brain-balanced luminara-brain-rl
# or point Modelfile FROM at previous GGUF backup
```

Keep previous GGUF in `models/` before each upgrade.

## Release cadence

Plan: **quarterly** public RL checkpoints on HuggingFace (`luminaradigital/luminara-brain-rl-latest`), with benchmark reports attached to each release tag.

## API endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/training/requirements` | VRAM/disk/time estimates |
| GET | `/training/status` | Current phase + progress |
| GET | `/training/stream` | SSE metrics (loss, reward, step) |
| POST | `/training/download-rl` | HF pretrained download |
| POST | `/training/train/local` | Start full local pipeline |
| POST | `/training/evaluate/benchmark` | Run comparison benchmark |

## Related files

- `training/data_pipeline.py` — dataset merge
- `training/trajectory_templates.py` — 500 template seeds
- `training/rewards.py` — GRPO reward functions
- `models/Modelfile.rl` — Ollama registration template
