"""Tests for Business DNA Qdrant ingestion (in-memory mock)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from services.memory.business_dna_ingest import (
    COLLECTION_NAME,
    _HashEmbeddingModel,
    ingest_business_dna,
    retrieve_relevant_dna,
)
from tests.fixtures.business_dna_luminara import LUMINARA_DIGITAL_DNA


class _MockQdrant:
    """Minimal in-memory Qdrant stand-in for unit tests."""

    _is_mock = True

    def __init__(self) -> None:
        self.collections: Dict[str, Dict[str, Any]] = {}

    def collection_exists(self, name: str) -> bool:
        return name in self.collections

    def create_collection(self, collection_name: str, vectors_config: Any) -> None:
        self.collections[collection_name] = {
            "size": vectors_config.size,
            "points": {},
        }

    def upsert(self, collection_name: str, points: List[Any]) -> None:
        store = self.collections[collection_name]["points"]
        for point in points:
            store[point.id] = point

    def search(
        self,
        collection_name: str,
        query_vector: List[float],
        query_filter: Any,
        limit: int = 3,
    ) -> List[Any]:
        store = self.collections[collection_name]["points"]
        profile_id = query_filter.must[0].match.value

        class _Hit:
            def __init__(self, payload: dict, score: float) -> None:
                self.payload = payload
                self.score = score

        hits = []
        for point in store.values():
            if point.payload.get("profile_id") != profile_id:
                continue
            # cosine similarity proxy
            dot = sum(a * b for a, b in zip(query_vector, point.vector))
            hits.append(_Hit(point.payload, dot))
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:limit]


def test_ingest_writes_five_chunks():
    client = _MockQdrant()
    embedder = _HashEmbeddingModel(dim=32)
    count = ingest_business_dna(LUMINARA_DIGITAL_DNA, client, embedder)
    assert count == 5
    assert client.collection_exists(COLLECTION_NAME)
    assert len(client.collections[COLLECTION_NAME]["points"]) == 5


def test_retrieve_relevant_dna_filters_by_profile():
    client = _MockQdrant()
    embedder = _HashEmbeddingModel(dim=32)
    ingest_business_dna(LUMINARA_DIGITAL_DNA, client, embedder)

    results = retrieve_relevant_dna(
        "allied health pain points outreach",
        LUMINARA_DIGITAL_DNA.profile_id,
        client,
        embedder,
        limit=2,
    )
    assert len(results) >= 1
    assert any("Pain points" in t or "Target industries" in t for t in results)


def test_retrieve_empty_when_no_collection():
    client = _MockQdrant()
    embedder = _HashEmbeddingModel(dim=32)
    assert (
        retrieve_relevant_dna("test", LUMINARA_DIGITAL_DNA.profile_id, client, embedder)
        == []
    )
