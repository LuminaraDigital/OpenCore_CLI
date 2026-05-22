"""Luminara Brain training + evaluation API."""

from __future__ import annotations

import asyncio
import json
from typing import Optional

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.services import training_service as svc

router = APIRouter(prefix="/training", tags=["training"])


class LocalTrainRequest(BaseModel):
    model: str = "Qwen/Qwen2.5-4B-Instruct"
    per_type: int = Field(default=100, ge=10, le=100)


class EvalRequest(BaseModel):
    base_model: str = "luminara-brain-balanced"
    rl_model: str = "luminara-brain-rl"
    mock: bool = False


@router.get("/requirements")
async def requirements():
    return svc.get_requirements()


@router.get("/status")
async def status():
    return svc.get_status()


@router.get("/stream")
async def stream():
    """SSE stream of training metrics (loss / reward / step)."""

    async def event_gen():
        last_len = 0
        while True:
            st = svc.get_status()
            metrics = st.get("metrics") or []
            if len(metrics) > last_len:
                for m in metrics[last_len:]:
                    yield f"data: {json.dumps(m)}\n\n"
                last_len = len(metrics)
            yield f"data: {json.dumps({'phase': st.get('phase'), 'progress': st.get('progress'), 'message': st.get('message')})}\n\n"
            if st.get("phase") in ("done", "failed", "idle") and st.get("job_id"):
                if st.get("phase") in ("done", "failed"):
                    break
            await asyncio.sleep(1.0)

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@router.post("/download-rl")
async def download_rl():
    return svc.download_pretrained_rl_model()


@router.post("/train/local")
async def train_local(body: LocalTrainRequest):
    job_id = svc.start_local_training(model=body.model, per_type=body.per_type)
    return {"job_id": job_id, "status": "running"}


@router.post("/evaluate")
async def evaluate(body: EvalRequest):
    return svc.run_evaluation(body.base_model, body.rl_model, mock=body.mock)


@router.post("/evaluate/benchmark")
async def evaluate_benchmark(mock: bool = True):
    """Run full 50-task benchmark (20+20+10) — mock=True for CI-safe default."""
    return svc.run_evaluation(mock=mock)
