"""Compounding memory — Qdrant + SOUL.md append after each swarm session."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from hermes_constants import get_hermes_home

from services.swarms.models import SwarmLearning, SwarmResult
from services.swarms.soul_manager import append_learning, append_pitfall

logger = logging.getLogger(__name__)

COLLECTION = "luminara_swarm_learnings"
_DIM = 384


def _embed(text: str) -> List[float]:
    vec = [0.0] * _DIM
    for i, ch in enumerate(hashlib.sha384(text.encode()).digest()):
        vec[i % _DIM] += (ch - 128) / 128.0
    norm = sum(x * x for x in vec) ** 0.5 or 1.0
    return [x / norm for x in vec]


def _qdrant_client():
    try:
        from qdrant_client import QdrantClient
        from qdrant_client.models import Distance, PointStruct, VectorParams

        from services.qdrant_env import qdrant_connection_kwargs

        client = QdrantClient(**qdrant_connection_kwargs(timeout=5))
        if not client.collection_exists(COLLECTION):
            client.create_collection(
                collection_name=COLLECTION,
                vectors_config=VectorParams(size=_DIM, distance=Distance.COSINE),
            )
        return client, PointStruct
    except Exception as exc:
        logger.debug("Qdrant unavailable for swarm learnings: %s", exc)
        return None, None


def _local_learnings_path(profile_id: str):
    path = get_hermes_home() / "swarm_learnings" / profile_id
    path.mkdir(parents=True, exist_ok=True)
    return path / "learnings.jsonl"


def _parse_learning_block(text: str) -> Dict[str, Any]:
    """Extract structured learning from manager reflection."""
    lesson = text.strip()
    context = ""
    domain = "marketing"
    confidence = 0.7
    m = re.search(r"lesson:\s*(.+?)(?:\n|$)", text, re.I)
    if m:
        lesson = m.group(1).strip()
    m = re.search(r"context:\s*(.+?)(?:\n|$)", text, re.I)
    if m:
        context = m.group(1).strip()
    m = re.search(r"domain:\s*(\w+)", text, re.I)
    if m:
        domain = m.group(1).strip()
    m = re.search(r"confidence:\s*([\d.]+)", text, re.I)
    if m:
        try:
            confidence = float(m.group(1))
        except ValueError:
            pass
    return {
        "lesson": lesson[:2000],
        "context": context[:2000],
        "domain": domain,
        "confidence": min(1.0, max(0.0, confidence)),
    }


def extract_and_store_learnings(
    session_result: SwarmResult,
    profile_id: str,
    *,
    reflection: Optional[str] = None,
    target_employee: str = "marketing-manager",
) -> int:
    """Extract learnings from session and persist to Qdrant + SOUL.md."""
    if reflection is None:
        reflection = _default_reflection(session_result)

    parsed = _parse_learning_block(reflection)
    learning = SwarmLearning(
        lesson=parsed["lesson"],
        context=parsed.get("context") or session_result.workflow_type,
        domain=parsed["domain"],
        confidence=parsed["confidence"],
        profile_id=profile_id,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    stored = 0
    if _store_learning(learning, profile_id):
        stored += 1
    append_learning(target_employee, learning.lesson)
    if "avoid" in learning.lesson.lower() or "pitfall" in learning.lesson.lower():
        append_pitfall(target_employee, learning.lesson)
    return stored


def _default_reflection(session_result: SwarmResult) -> str:
    return (
        f"lesson: Completed {session_result.workflow_type} swarm with "
        f"{len(session_result.agents_used)} agents.\n"
        f"context: {session_result.session_id}\n"
        f"domain: marketing\n"
        f"confidence: 0.65"
    )


def _store_learning(learning: SwarmLearning, profile_id: str) -> bool:
    payload = {
        "lesson": learning.lesson,
        "context": learning.context,
        "domain": learning.domain,
        "confidence": learning.confidence,
        "profile_id": profile_id,
        "created_at": learning.created_at,
    }
    text = f"{learning.domain}: {learning.lesson} — {learning.context}"
    vec = _embed(text)

    client, PointStruct = _qdrant_client()
    if client and PointStruct:
        try:
            client.upsert(
                collection_name=COLLECTION,
                points=[
                    PointStruct(
                        id=str(uuid.uuid4()),
                        vector=vec,
                        payload=payload,
                    )
                ],
            )
            return True
        except Exception as exc:
            logger.warning("Qdrant upsert failed: %s", exc)

    path = _local_learnings_path(profile_id)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload) + "\n")
    return True


def retrieve_relevant_learnings(task: str, profile_id: str, limit: int = 3) -> List[str]:
    """Semantic search for past learnings; inject into swarm context."""
    vec = _embed(task)
    client, _ = _qdrant_client()
    if client:
        try:
            from qdrant_client.models import Filter, FieldCondition, MatchValue

            hits = client.search(
                collection_name=COLLECTION,
                query_vector=vec,
                query_filter=Filter(
                    must=[
                        FieldCondition(
                            key="profile_id",
                            match=MatchValue(value=profile_id),
                        )
                    ]
                ),
                limit=limit,
            )
            return [h.payload.get("lesson", "") for h in hits if h.payload]
        except Exception as exc:
            logger.debug("Qdrant search failed: %s", exc)

    path = _local_learnings_path(profile_id)
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    scored = []
    task_l = task.lower()
    for row in rows:
        lesson = row.get("lesson", "")
        score = sum(1 for w in task_l.split() if w in lesson.lower())
        scored.append((score, lesson))
    scored.sort(reverse=True)
    return [l for _, l in scored[:limit] if l]


def list_recent_learnings(profile_id: str, limit: int = 20) -> List[Dict[str, Any]]:
    path = _local_learnings_path(profile_id)
    out: List[Dict[str, Any]] = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines()[-limit:]:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    client, _ = _qdrant_client()
    if client and len(out) < limit:
        try:
            points, _ = client.scroll(
                collection_name=COLLECTION,
                limit=limit,
                with_payload=True,
            )
            for p in points:
                if p.payload and p.payload.get("profile_id") == profile_id:
                    out.append(dict(p.payload))
        except Exception:
            pass
    return out[-limit:]
