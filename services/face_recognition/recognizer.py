"""Standalone face recognition service using FaceNet and Pinecone."""

from __future__ import annotations

import logging
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, TypedDict, Union

import json

import numpy as np
import torch
import torchvision.transforms as transforms
from facenet_pytorch import InceptionResnetV1
from PIL import Image

from .config import FaceRecognitionConfig, get_default_config
from .database import DatabaseMatch, VectorDatabase

logger = logging.getLogger(__name__)


class RecognitionMatch(TypedDict, total=False):
    person_id: str
    name: Optional[str]
    confidence: float
    metadata: Dict[str, Any]


class RecognitionResult(TypedDict, total=False):
    person_id: str
    name: Optional[str]
    confidence: float
    embedding: List[float]
    match_source: str
    metadata: Dict[str, Any]


class FaceRecognitionService:
    """Service responsible for face embeddings and identification."""

    def __init__(
        self,
        config: Optional[Union[FaceRecognitionConfig, Dict[str, Any]]] = None,
        database: Optional[VectorDatabase] = None,
    ) -> None:
        self.config = self._resolve_config(config)
        self.device = torch.device("cpu")
        self.database = database or VectorDatabase(self.config)
        self._metadata_path = Path("enrolled_faces/metadata.json")
        self._metadata_cache: Dict[str, Any] = {}
        self._metadata_mtime: float = 0.0
        self.facenet_model: Optional[InceptionResnetV1] = None
        self.preprocess = None
        self.setup()

    def _resolve_config(
        self, config: Optional[Union[FaceRecognitionConfig, Dict[str, Any]]]
    ) -> FaceRecognitionConfig:
        if config is None:
            return get_default_config()
        if isinstance(config, FaceRecognitionConfig):
            return config
        merged = asdict(get_default_config())
        merged.update(config)
        return FaceRecognitionConfig(**merged)

    def setup(self) -> None:
        self.device = self._select_device()
        self.facenet_model = self._load_facenet_model()
        self.preprocess = self._build_preprocess()
        self.database.connect()

    def cleanup(self) -> None:
        if self.facenet_model is not None:
            self.facenet_model = None
        if self.device.type == "cuda":  # pragma: no cover - GPU only
            torch.cuda.empty_cache()

    def default_config(self) -> FaceRecognitionConfig:
        return get_default_config()

    def process(self, face_image: np.ndarray) -> RecognitionResult:
        return self.recognize(face_image)

    def recognize(self, face_image: np.ndarray) -> RecognitionResult:
        embedding = self.get_embedding(face_image)
        if embedding is None:
            return self._unknown_result([])

        matches = self.database.query(embedding, top_k=self.config.top_k)
        result = self._evaluate_matches(embedding, matches)
        return result

    def recognize_embedding(self, embedding: np.ndarray) -> RecognitionResult:
        if embedding is None:
            return self._unknown_result([])
        matches = self.database.query(embedding, top_k=self.config.top_k)
        return self._evaluate_matches(embedding, matches)

    def enroll_embedding(
        self,
        person_id: str,
        embedding: np.ndarray,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.database.upsert(person_id, embedding, metadata)

    def get_embedding(self, face_image: np.ndarray) -> Optional[np.ndarray]:
        if face_image is None or face_image.size == 0:
            return None
        if self.facenet_model is None or self.preprocess is None:
            logger.error("Face recognition model not initialised")
            return None

        try:
            if face_image.ndim == 2:
                face_image = np.stack([face_image] * 3, axis=-1)
            face_rgb = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
            face_pil = Image.fromarray(face_rgb)
            face_tensor = self.preprocess(face_pil).unsqueeze(0).to(self.device)
            with torch.no_grad():
                embedding = self.facenet_model(face_tensor)
                embedding = embedding.cpu().numpy()[0]
            if self.device.type == "cuda":  # pragma: no cover - GPU only
                torch.cuda.empty_cache()
            return embedding
        except Exception as exc:
            logger.error("Failed to compute embedding: %s", exc)
            if self.device.type == "cuda":  # pragma: no cover - GPU only
                torch.cuda.empty_cache()
            return None

    def _select_device(self) -> torch.device:
        if self.config.enable_gpu and torch.cuda.is_available():
            device = torch.device("cuda")
            logger.info("FaceRecognitionService using GPU: %s", torch.cuda.get_device_name(0))
            return device
        logger.info("FaceRecognitionService using CPU")
        return torch.device("cpu")

    def _load_facenet_model(self) -> Optional[InceptionResnetV1]:
        try:
            model = InceptionResnetV1(pretrained="vggface2").eval().to(self.device)
            if self.device.type == "cuda":  # pragma: no cover - GPU only
                dummy_input = torch.randn(1, 3, 160, 160).to(self.device)
                with torch.no_grad():
                    _ = model(dummy_input)
            logger.info("FaceRecognitionService model loaded")
            return model
        except Exception as exc:
            logger.error("Failed to load FaceNet model: %s", exc)
            return None

    def _build_preprocess(self):
        return transforms.Compose(
            [
                transforms.Resize((160, 160)),
                transforms.ToTensor(),
                transforms.Normalize([0.5] * 3, [0.5] * 3),
            ]
        )

    def _evaluate_matches(
        self,
        embedding: np.ndarray,
        matches: List[DatabaseMatch],
    ) -> RecognitionResult:
        if not matches:
            return self._unknown_result(embedding)

        best_match = matches[0]
        second_match = matches[1] if len(matches) > 1 else None
        metadata = best_match.metadata or {}
        person_name = metadata.get("name")
        threshold = self._threshold_for_person(best_match.id, metadata, person_name)
        margin = self.config.margin_threshold

        has_clear_winner = True
        if second_match is not None:
            score_margin = best_match.score - second_match.score
            if score_margin < margin:
                has_clear_winner = False
                logger.debug(
                    "Ambiguous recognition: margin %.3f below threshold %.3f",
                    score_margin,
                    margin,
                )

        if best_match.score >= threshold and has_clear_winner:
            metadata = best_match.metadata or {}
            result: RecognitionResult = {
                "person_id": best_match.id,
                "name": metadata.get("name"),
                "confidence": best_match.score,
                "embedding": embedding.tolist(),
                "match_source": "database",
                "metadata": metadata,
            }
            return result

        return self._unknown_result(embedding)

    def _unknown_result(self, embedding: Union[np.ndarray, List[float]]) -> RecognitionResult:
        if isinstance(embedding, np.ndarray):
            embedding_list = embedding.tolist()
        else:
            embedding_list = list(embedding) if embedding else []
        return {
            "person_id": "unknown",
            "name": None,
            "confidence": 0.0,
            "embedding": embedding_list,
            "match_source": "new",
            "metadata": {},
        }

    def _threshold_for_person(
        self,
        person_id: Optional[str],
        metadata: Dict[str, Any],
        name: Optional[str],
    ) -> float:
        threshold = self._extract_threshold(metadata.get("confidence_threshold"))
        if threshold is not None:
            return threshold

        if person_id:
            local_meta = self._lookup_local_metadata(person_id)
            if local_meta:
                threshold = self._extract_threshold(local_meta.get("confidence_threshold"))
                if threshold is not None:
                    return threshold

        return self._threshold_for_name(name)

    def _threshold_for_name(self, name: Optional[str]) -> float:
        if not name:
            return self.config.recognition_threshold
        lowered = name.lower()
        for key, threshold in self.config.special_thresholds.items():
            if key in lowered:
                return threshold
        return self.config.recognition_threshold

    def _lookup_local_metadata(self, person_id: str) -> Optional[Dict[str, Any]]:
        metadata = self._get_local_metadata()
        if not metadata:
            return None
        record = metadata.get(person_id)
        if isinstance(record, dict):
            return record
        return None

    def _get_local_metadata(self) -> Dict[str, Any]:
        path = self._metadata_path
        try:
            mtime = path.stat().st_mtime
        except FileNotFoundError:
            if self._metadata_cache:
                self._metadata_cache = {}
                self._metadata_mtime = 0.0
            return self._metadata_cache

        if mtime != self._metadata_mtime:
            try:
                with path.open("r", encoding="utf-8") as fh:
                    self._metadata_cache = json.load(fh)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to load local face metadata: %s", exc)
                self._metadata_cache = {}
            self._metadata_mtime = mtime
        return self._metadata_cache

    @staticmethod
    def _extract_threshold(value: Any) -> Optional[float]:
        if value is None:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None


# Late import required to avoid circular dependency with OpenCV
import cv2  # noqa: E402  (imports at end to keep module lightweight)
