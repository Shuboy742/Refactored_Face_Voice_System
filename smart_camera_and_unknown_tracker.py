"""Unknown face tracking helpers with UUID + embedding similarity."""

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

import cv2
import numpy as np

logger = logging.getLogger(__name__)

# Paths / configuration
UNKNOWN_FACES_DIR = Path("data/unknown_faces")
TRACKING_FILE = Path("data/unknown_tracking.json")
UNKNOWN_METADATA_FILE = UNKNOWN_FACES_DIR / "metadata.json"

SIMILARITY_THRESHOLD = 0.70
EMA_SIMILARITY_THRESHOLD = 0.65  # slightly lower threshold when using EMA
EMA_ALPHA = 0.6  # weight for new embedding in EMA update
MAX_EMBEDDING_HISTORY = 5
UNKNOWN_CACHE_TTL = 3600.0  # seconds to retain cached unknowns
RECENT_UNKNOWN_WINDOW = 10.0  # seconds to remember recently seen unknowns
RECENT_UNKNOWN_MAX = 20
CAPTURE_LOCK_SECONDS = 120.0  # minimum time before another photo is captured for same UUID/slot

# unknown_faces structure:
# {
#     uuid: {
#         "embedding": np.ndarray,            # latest embedding vector
#         "ema": np.ndarray,                  # exponential moving average embedding
#         "slot": str,                        # most recent slot
#         "last_seen": float,                 # timestamp seconds
#         "history": list[np.ndarray],        # optional recent raw embeddings
#     }
# }
unknown_faces: dict[str, dict[str, object]] = {}
capture_lock: dict[str, dict[str, object]] = {}
recent_unknowns: list[dict[str, object]] = []
unknown_metadata: Dict[str, Any] = {"faces": {}}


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
    hydrate_unknown_cache_from_metadata()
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


def ensure_metadata_file() -> None:
    ensure_unknown_repository()
    if not UNKNOWN_METADATA_FILE.exists():
        UNKNOWN_METADATA_FILE.write_text(json.dumps({"faces": {}}, indent=2), encoding="utf-8")


def load_unknown_metadata_dict() -> Dict[str, Any]:
    ensure_metadata_file()
    try:
        with UNKNOWN_METADATA_FILE.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    data.setdefault("faces", {})
    return data


def save_unknown_metadata_dict(data: Dict[str, Any]) -> None:
    ensure_metadata_file()
    with UNKNOWN_METADATA_FILE.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)


def _ensure_numpy(vec: Any) -> np.ndarray:
    if isinstance(vec, np.ndarray):
        return vec
    if vec is None:
        return np.zeros(0, dtype=np.float32)
    return np.asarray(list(vec), dtype=np.float32)


def _np_to_list(vec: np.ndarray | None) -> List[float]:
    if vec is None or vec.size == 0:
        return []
    return vec.astype(float).tolist()


def _update_ema_vector(old_vec: np.ndarray | None, new_vec: np.ndarray) -> np.ndarray:
    if old_vec is None or old_vec.size == 0:
        return new_vec.copy()
    ema = (EMA_ALPHA * new_vec) + ((1.0 - EMA_ALPHA) * old_vec)
    return _normalise(ema)


def _append_history(info: dict[str, object], new_vec: np.ndarray) -> List[np.ndarray]:
    history_items: List[np.ndarray] = []
    for item in info.get("history", []) or []:
        history_items.append(_ensure_numpy(item))
    history_items.append(new_vec.copy())
    if len(history_items) > MAX_EMBEDDING_HISTORY:
        history_items = history_items[-MAX_EMBEDDING_HISTORY:]
    info["history"] = history_items
    return history_items


def hydrate_unknown_cache_from_metadata() -> None:
    global unknown_metadata
    unknown_metadata = load_unknown_metadata_dict()
    faces = unknown_metadata.get("faces", {})
    unknown_faces.clear()

    now_ts = time.time()
    for uid, entry in faces.items():
        try:
            embedding_list = entry.get("embedding")
            if not embedding_list:
                continue
            embedding = _normalise(np.asarray(embedding_list, dtype=np.float32))

            ema_list = entry.get("ema_embedding") or embedding_list
            ema_vec = _normalise(np.asarray(ema_list, dtype=np.float32))

            history_embeddings = []
            for hist in entry.get("history_embeddings", [])[-MAX_EMBEDDING_HISTORY:]:
                if hist:
                    history_embeddings.append(_normalise(np.asarray(hist, dtype=np.float32)))

            slots = entry.get("slots", {})
            last_slot = entry.get("last_slot")
            if not last_slot and slots:
                try:
                    last_slot = list(slots.keys())[-1]
                except Exception:
                    last_slot = "morning"
            if not last_slot:
                last_slot = "morning"

            last_seen_iso = entry.get("last_seen")
            try:
                last_seen_ts = datetime.fromisoformat(last_seen_iso).timestamp()
            except Exception:
                last_seen_ts = now_ts

            first_seen_iso = entry.get("first_seen")
            try:
                first_seen_ts = datetime.fromisoformat(first_seen_iso).timestamp() if first_seen_iso else last_seen_ts
            except Exception:
                first_seen_ts = last_seen_ts

            if not history_embeddings:
                history_embeddings = [embedding.copy()]

            unknown_faces[uid] = {
                "embedding": embedding,
                "ema": ema_vec,
                "slot": last_slot,
                "last_seen": last_seen_ts,
                "first_seen": first_seen_ts,
                "history": history_embeddings,
            }
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to hydrate unknown %s from metadata: %s", uid, exc)


def update_metadata_entry(person_uuid: str, slot: str, info: dict[str, object], image_path: str | None = None) -> None:
    global unknown_metadata
    faces = unknown_metadata.setdefault("faces", {})
    entry = faces.setdefault(person_uuid, {
        "id": person_uuid,
        "detection_id": person_uuid,
        "first_seen": datetime.fromtimestamp(info.get("first_seen", info["last_seen"])).isoformat(),
        "slots": {},
    })

    if "first_seen" not in entry:
        entry["first_seen"] = datetime.fromtimestamp(info.get("first_seen", info["last_seen"])).isoformat()

    entry["last_seen"] = datetime.fromtimestamp(info["last_seen"]).isoformat()
    entry["last_slot"] = slot
    entry["embedding"] = _np_to_list(_ensure_numpy(info.get("embedding")))
    entry["ema_embedding"] = _np_to_list(_ensure_numpy(info.get("ema")))
    entry["history_embeddings"] = [_np_to_list(vec) for vec in info.get("history", []) or []]

    slots_map = entry.setdefault("slots", {})
    if image_path:
        slot_images = slots_map.setdefault(slot, [])
        if image_path not in slot_images:
            slot_images.append(image_path)

    entry["updated_at"] = datetime.now().isoformat()
    save_unknown_metadata_dict(unknown_metadata)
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


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _purge_old_days(tracking: dict, keep_days: int = 7) -> dict:
    """Remove tracking entries older than `keep_days` to keep file tidy."""
    cutoff = datetime.now() - timedelta(days=keep_days)

    filtered: dict[str, dict[str, list[str]]] = {}
    for day, slots in tracking.items():
        try:
            day_dt = datetime.strptime(day, "%Y-%m-%d")
        except ValueError:
            continue
        if day_dt >= cutoff:
            filtered[day] = slots
    return filtered


def mark_greeted_in_slot(person_uuid: str, slot: str | None = None) -> None:
    """Persist that this UUID has been greeted in the given time slot today."""
    slot = slot or get_current_slot()
    tracking = load_tracking()
    today = _today()

    tracking = _purge_old_days(tracking)
    tracking.setdefault(today, {})
    tracking[today].setdefault(slot, [])

    if person_uuid not in tracking[today][slot]:
        tracking[today][slot].append(person_uuid)
        save_tracking(tracking)
        logger.info("✅ Marked unknown %s as greeted in %s/%s", person_uuid, today, slot)


def has_been_greeted_in_slot(person_uuid: str, slot: str | None = None, tracking: dict | None = None) -> bool:
    """Return True if this UUID has already been greeted in the given slot today."""
    slot = slot or get_current_slot()
    tracking = tracking if tracking is not None else load_tracking()
    today = _today()
    greeted = tracking.get(today, {}).get(slot, [])
    return person_uuid in greeted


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
    faces_dict = unknown_metadata.setdefault("faces", {})
    expired = [uid for uid, info in unknown_faces.items() if now - info["last_seen"] > UNKNOWN_CACHE_TTL]
    removed = False
    for uid in expired:
        unknown_faces.pop(uid, None)
        capture_lock.pop(uid, None)
        if faces_dict.pop(uid, None) is not None:
            removed = True
    if removed:
        save_unknown_metadata_dict(unknown_metadata)


def _is_capture_locked(person_uuid: str, slot: str, now: float) -> bool:
    info = capture_lock.get(person_uuid)
    if not info:
        return False

    lock_slot = info.get("slot")
    timestamp = float(info.get("timestamp", 0.0))

    if lock_slot != slot:
        capture_lock.pop(person_uuid, None)
        return False

    if now - timestamp > CAPTURE_LOCK_SECONDS:
        capture_lock.pop(person_uuid, None)
        return False

    return True


def _set_capture_lock(person_uuid: str, slot: str, now: float) -> None:
    capture_lock[person_uuid] = {"slot": slot, "timestamp": now}


def _capture_unknown_face(person_uuid: str, face_image: np.ndarray | None) -> str | None:
    if face_image is None or face_image.size == 0:
        return None

    ensure_unknown_repository()
    file_path = UNKNOWN_FACES_DIR / f"{person_uuid}.jpg"
    if file_path.exists():
        return None

    if cv2.imwrite(str(file_path), face_image):
        logger.info("🖼️ Saved unknown face snapshot to %s", file_path)
        return str(file_path)

    logger.warning("Failed to save unknown face snapshot for %s", person_uuid)
    return None


def _handle_existing_unknown(
    person_uuid: str,
    info: dict[str, object],
    embedding_vec: np.ndarray,
    current_slot: str,
    now: float,
    tracking_snapshot: dict,
    face_image: np.ndarray | None,
    matched_via: str,
) -> Tuple[bool, str]:
    previous_slot = info.get("slot", current_slot)
    info.setdefault("first_seen", now)
    info["last_seen"] = now
    info["embedding"] = embedding_vec.copy()
    info["ema"] = _update_ema_vector(_ensure_numpy(info.get("ema")), embedding_vec)
    _append_history(info, embedding_vec)
    info["slot"] = current_slot
    unknown_faces[person_uuid] = info

    already_greeted = has_been_greeted_in_slot(person_uuid, current_slot, tracking_snapshot)

    image_path = None
    if not already_greeted and not _is_capture_locked(person_uuid, current_slot, now):
        image_path = _capture_unknown_face(person_uuid, face_image)
        _set_capture_lock(person_uuid, current_slot, now)

    _remember_recent_unknown(person_uuid, embedding_vec, current_slot, now)
    update_metadata_entry(person_uuid, current_slot, info, image_path=image_path)

    if already_greeted:
        logger.debug(
            "[UNKNOWN] UUID %s already greeted in slot %s (match via %s)",
            person_uuid,
            current_slot,
            matched_via,
        )
        return False, person_uuid

    if previous_slot != current_slot:
        logger.info("[UNKNOWN] UUID %s reappeared in new slot %s", person_uuid, current_slot)
    else:
        logger.debug("[UNKNOWN] UUID %s matched via %s", person_uuid, matched_via)

    return True, person_uuid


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

    tracking_snapshot = load_tracking()
    cleaned_snapshot = _purge_old_days(tracking_snapshot)
    if cleaned_snapshot != tracking_snapshot:
        save_tracking(cleaned_snapshot)
    tracking_snapshot = cleaned_snapshot

    embedding_vec = _normalise(_to_vector(embedding))
    if embedding_vec.size == 0:
        raise ValueError("Empty embedding received for unknown face.")

    current_slot = get_current_slot()
    now = time.time()

    recent_uuid = _match_recent_unknown(embedding_vec, current_slot, now)
    if recent_uuid and recent_uuid in unknown_faces:
        return _handle_existing_unknown(
            recent_uuid,
            unknown_faces[recent_uuid],
            embedding_vec,
            current_slot,
            now,
            tracking_snapshot,
            face_image,
            matched_via="recent_cache",
        )
    elif recent_uuid:
        logger.debug("[UNKNOWN] Recent cache hit for %s but no in-memory entry found", recent_uuid)

    for uid, info in list(unknown_faces.items()):
        stored_embedding = _ensure_numpy(info.get("embedding"))
        ema_vec = _ensure_numpy(info.get("ema"))
        if ema_vec.size == 0:
            ema_vec = stored_embedding
        history_vecs = [_ensure_numpy(vec) for vec in info.get("history", []) or []]

        base_match = cosine_similarity(embedding_vec, stored_embedding) >= SIMILARITY_THRESHOLD
        ema_match = False
        history_match = False

        matched_via = ""
        if base_match:
            matched_via = "embedding"
        else:
            ema_sim = cosine_similarity(embedding_vec, ema_vec)
            if ema_sim >= EMA_SIMILARITY_THRESHOLD:
                matched_via = "ema"
                ema_match = True
            else:
                for hist_vec in history_vecs:
                    if cosine_similarity(embedding_vec, hist_vec) >= EMA_SIMILARITY_THRESHOLD:
                        matched_via = "history"
                        history_match = True
                        break

        if matched_via:
            return _handle_existing_unknown(
                uid,
                info,
                embedding_vec,
                current_slot,
                now,
                tracking_snapshot,
                face_image,
                matched_via=matched_via,
            )

    new_uuid = uuid.uuid4().hex[:8]
    unknown_faces[new_uuid] = {
        "embedding": embedding_vec.copy(),
        "ema": embedding_vec.copy(),
        "slot": current_slot,
        "last_seen": now,
        "first_seen": now,
        "history": [embedding_vec.copy()],
    }
    image_path = _capture_unknown_face(new_uuid, face_image)
    _set_capture_lock(new_uuid, current_slot, now)
    _remember_recent_unknown(new_uuid, embedding_vec, current_slot, now)
    update_metadata_entry(new_uuid, current_slot, unknown_faces[new_uuid], image_path=image_path)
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
        "embedding": embedding_vec.copy(),
        "slot": slot,
        "timestamp": now,
    })
    if len(recent_unknowns) > RECENT_UNKNOWN_MAX:
        del recent_unknowns[: len(recent_unknowns) - RECENT_UNKNOWN_MAX]
