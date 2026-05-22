"""Business DNA API layer — SQLite mirror + file service."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import repositories as repo


class BusinessDnaApiService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.home = get_settings().home

    def save(self, data: dict, profile_id: Optional[str] = None) -> Dict[str, Any]:
        from services import business_dna_service as dna_svc
        from business_dna_schema.schema import BusinessDNA

        if profile_id:
            try:
                dna_svc.load_profile(profile_id, home=self.home)
                profile = dna_svc.update_profile(profile_id, data, home=self.home)
            except FileNotFoundError:
                payload = dict(data)
                payload["profile_id"] = profile_id
                profile = dna_svc.create_profile(payload, home=self.home)
        else:
            profile = dna_svc.create_profile(data, home=self.home)

        repo.upsert_business_profile(
            self.db,
            profile.profile_id,
            profile.identity.business_name,
            profile.model_dump(mode="json"),
        )
        return {"profile_id": profile.profile_id, "name": profile.identity.business_name}

    def load(self, profile_id: str) -> Dict[str, Any]:
        from services import business_dna_service as dna_svc

        profile = dna_svc.load_profile(profile_id, home=self.home)
        return profile.model_dump(mode="json")

    def list_all(self) -> List[Dict[str, Any]]:
        from services import business_dna_service as dna_svc

        return [
            {
                "profile_id": p.profile_id,
                "business_name": p.identity.business_name,
                "updated_at": p.updated_at.isoformat(),
                "onboarding_complete": p.onboarding_complete,
            }
            for p in dna_svc.list_profiles(home=self.home)
        ]

    def ingest_memory(self, profile_id: str) -> Dict[str, Any]:
        from services import business_dna_service as dna_svc
        from services.memory.business_dna_ingest import ingest_business_dna
        from services.memory.hermes_dna_bridge import write_business_dna_memory

        profile = dna_svc.load_profile(profile_id, home=self.home)
        write_business_dna_memory(profile, home=self.home)

        try:
            count = ingest_business_dna(profile, _qdrant_client(), _embedder())
        except Exception as exc:
            count = 0
            return {
                "profile_id": profile_id,
                "chunks_ingested": count,
                "qdrant": "skipped",
                "error": str(exc),
                "memory_file": True,
            }

        return {"profile_id": profile_id, "chunks_ingested": count, "qdrant": "ok"}


def _qdrant_client():
    """Optional Qdrant client — raises if unavailable."""
    from qdrant_client import QdrantClient

    from app.config import get_settings

    settings = get_settings()
    kwargs: dict = {"url": settings.qdrant_url}
    if settings.qdrant_api_key:
        kwargs["api_key"] = settings.qdrant_api_key
    return QdrantClient(**kwargs)


def _embedder():
    """Lightweight hash embedder for dev when no model is configured."""
    class _HashEmbedder:
        def embed(self, texts):
            import hashlib

            out = []
            for t in texts:
                h = hashlib.sha256(t.encode()).digest()
                vec = [((h[i % len(h)] / 255.0) - 0.5) for i in range(384)]
                out.append(vec)
            return out

    return _HashEmbedder()

    def icp_summary(self, profile_id: str) -> str:
        from services.business_dna_service import generate_icp_summary

        return generate_icp_summary(profile_id, home=self.home)
