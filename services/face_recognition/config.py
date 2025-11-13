"""Configuration helpers for the face recognition service."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class FaceRecognitionConfig:
    """Runtime configuration for :class:`FaceRecognitionService`."""

    pinecone_api_key: str
    pinecone_environment: str = "us-east-1"
    index_name: str = "face-embeddings"
    embedding_dim: int = 512
    top_k: int = 5
    recognition_threshold: float = 0.55
    margin_threshold: float = 0.02
    enable_gpu: bool = True

    def overridden(self, overrides: Dict[str, Any]) -> "FaceRecognitionConfig":
        data = {**self.__dict__, **overrides}
        return FaceRecognitionConfig(**data)


def get_default_config() -> FaceRecognitionConfig:
    return FaceRecognitionConfig(
        pinecone_api_key=os.getenv("PINECONE_API_KEY", ""),
        pinecone_environment=os.getenv("PINECONE_ENVIRONMENT", "us-east-1"),
        index_name=os.getenv("PINECONE_INDEX_NAME", "face-embeddings"),
        embedding_dim=int(os.getenv("EMBEDDING_DIM", "512")),
        top_k=int(os.getenv("PINECONE_TOP_K", "5")),
        recognition_threshold=float(os.getenv("RECOGNITION_THRESHOLD", "0.55")),
        margin_threshold=float(os.getenv("RECOGNITION_MARGIN", "0.02")),
        enable_gpu=os.getenv("ENABLE_GPU", "1") not in {"0", "false", "False"},
    )
