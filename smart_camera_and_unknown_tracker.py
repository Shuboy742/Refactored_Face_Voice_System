"""Utility helpers for smart camera selection and unknown face tracking."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from typing import Callable, Iterable

import cv2


logger = logging.getLogger(__name__)

UNKNOWN_TRACKING_FILE = "data/unknown_tracking.json"


# ---------------------------------------------------------------------------
# Smart camera selection
# ---------------------------------------------------------------------------


def get_available_camera(preferred_index: int = 2, fallback_index: int = 0) -> int:
    """Return the camera index to use, honouring optional env override."""

    override_value = os.getenv("CAMERA_INDEX_OVERRIDE")
    if override_value is not None:
        try:
            override_index = int(override_value)
            cap = cv2.VideoCapture(override_index)
            if cap.isOpened():
                logger.info(
                    "Using camera override from env (CAMERA_INDEX_OVERRIDE=%s)",
                    override_index,
                )
                cap.release()
                return override_index
            logger.warning(
                "Camera index %s from CAMERA_INDEX_OVERRIDE not available; falling back to auto-detect",
                override_index,
            )
            cap.release()
        except ValueError:
            logger.warning(
                "Invalid CAMERA_INDEX_OVERRIDE value '%s'. Expected integer. Falling back to auto-detect",
                override_value,
            )

    cap = cv2.VideoCapture(preferred_index)
    if cap.isOpened():
        logger.info("Using external camera (preferred index %s)", preferred_index)
        cap.release()
        return preferred_index
    cap.release()

    logger.warning(
        "Preferred external camera (index %s) not found. Using fallback index %s",
        preferred_index,
        fallback_index,
    )
    return fallback_index


# ---------------------------------------------------------------------------
# Unknown face daily tracking
# ---------------------------------------------------------------------------


def _get_face_hash(embedding: Iterable[float]) -> str:
    emb_str = ",".join(str(round(float(x), 5)) for x in embedding)
    return hashlib_md5(emb_str)


def hashlib_md5(value: str) -> str:
    import hashlib

    return hashlib.md5(value.encode()).hexdigest()


def _ensure_directory(path: str) -> None:
    directory = os.path.dirname(path)
    if directory and not os.path.exists(directory):
        os.makedirs(directory, exist_ok=True)


def _load_tracking_data(file_path: str = UNKNOWN_TRACKING_FILE) -> dict:
    _ensure_directory(file_path)
    if not os.path.exists(file_path):
        return {}

    try:
        with open(file_path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except json.JSONDecodeError:
        logger.warning("Unknown tracking file malformed. Resetting for today.")
        return {}


def _save_tracking_data(data: dict, file_path: str = UNKNOWN_TRACKING_FILE) -> None:
    _ensure_directory(file_path)
    with open(file_path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=4)


def cleanup_tracking_data(file_path: str = UNKNOWN_TRACKING_FILE) -> None:
    today = datetime.now().strftime("%Y-%m-%d")
    data = _load_tracking_data(file_path)

    if list(data.keys()) == [today]:
        return

    _save_tracking_data({today: []}, file_path)
    logger.info("Reset unknown visitor tracking for new day (%s)", today)


def handle_unknown_face(
    embedding: Iterable[float],
    voice_callback: Callable[[str], bool | None],
    detection_id: str | None = None,
    file_path: str = UNKNOWN_TRACKING_FILE,
) -> bool:
    """
    Decide whether to greet an unknown face once per day.

    Returns True if the voice callback triggered a greeting, False otherwise.
    """

    today = datetime.now().strftime("%Y-%m-%d")
    data = _load_tracking_data(file_path)

    face_hash = _get_face_hash(embedding)
    callback_detection_id = detection_id or f"unknown_{face_hash[:12]}"

    greeted_today = face_hash in data.get(today, [])
    if greeted_today:
        logger.debug("Unknown face %s already greeted today", callback_detection_id)
        return False

    try:
        result = voice_callback(callback_detection_id)
    except Exception as exc:  # noqa: BLE001
        logger.error("Voice callback for unknown visitor failed: %s", exc)
        return False

    if result:
        data.setdefault(today, []).append(face_hash)
        _save_tracking_data(data, file_path)
        logger.info(
            "Recorded unknown visitor %s as greeted for %s",
            callback_detection_id,
            today,
        )
        return True

    return False


# ---------------------------------------------------------------------------
# Composite initialisation helper
# ---------------------------------------------------------------------------


def init_smart_features() -> int:
    """Initialise daily tracking and determine camera index."""

    cleanup_tracking_data()
    return get_available_camera()

