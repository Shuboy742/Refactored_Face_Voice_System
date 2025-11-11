"""Unknown face tracking helpers with UUID + embedding similarity."""

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Iterable, Tuple

import cv2
import numpy as np

logger = logging.getLogger(__name__)

# Paths / configuration
UNKNOWN_FACES_DIR = Path("data/unknown_faces")
TRACKING_FILE = Path("data/unknown_tracking.json")

SIMILARITY_THRESHOLD = 0.70
UNKNOWN_CACHE_TTL = 3600.0  # seconds to retain cached unknowns
RECENT_UNKNOWN_WINDOW = 10.0  # seconds to remember recently seen unknowns
RECENT_UNKNOWN_MAX = 20

unknown_faces: dict[str, dict[str, object]] = {}
capture_lock: dict[str, dict[str, object]] = {}
recent_unknowns: list[dict[str, object]] = []


# ---------------------------------------------------------------------------
# Camera helpers (existing behaviour preserved)
# ---------------------------------------------------------------------------

def get_available_camera(preferred_index: int = 2, fallback_index: int = 0) -> int:
    """Return a camera index, preferring external devices when possible."""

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

    probe_order: list[int] = []
    if preferred_index not in (fallback_index, None):
        probe_order.append(preferred_index)
    probe_order.extend([1, 3, 4, 5])
    probe_order = [idx for idx in probe_order if idx != fallback_index]
    probe_order.append(fallback_index)

    for index in probe_order:
        cap = cv2.VideoCapture(index)
        if cap.isOpened():
            logger.info("✅ Camera available at index %s", index)
            cap.release()
            return index
        cap.release()
        logger.debug("Camera index %s unavailable", index)

    logger.error("❌ No cameras detected. Defaulting to index %s", fallback_index)
    return fallback_index


def init_smart_features() -> int:
    """Initialise repositories and determine camera index."""

    ensure_unknown_repository()
    ensure_tracking_repository()
    return get_available_camera()


# ---------------------------------------------------------------------------
# Repository helpers
# ---------------------------------------------------------------------------

def ensure_unknown_repository() -> None:
    UNKNOWN_FACES_DIR.mkdir(parents=True, exist_ok=True)


def ensure_tracking_repository() -> None:
    TRACKING_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not TRACKING_FILE.exists():
        TRACKING_FILE.write_text(json.dumps({}, indent=2), encoding="utf-8")


def load_tracking() -> dict:
    ensure_tracking_repository()
    try:
        with TRACKING_FILE.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_tracking(tracking: dict) -> None:
    ensure_tracking_repository()
    with TRACKING_FILE.open("w", encoding="utf-8") as handle:
        json.dump(tracking, handle, indent=2)


def mark_greeted_in_slot(person_uuid: str) -> None:
    tracking = load_tracking()
    today = datetime.now().strftime("%Y-%m-%d")
    slot = get_current_slot()

    tracking.setdefault(today, {})
    tracking[today].setdefault(slot, [])

    if person_uuid not in tracking[today][slot]:
        tracking[today][slot].append(person_uuid)
        save_tracking(tracking)
        logger.info("✅ Marked unknown %s as greeted in %s/%s", person_uuid, today, slot)


# ---------------------------------------------------------------------------
# Embedding utilities and helpers
# ---------------------------------------------------------------------------

def _to_vector(embedding: Iterable[float]) -> np.ndarray:
    return np.asarray(list(embedding), dtype=np.float32).flatten()


def _normalise(vec: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(vec))
    if norm == 0.0:
        return vec
    return vec / norm


def cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
    denom = float(np.linalg.norm(vec1) * np.linalg.norm(vec2))
    if denom == 0.0:
        return 0.0
    return float(np.dot(vec1, vec2) / denom)


def is_same_face(new_embedding: np.ndarray, stored_embedding: np.ndarray) -> bool:
    return cosine_similarity(new_embedding, stored_embedding) >= SIMILARITY_THRESHOLD


def get_current_slot() -> str:
    hour = datetime.now().hour
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 22:
        return "evening"
    return "night"


def clean_old_entries() -> None:
    """Remove cached unknown faces that have not been seen recently."""

    now = time.time()
    expired = [uid for uid, info in unknown_faces.items() if now - info["last_seen"] > UNKNOWN_CACHE_TTL]
    for uid in expired:
        unknown_faces.pop(uid, None)
        capture_lock.pop(uid, None)


def _is_capture_locked(person_uuid: str, slot: str, now: float) -> bool:
    info = capture_lock.get(person_uuid)
    if not info:
        return False

    lock_slot = info.get("slot")
    timestamp = float(info.get("timestamp", 0.0))

    if lock_slot != slot:
        capture_lock.pop(person_uuid, None)
        return False

    if now - timestamp > UNKNOWN_CACHE_TTL:
        capture_lock.pop(person_uuid, None)
        return False

    return True


def _set_capture_lock(person_uuid: str, slot: str, now: float) -> None:
    capture_lock[person_uuid] = {"slot": slot, "timestamp": now}


def _capture_unknown_face(person_uuid: str, face_image: np.ndarray | None) -> None:
    if face_image is None or face_image.size == 0:
        return

    ensure_unknown_repository()
    file_path = UNKNOWN_FACES_DIR / f"{person_uuid}.jpg"
    if file_path.exists():
        return

    if cv2.imwrite(str(file_path), face_image):
        logger.info("🖼️ Saved unknown face snapshot to %s", file_path)
    else:
        logger.warning("Failed to save unknown face snapshot for %s", person_uuid)


# ---------------------------------------------------------------------------
# Main workflow
# ---------------------------------------------------------------------------

def process_unknown_face(
    embedding: Iterable[float],
    face_image: np.ndarray | None,
) -> Tuple[bool, str]:
    """Determine whether an unknown visitor should be greeted."""

    ensure_unknown_repository()
    ensure_tracking_repository()
    clean_old_entries()

    embedding_vec = _normalise(_to_vector(embedding))
    if embedding_vec.size == 0:
        raise ValueError("Empty embedding received for unknown face.")

    current_slot = get_current_slot()
    now = time.time()

    recent_uuid = _match_recent_unknown(embedding_vec, current_slot, now)
    if recent_uuid:
        logger.debug("[UNKNOWN] Recent cache reuse for %s", recent_uuid)
        return True, recent_uuid

    for uid, info in unknown_faces.items():
        stored_embedding = info["embedding"]
        if not isinstance(stored_embedding, np.ndarray):
            stored_embedding = np.asarray(stored_embedding, dtype=np.float32)
            info["embedding"] = stored_embedding

        if is_same_face(embedding_vec, stored_embedding):
            info["last_seen"] = now
            unknown_faces[uid] = info

            if info["slot"] == current_slot:
                if not _is_capture_locked(uid, current_slot, now):
                    _capture_unknown_face(uid, face_image)
                    _set_capture_lock(uid, current_slot, now)
                _remember_recent_unknown(uid, embedding_vec, current_slot, now)
                logger.debug("[UNKNOWN] UUID %s already greeted this %s slot", uid, current_slot)
                return True, uid

            info["slot"] = current_slot
            info["embedding"] = embedding_vec
            unknown_faces[uid] = info

            _capture_unknown_face(uid, face_image)
            _set_capture_lock(uid, current_slot, now)
            _remember_recent_unknown(uid, embedding_vec, current_slot, now)
            logger.info("[UNKNOWN] UUID %s reappeared in new slot %s", uid, current_slot)
            return True, uid

    new_uuid = uuid.uuid4().hex[:8]
    unknown_faces[new_uuid] = {
        "embedding": embedding_vec,
        "slot": current_slot,
        "last_seen": now,
    }
    _capture_unknown_face(new_uuid, face_image)
    _set_capture_lock(new_uuid, current_slot, now)
    _remember_recent_unknown(new_uuid, embedding_vec, current_slot, now)
    logger.info("[UNKNOWN] Registered new visitor %s in slot %s", new_uuid, current_slot)
    return True, new_uuid


def _prune_recent_unknowns(now: float) -> None:
    while recent_unknowns and now - recent_unknowns[0]["timestamp"] > RECENT_UNKNOWN_WINDOW:
        recent_unknowns.pop(0)


def _match_recent_unknown(embedding_vec: np.ndarray, slot: str, now: float) -> str | None:
    _prune_recent_unknowns(now)
    best_uuid = None
    best_sim = 0.0
    for entry in recent_unknowns:
        if entry["slot"] != slot:
            continue
        sim = cosine_similarity(embedding_vec, entry["embedding"])
        if sim > best_sim and sim >= SIMILARITY_THRESHOLD:
            best_sim = sim
            best_uuid = entry["uuid"]
    return best_uuid


def _remember_recent_unknown(uuid: str, embedding_vec: np.ndarray, slot: str, now: float) -> None:
    recent_unknowns.append({
        "uuid": uuid,
        "embedding": embedding_vec,
        "slot": slot,
        "timestamp": now,
    })
    if len(recent_unknowns) > RECENT_UNKNOWN_MAX:
        del recent_unknowns[: len(recent_unknowns) - RECENT_UNKNOWN_MAX]
