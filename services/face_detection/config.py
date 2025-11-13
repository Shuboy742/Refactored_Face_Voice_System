"""Configuration helpers for the face detection service."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import cv2


BASE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH = Path("/home/stark/EdgeTTSNeerja_FaceYOLO_System/Models/Face_Models/Face_Detect_best.pt")


@dataclass(frozen=True)
class FaceDetectionConfig:
    """Configuration options for :class:`FaceDetectionService`."""

    model_path: Path = DEFAULT_MODEL_PATH
    confidence_threshold: float = 0.3
    fast_mode_image_size: int = 320
    accuracy_mode_image_size: int = 640
    max_detections: int = 20
    min_box_area: int = 400
    min_box_size: int = 20
    cascade_model: Optional[Path] = None
    use_gpu: bool = True

    def ensure_paths(self) -> "FaceDetectionConfig":
        """Return a config with absolute, existing paths where possible."""
        cascade_model = self.cascade_model
        if cascade_model is None:
            cascade_model = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        return FaceDetectionConfig(
            model_path=self.model_path,
            confidence_threshold=self.confidence_threshold,
            fast_mode_image_size=self.fast_mode_image_size,
            accuracy_mode_image_size=self.accuracy_mode_image_size,
            max_detections=self.max_detections,
            min_box_area=self.min_box_area,
            min_box_size=self.min_box_size,
            cascade_model=cascade_model,
            use_gpu=self.use_gpu,
        )


# The import depends on OpenCV resources, so perform it lazily
def get_default_config() -> FaceDetectionConfig:
    """Return a copy of the default configuration with validated paths."""
    config = FaceDetectionConfig()
    return config.ensure_paths()
