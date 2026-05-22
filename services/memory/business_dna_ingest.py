"""Ingest Business DNA into Qdrant as chunked, embedded documents."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, List, Protocol, Sequence

from business_dna_schema.schema import BusinessDNA, DnaChunkType

COLLECTION_NAME = "luminara_business_dna"
DEFAULT_VECTOR_SIZE = 384


class EmbeddingModel(Protocol):
    """Embed a batch of texts into dense vectors."""

    def embed(self, texts: Sequence[str]) -> List[List[float]]: ...


@dataclass
class _DnaPoint:
    id: str
    vector: List[float]
    payload: dict


def _chunk_texts(profile: BusinessDNA) -> List[tuple[DnaChunkType, str]]:
    idn = profile.identity
    svc = profile.services
    icp = profile.icp
    voice = profile.brand_voice
    goals = profile.goals
    approval = profile.approval
    tools = profile.connected_tools

    identity = "\n".join(
        [
            f"Business: {idn.business_name}",
            f"Trading name: {idn.trading_name or idn.business_name}",
            f"Website: {idn.website}",
            f"Industry: {idn.industry}",
            f"Type: {idn.business_type}",
            f"Founded: {idn.founded_year or 'unknown'}",
            f"Locations: {', '.join(idn.locations_served)}",
            f"Primary market: {idn.primary_market}",
            f"GA4: {tools.ga4_property_id or 'n/a'}",
            f"Google Ads: {tools.google_ads_customer_id or 'n/a'}",
            f"Search Console: {tools.search_console_property or 'n/a'}",
            f"Email platform: {tools.email_platform or 'n/a'}",
            f"CRM: {tools.crm or 'n/a'}",
        ]
    )

    services = "\n".join(
        [
            f"Core services: {', '.join(svc.core_services)}",
            f"Flagship offer: {svc.flagship_offer}",
            f"Price range: {svc.price_range}",
            f"USP: {svc.unique_selling_point}",
        ]
    )

    icp_text = "\n".join(
        [
            f"Target industries: {', '.join(icp.target_industries)}",
            f"Business size: {icp.target_business_size}",
            f"Revenue band: {icp.target_revenue or 'n/a'}",
            f"Buyer roles: {', '.join(icp.target_roles)}",
            f"Pain points: {'; '.join(icp.pain_points)}",
            f"Trigger events: {'; '.join(icp.trigger_events)}",
            f"Geographic focus: {', '.join(icp.geographic_focus)}",
        ]
    )

    brand_voice = "\n".join(
        [
            f"Tone: {voice.tone}",
            f"Personality: {', '.join(voice.personality_words)}",
            f"Avoid words: {', '.join(voice.avoid_words)}",
            f"Sample tagline: {voice.sample_tagline or ''}",
        ]
    )

    goals_text = "\n".join(
        [
            f"Primary goal: {goals.primary_goal}",
            f"Monthly lead target: {goals.monthly_lead_target or 'n/a'}",
            f"Target CPL AUD: {goals.target_cpl or 'n/a'}",
            f"Target ROAS: {goals.target_roas or 'n/a'}",
            f"Key conversion: {goals.key_conversion_event}",
            f"Auto-approve reports: {approval.auto_approve_reports}",
            f"Require email approval: {approval.require_approval_for_emails}",
            f"Require ad change approval: {approval.require_approval_for_ad_changes}",
            f"Require content approval: {approval.require_approval_for_content_publish}",
            f"Approval contacts: {', '.join(approval.approval_contacts)}",
        ]
    )

    return [
        ("identity", identity),
        ("services", services),
        ("icp", icp_text),
        ("brand_voice", brand_voice),
        ("goals", goals_text),
    ]


def _point_id(profile_id: str, chunk_type: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"luminara:business-dna:{profile_id}:{chunk_type}"))


def _ensure_collection(qdrant_client: Any, vector_size: int, collection_name: str) -> None:
    if qdrant_client.collection_exists(collection_name):
        return
    if getattr(qdrant_client, "_is_mock", False):
        qdrant_client.create_collection(collection_name, type("VC", (), {"size": vector_size})())
        return
    try:
        from qdrant_client.models import Distance, VectorParams
    except ImportError as exc:
        raise ImportError(
            "qdrant-client is required for Business DNA ingestion. "
            "Install with: pip install 'qdrant-client>=1.12,<2'"
        ) from exc
    qdrant_client.create_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
    )


def _build_points(profile: BusinessDNA, vectors: List[List[float]], chunks: list) -> List[_DnaPoint]:
    updated_at = profile.updated_at.isoformat()
    points: List[_DnaPoint] = []
    for (chunk_type, text), vector in zip(chunks, vectors):
        points.append(
            _DnaPoint(
                id=_point_id(profile.profile_id, chunk_type),
                vector=vector,
                payload={
                    "profile_id": profile.profile_id,
                    "chunk_type": chunk_type,
                    "text": text,
                    "business_name": profile.identity.business_name,
                    "updated_at": updated_at,
                },
            )
        )
    return points


def _to_qdrant_points(points: List[_DnaPoint]) -> List[Any]:
    try:
        from qdrant_client.models import PointStruct
    except ImportError as exc:
        raise ImportError(
            "qdrant-client is required for Business DNA ingestion. "
            "Install with: pip install 'qdrant-client>=1.12,<2'"
        ) from exc
    return [
        PointStruct(id=p.id, vector=p.vector, payload=p.payload)
        for p in points
    ]


def ingest_business_dna(
    profile: BusinessDNA,
    qdrant_client: Any,
    embedding_model: EmbeddingModel,
    *,
    collection_name: str = COLLECTION_NAME,
) -> int:
    """Chunk, embed, and upsert Business DNA. Returns number of points written."""
    chunks = _chunk_texts(profile)
    texts = [text for _, text in chunks]
    vectors = embedding_model.embed(texts)
    if not vectors:
        return 0
    vector_size = len(vectors[0])
    _ensure_collection(qdrant_client, vector_size, collection_name)

    points = _build_points(profile, vectors, chunks)
    qdrant_points = points
    if not getattr(qdrant_client, "_is_mock", False):
        qdrant_points = _to_qdrant_points(points)

    qdrant_client.upsert(collection_name=collection_name, points=qdrant_points)
    return len(points)


def retrieve_relevant_dna(
    query: str,
    profile_id: str,
    qdrant_client: Any,
    embedding_model: EmbeddingModel,
    *,
    collection_name: str = COLLECTION_NAME,
    limit: int = 3,
) -> List[str]:
    """Semantic search over DNA chunks for a profile. Returns chunk text bodies."""
    if not qdrant_client.collection_exists(collection_name):
        return []

    vectors = embedding_model.embed([query])
    if not vectors:
        return []

    query_filter: Any = None
    if not getattr(qdrant_client, "_is_mock", False):
        try:
            from qdrant_client.models import FieldCondition, Filter, MatchValue
        except ImportError as exc:
            raise ImportError(
                "qdrant-client is required for Business DNA retrieval. "
                "Install with: pip install 'qdrant-client>=1.12,<2'"
            ) from exc
        query_filter = Filter(
            must=[FieldCondition(key="profile_id", match=MatchValue(value=profile_id))]
        )
    else:
        query_filter = type("QF", (), {"must": [type("M", (), {"match": type("V", (), {"value": profile_id})()})()]})()

    results = qdrant_client.search(
        collection_name=collection_name,
        query_vector=vectors[0],
        query_filter=query_filter,
        limit=limit,
    )
    texts: List[str] = []
    for hit in results:
        payload = hit.payload or {}
        text = payload.get("text")
        if isinstance(text, str) and text.strip():
            texts.append(text.strip())
    return texts


class _HashEmbeddingModel:
    """Deterministic tiny embeddings for tests (no external API)."""

    def __init__(self, dim: int = DEFAULT_VECTOR_SIZE) -> None:
        self.dim = dim

    def embed(self, texts: Sequence[str]) -> List[List[float]]:
        import hashlib
        import math

        out: List[List[float]] = []
        for text in texts:
            digest = hashlib.sha256(text.encode("utf-8")).digest()
            raw = [digest[i % len(digest)] / 255.0 for i in range(self.dim)]
            norm = math.sqrt(sum(x * x for x in raw)) or 1.0
            out.append([x / norm for x in raw])
        return out
