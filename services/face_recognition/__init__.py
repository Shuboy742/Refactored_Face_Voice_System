"""Face recognition package exports."""

from __future__ import annotations

from .config import FaceRecognitionConfig, get_default_config
from .database import DatabaseMatch, VectorDatabase
from .recognizer import (
    FaceRecognitionService,
    RecognitionMatch,
    RecognitionResult,
)

__all__ = [
    "FaceRecognitionConfig",
    "FaceRecognitionService",
    "RecognitionMatch",
    "RecognitionResult",
    "DatabaseMatch",
    "VectorDatabase",
    "get_default_config",
]
