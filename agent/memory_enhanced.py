"""Vector memory layer — hybrid retrieval alongside MEMORY.md / USER.md."""

from __future__ import annotations

import logging
import math
import re
import sqlite3
import struct
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS memory_vectors (
    id TEXT PRIMARY KEY,
    content TEXT NOT NULL,
    embedding BLOB,
    category TEXT,
    importance REAL DEFAULT 0.5,
    created_at TEXT NOT NULL,
    last_accessed TEXT,
    access_count INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_memory_vectors_category ON memory_vectors(category);
CREATE INDEX IF NOT EXISTS idx_memory_vectors_importance ON memory_vectors(importance);
CREATE INDEX IF NOT EXISTS idx_memory_vectors_created ON memory_vectors(created_at);
"""

_VALID_CATEGORIES = frozenset(
    {"user_pref", "project", "fact", "skill_hint", "general"}
)
_ENCODER_LOCK = threading.Lock()
_ENCODER = None  # SentenceTransformer | False | None
_ENCODER_UNAVAILABLE = object()

_INSTANCE_LOCK = threading.Lock()
_INSTANCE: Optional["VectorMemory"] = None


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _db_path() -> Path:
    return get_hermes_home() / "state.db"


def _is_enabled() -> bool:
    try:
        from hermes_cli.config import load_config

        cfg = load_config() or {}
        mem = cfg.get("memory", {}) if isinstance(cfg, dict) else {}
        return bool(mem.get("vector_memory_enabled", True))
    except Exception:
        return True


def _get_encoder():
    """Lazy-load sentence-transformers; return None if unavailable."""
    global _ENCODER
    with _ENCODER_LOCK:
        if _ENCODER is _ENCODER_UNAVAILABLE:
            return None
        if _ENCODER is not None:
            return _ENCODER
        try:
            from sentence_transformers import SentenceTransformer

            _ENCODER = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
            logger.info("Vector memory: loaded embedding model all-MiniLM-L6-v2")
        except Exception as exc:
            logger.debug("Vector memory: embeddings unavailable (%s)", exc)
            _ENCODER = _ENCODER_UNAVAILABLE
            return None
        return _ENCODER


def _serialize_embedding(values: Sequence[float]) -> bytes:
    return struct.pack(f"{len(values)}f", *values)


def _deserialize_embedding(blob: bytes) -> List[float]:
    count = len(blob) // 4
    return list(struct.unpack(f"{count}f", blob))


def _cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _text_relevance(query: str, content: str) -> float:
    q_tokens = {t for t in re.findall(r"[a-z0-9]{3,}", query.lower())}
    if not q_tokens:
        return 0.0
    c_lower = content.lower()
    hits = sum(1 for t in q_tokens if t in c_lower)
    return hits / len(q_tokens)


class VectorMemory:
    """SQLite vector store in state.db (additive to flat-file memory)."""

    def __init__(self, db_path: Optional[Path] = None, *, enabled: bool = True) -> None:
        self.db_path = Path(db_path) if db_path else _db_path()
        self.enabled = enabled
        self._lock = threading.RLock()
        if self.enabled:
            self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), timeout=30)
        conn.row_factory = sqlite3.Row
        try:
            from hermes_state import apply_wal_with_fallback

            apply_wal_with_fallback(conn, db_label="state.db")
        except Exception:
            conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_schema(self) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.executescript(_SCHEMA_SQL)
                conn.commit()

    def _embed(self, text: str) -> Optional[bytes]:
        encoder = _get_encoder()
        if encoder is None:
            return None
        try:
            vec = encoder.encode(text, normalize_embeddings=True)
            values = vec.tolist() if hasattr(vec, "tolist") else list(vec)
            return _serialize_embedding(values)
        except Exception as exc:
            logger.debug("Vector memory embed failed: %s", exc)
            return None

    def add_memory(
        self,
        content: str,
        category: str = "fact",
        importance: float = 0.5,
    ) -> str:
        """Store a memory row; returns id."""
        if not self.enabled:
            return ""
        text = str(content or "").strip()
        if not text:
            return ""
        cat = str(category or "fact").strip().lower()
        if cat not in _VALID_CATEGORIES:
            cat = "general"
        imp = max(0.0, min(1.0, float(importance)))
        row_id = str(uuid.uuid4())
        now = _utc_now_iso()
        blob = self._embed(text)
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO memory_vectors (
                        id, content, embedding, category, importance,
                        created_at, last_accessed, access_count
                    ) VALUES (?, ?, ?, ?, ?, ?, NULL, 0)
                    """,
                    (row_id, text, blob, cat, imp, now),
                )
                conn.commit()
        return row_id

    def retrieve_relevant(
        self,
        query: str,
        top_k: int = 5,
        *,
        category: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Return top memories by vector similarity or text relevance."""
        if not self.enabled:
            return []
        query = str(query or "").strip()
        if not query:
            return []
        top_k = max(1, min(int(top_k), 50))

        query_blob = self._embed(query)
        query_vec = (
            _deserialize_embedding(query_blob) if query_blob else None
        )

        with self._lock:
            with self._connect() as conn:
                if category:
                    rows = conn.execute(
                        """
                        SELECT * FROM memory_vectors
                        WHERE category = ?
                        ORDER BY importance DESC, created_at DESC
                        LIMIT 500
                        """,
                        (category,),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """
                        SELECT * FROM memory_vectors
                        ORDER BY importance DESC, created_at DESC
                        LIMIT 500
                        """
                    ).fetchall()

        scored: List[tuple[float, sqlite3.Row]] = []
        for row in rows:
            imp = float(row["importance"] or 0.5)
            if query_vec and row["embedding"]:
                vec = _deserialize_embedding(row["embedding"])
                score = _cosine_similarity(query_vec, vec) * (0.5 + imp * 0.5)
            else:
                score = _text_relevance(query, row["content"]) * (0.5 + imp * 0.5)
            if score > 0:
                scored.append((score, row))

        scored.sort(key=lambda x: x[0], reverse=True)
        results: List[Dict[str, Any]] = []
        now = _utc_now_iso()
        for score, row in scored[:top_k]:
            item = dict(row)
            item["score"] = round(score, 4)
            results.append(item)
            with self._lock:
                with self._connect() as conn:
                    conn.execute(
                        """
                        UPDATE memory_vectors
                        SET last_accessed = ?,
                            access_count = COALESCE(access_count, 0) + 1
                        WHERE id = ?
                        """,
                        (now, row["id"]),
                    )
                    conn.commit()
        return results

    def decay_old_memories(self, inactive_days: int = 30) -> int:
        """Reduce importance for memories not accessed in ``inactive_days``."""
        if not self.enabled:
            return 0
        cutoff = (
            datetime.now(timezone.utc) - timedelta(days=max(1, inactive_days))
        ).replace(microsecond=0).isoformat()
        with self._lock:
            with self._connect() as conn:
                cur = conn.execute(
                    """
                    UPDATE memory_vectors
                    SET importance = MAX(0.05, COALESCE(importance, 0.5) * 0.85)
                    WHERE (
                        (last_accessed IS NOT NULL AND last_accessed < ?)
                        OR (
                            (last_accessed IS NULL OR last_accessed = '')
                            AND created_at < ?
                        )
                    )
                    AND COALESCE(importance, 0.5) > 0.05
                    """,
                    (cutoff, cutoff),
                )
                conn.commit()
                return cur.rowcount

    def format_retrieval_block(self, query: str, top_k: int = 5) -> Optional[str]:
        """Format retrieved memories for injection (optional, non-cached use)."""
        hits = self.retrieve_relevant(query, top_k=top_k)
        if not hits:
            return None
        lines = ["RELEVANT MEMORIES (vector retrieval):"]
        for hit in hits:
            cat = hit.get("category") or "fact"
            lines.append(f"- [{cat}] {hit['content']}")
        return "\n".join(lines)


def get_vector_memory() -> Optional[VectorMemory]:
    """Process-wide VectorMemory singleton (disabled via config)."""
    global _INSTANCE
    if not _is_enabled():
        return None
    with _INSTANCE_LOCK:
        if _INSTANCE is None:
            _INSTANCE = VectorMemory(enabled=True)
        return _INSTANCE


def sync_memory_add_to_vectors(
    content: str,
    *,
    target: str = "memory",
    importance: float = 0.5,
) -> None:
    """Best-effort mirror of a flat-file memory add into vector storage."""
    vm = get_vector_memory()
    if not vm:
        return
    category = "user_pref" if target == "user" else "fact"
    try:
        vm.add_memory(content, category=category, importance=importance)
    except Exception as exc:
        logger.debug("Vector memory sync skipped: %s", exc)


def vector_memory_status() -> Dict[str, Any]:
    """Diagnostics: embedding availability + row count."""
    vm = get_vector_memory()
    if not vm:
        return {"enabled": False}
    encoder = _get_encoder()
    count = 0
    try:
        with vm._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM memory_vectors").fetchone()[0]
    except Exception:
        pass
    return {
        "enabled": True,
        "embeddings": encoder is not None,
        "count": count,
    }
