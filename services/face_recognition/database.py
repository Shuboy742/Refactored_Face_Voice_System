"""Vector database abstraction for the face recognition service."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

try:
    from pinecone import Pinecone, ServerlessSpec
except ImportError:  # pragma: no cover - handled gracefully in runtime
    Pinecone = None  # type: ignore
    ServerlessSpec = None  # type: ignore

from .config import FaceRecognitionConfig

logger = logging.getLogger(__name__)


@dataclass
class DatabaseMatch:
    """Result entry returned from the vector database."""

    id: str
    score: float
    metadata: Dict[str, Any]


class VectorDatabase:
    """Wrapper around Pinecone (or compatible) vector database."""

    def __init__(self, config: FaceRecognitionConfig):
        self.config = config
        self.client: Optional[Pinecone] = None
        self.index = None

    @property
    def is_available(self) -> bool:
        return self.index is not None

    def connect(self) -> None:
        if not self.config.pinecone_api_key:
            logger.warning("Vector database disabled: missing PINECONE_API_KEY")
            return
        if Pinecone is None:
            logger.error("Pinecone package is not installed. Run 'pip install pinecone-client'.")
            return
        try:
            self.client = Pinecone(api_key=self.config.pinecone_api_key)
            self._ensure_index()
            logger.info("Vector database connected (index: %s)", self.config.index_name)
        except Exception as exc:  # pragma: no cover - runtime path
            logger.error("Failed to connect to Pinecone: %s", exc)
            self.client = None
            self.index = None

    def _ensure_index(self) -> None:
        if self.client is None:
            return
        existing = {idx.name for idx in self.client.list_indexes()}
        if self.config.index_name not in existing:
            logger.info("Creating Pinecone index %s", self.config.index_name)
            self.client.create_index(
                name=self.config.index_name,
                dimension=self.config.embedding_dim,
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region=self.config.pinecone_environment),
            )
        self.index = self.client.Index(self.config.index_name)

    def upsert(self, vector_id: str, embedding: Iterable[float], metadata: Optional[Dict[str, Any]] = None) -> None:
        if not self.is_available:
            logger.debug("Vector upsert skipped: database unavailable")
            return
        vector = [float(x) for x in embedding]
        self.index.upsert(vectors=[(vector_id, vector, metadata or {})])

    def query(self, embedding: Iterable[float], top_k: Optional[int] = None) -> List[DatabaseMatch]:
        if not self.is_available:
            return []
        try:
            vector = [float(x) for x in embedding]
            response = self.index.query(
                vector=vector,
                top_k=top_k or self.config.top_k,
                include_metadata=True,
            )
        except Exception as exc:
            logger.error("Vector query failed: %s", exc)
            return []
        matches = []
        for match in response.get("matches", []) or []:
            matches.append(
                DatabaseMatch(
                    id=match.get("id"),
                    score=float(match.get("score", 0.0)),
                    metadata=match.get("metadata", {}) or {},
                )
            )
        return matches

    def delete(self, vector_id: str) -> None:
        if not self.is_available:
            return
        self.index.delete(ids=[vector_id])

    def fetch(self, vector_id: str) -> Optional[Dict[str, Any]]:
        if not self.is_available:
            return None
        try:
            response = self.index.fetch(ids=[vector_id])
            if isinstance(response, dict):
                payload = response
            elif hasattr(response, "to_dict"):
                payload = response.to_dict()
            else:
                payload = {
                    "vectors": getattr(response, "vectors", {}),
                }
            vectors = payload.get("vectors", {}) or {}
            record = vectors.get(vector_id)
            if not record:
                return None
            metadata = record.get("metadata") or {}
            return {
                "id": vector_id,
                "metadata": metadata,
                "values": record.get("values"),
            }
        except Exception as exc:
            logger.error("Vector fetch failed: %s", exc)
            return None

    def clear(self) -> None:
        if not self.is_available:
            return
        self.index.delete(delete_all=True)

    def describe(self) -> Dict[str, Any]:
        if not self.is_available:
            return {}
        try:
            stats = self.index.describe_index_stats()
            if isinstance(stats, dict):
                return stats
            return {
                "total_vector_count": getattr(stats, "total_vector_count", 0),
            }
        except Exception as exc:
            logger.error("Vector describe failed: %s", exc)
            return {}
