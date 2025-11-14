"""Utility helpers for slot-based greeting tracking."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict

logger = logging.getLogger(__name__)

GREETING_TRACKING_FILE = Path("data/greeting_tracking.json")

SLOT_DEFINITIONS = {
    "morning": (6, 12),
    "afternoon": (12, 16),
    "evening": (16, 20),
    "night": (20, 0),  # 20:00 to 00:00 (midnight)
}


def get_current_slot() -> str:
    """Return the current time slot."""
    hour = datetime.now().hour
    if 6 <= hour < 12:
        return "morning"
    if 12 <= hour < 16:
        return "afternoon"
    if 16 <= hour < 20:
        return "evening"
    if 20 <= hour < 24:
        return "night"
    # Hours 0-6 (midnight to 6 AM) are also considered night
    # This handles the period after midnight reset until morning starts
    return "night"


def get_current_date() -> str:
    """Return current date in YYYY-MM-DD format."""
    return datetime.now().strftime("%Y-%m-%d")


def load_greeting_tracking() -> Dict[str, Dict]:
    """Load persistent greeting tracking data."""
    if not GREETING_TRACKING_FILE.exists():
        return {}
    try:
        with GREETING_TRACKING_FILE.open("r", encoding="utf-8") as file:
            return json.load(file)
    except Exception as exc:  # noqa: BLE001
        logger.error("Error loading greeting tracking: %s", exc)
        return {}


def save_greeting_tracking(data: Dict[str, Dict]) -> None:
    """Persist greeting tracking data."""
    GREETING_TRACKING_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        with GREETING_TRACKING_FILE.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
    except Exception as exc:  # noqa: BLE001
        logger.error("Error saving greeting tracking: %s", exc)


def _ensure_slot_struct(data: Dict[str, Dict], day: str, slot: str) -> None:
    """Ensure base structure for given day/slot."""
    if day not in data:
        data[day] = {}
    if slot not in data[day]:
        data[day][slot] = {"known": [], "unknown": []}
    if "known" not in data[day][slot]:
        data[day][slot]["known"] = []
    if "unknown" not in data[day][slot]:
        data[day][slot]["unknown"] = []


def should_greet_known(face_id: str) -> bool:
    """Return True if known face should be greeted in current slot."""
    tracking = load_greeting_tracking()
    today = get_current_date()
    slot = get_current_slot()

    entry = tracking.get(today, {}).get(slot, {})
    greeted_faces = entry.get("known", [])
    return face_id not in greeted_faces


def should_greet_unknown(unknown_uuid: str) -> bool:
    """Return True if unknown visitor should be greeted in current slot."""
    tracking = load_greeting_tracking()
    today = get_current_date()
    slot = get_current_slot()

    entry = tracking.get(today, {}).get(slot, {})
    greeted_unknowns = entry.get("unknown", [])
    return unknown_uuid not in greeted_unknowns


def mark_known_greeted(face_id: str) -> None:
    """Record greeting for known face in current slot."""
    tracking = load_greeting_tracking()
    today = get_current_date()
    slot = get_current_slot()

    _ensure_slot_struct(tracking, today, slot)

    if face_id not in tracking[today][slot]["known"]:
        tracking[today][slot]["known"].append(face_id)
        save_greeting_tracking(tracking)
        logger.info("✅ Marked %s as greeted in %s/%s", face_id, today, slot)


def mark_unknown_greeted(unknown_uuid: str) -> None:
    """Record greeting for unknown visitor in current slot."""
    tracking = load_greeting_tracking()
    today = get_current_date()
    slot = get_current_slot()

    _ensure_slot_struct(tracking, today, slot)

    if unknown_uuid not in tracking[today][slot]["unknown"]:
        tracking[today][slot]["unknown"].append(unknown_uuid)
        save_greeting_tracking(tracking)
        logger.info("✅ Marked %s as greeted in %s/%s", unknown_uuid, today, slot)


def cleanup_old_tracking(days_to_keep: int = 7) -> None:
    """Remove tracking records older than given days."""
    tracking = load_greeting_tracking()
    if not tracking:
        return

    today = datetime.now()
    removed = 0
    for date_str in list(tracking.keys()):
        try:
            date_obj = datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            logger.error("Error parsing date %s in greeting tracking; removing entry", date_str)
            tracking.pop(date_str, None)
            removed += 1
            continue

        if (today - date_obj).days > days_to_keep:
            tracking.pop(date_str, None)
            removed += 1

    if removed:
        save_greeting_tracking(tracking)
        logger.info("🗑️ Cleaned up %d old greeting tracking entries", removed)

