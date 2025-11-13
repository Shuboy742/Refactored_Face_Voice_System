"""Face detection service built on YOLOv8."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, Iterable, List, Optional, Union

import cv2
import numpy as np
import torch
from ultralytics import YOLO

from .config import FaceDetectionConfig, get_default_config

DetectedFace = Dict[str, Any]
FaceDetectionResult = Dict[str, List[DetectedFace]]


class FaceDetectionService:
    """Wrapper around YOLOv8 model to produce structured face detections."""

    def __init__(
        self,
        config: Union[FaceDetectionConfig, Dict[str, Any], None] = None,
    ) -> None:
        base_cfg = get_default_config()
        if isinstance(config, FaceDetectionConfig):
            cfg = config.ensure_paths()
        elif isinstance(config, dict):
            merged = {**asdict(base_cfg), **config}
            cfg = FaceDetectionConfig(**merged).ensure_paths()
        else:
            cfg = base_cfg

        self.config = cfg
        self.device = 0 if cfg.use_gpu and torch.cuda.is_available() else "cpu"

        model_path = str(cfg.model_path)
        self.model = YOLO(model_path)

        if self.device != "cpu":
            self.model.to(self.device)

    def detect(
        self,
        image: np.ndarray,
        *,
        fast_mode: bool = False,
        confidence_threshold: Optional[float] = None,
    ) -> FaceDetectionResult:
        if image is None:
            raise ValueError("image must be a valid numpy array")

        conf = confidence_threshold or self.config.confidence_threshold
        imgsz = (
            self.config.fast_mode_image_size if fast_mode else self.config.accuracy_mode_image_size
        )

        results = self.model.predict(
            source=image,
            imgsz=imgsz,
            conf=conf,
            device=self.device,
            verbose=False,
        )

        faces: List[DetectedFace] = []

        if not results:
            return {"faces": faces}

        result = results[0]
        if not hasattr(result, "boxes") or result.boxes is None:
            return {"faces": faces}

        boxes_xyxy = result.boxes.xyxy.cpu().numpy() if result.boxes.xyxy is not None else np.empty((0, 4))
        confidences = (
            result.boxes.conf.cpu().numpy()
            if result.boxes.conf is not None
            else np.empty((boxes_xyxy.shape[0],), dtype="float32")
        )

        image_h, image_w = image.shape[:2]

        for idx, (box, score) in enumerate(zip(boxes_xyxy, confidences)):
            x1, y1, x2, y2 = box
            x1, y1 = int(max(0, x1)), int(max(0, y1))
            x2, y2 = int(min(image_w, x2)), int(min(image_h, y2))
            w = x2 - x1
            h = y2 - y1

            if w < self.config.min_box_size or h < self.config.min_box_size:
                continue
            if w * h < self.config.min_box_area:
                continue

            faces.append(
                {
                    "bbox": [x1, y1, w, h],
                    "confidence": float(score),
                    "index": idx,
                    "center": [x1 + w // 2, y1 + h // 2],
                }
            )

        return {"faces": faces}


__all__ = [
    "DetectedFace",
    "FaceDetectionResult",
    "FaceDetectionService",
    "FaceDetectionConfig",
    "get_default_config",
]
