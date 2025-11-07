"""
Smart Visitor Tracking with Time-Slot Based Greetings

One greeting per time slot per person per day, with automatic midnight reset.
"""

import logging
from datetime import date, datetime, time as dt_time
from threading import Lock
from typing import Dict, Literal, Optional, Set
import json
import os


logger = logging.getLogger(__name__)

TimeSlot = Literal["morning", "afternoon", "evening", "night"]


class VisitorTracker:
    """
    Track visitors with a time-slot based greeting system.

    Ensures each visitor receives at most one greeting per time slot per day.
    """

    TIME_SLOTS: Dict[TimeSlot, tuple[dt_time, dt_time]] = {
        "morning": (dt_time(6, 0), dt_time(12, 0)),
        "afternoon": (dt_time(12, 0), dt_time(16, 0)),
        "evening": (dt_time(16, 0), dt_time(20, 0)),
        "night": (dt_time(20, 0), dt_time(23, 59, 59)),
    }

    def __init__(self, session_timeout_seconds: int = 5, db_file: Optional[str] = None):
        self.session_timeout_seconds = session_timeout_seconds
        self.db_file = db_file or "visitor_tracking_timeslot.json"
        self.lock = Lock()

        # Greeting history format:
        # {visitor_id: {"date": "YYYY-MM-DD", "slots": ["morning", ...]}}
        self.greeting_history: Dict[str, Dict[str, object]] = {}

        # Currently active sessions (visitor IDs)
        self.active_sessions: Set[str] = set()

        self._load_data()
        logger.info(
            "👥 Smart Visitor Tracker Ready | Time-slot based greetings | Daily reset at midnight"
        )

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------
    def _load_data(self) -> None:
        if not os.path.exists(self.db_file):
            return

        try:
            with open(self.db_file, "r", encoding="utf-8") as handle:
                self.greeting_history = json.load(handle)
            logger.info(
                "📂 Loaded greeting history for %s visitors",
                len(self.greeting_history),
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to load visitor data: %s", exc)

    def _save_data(self) -> None:
        try:
            with open(self.db_file, "w", encoding="utf-8") as handle:
                json.dump(self.greeting_history, handle, indent=2)
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to save visitor data: %s", exc)

    # ------------------------------------------------------------------
    # Time utilities
    # ------------------------------------------------------------------
    @staticmethod
    def get_current_date() -> str:
        return date.today().isoformat()

    @classmethod
    def get_current_time_slot(cls) -> TimeSlot:
        current_time = datetime.now().time()

        for slot_name, (start, end) in cls.TIME_SLOTS.items():
            if start <= current_time < end:
                return slot_name

        # Midnight to 6 AM counts as the previous night's slot
        if current_time < dt_time(6, 0):
            return "night"

        return "night"

    def _cleanup_old_data(self) -> None:
        current_date = date.today()
        to_remove: Set[str] = set()

        for visitor_id, visitor_data in self.greeting_history.items():
            stored_date = visitor_data.get("date")
            if not stored_date:
                to_remove.add(visitor_id)
                continue

            try:
                entry_date = date.fromisoformat(stored_date)
            except ValueError:
                to_remove.add(visitor_id)
                continue

            if (current_date - entry_date).days > 7:
                to_remove.add(visitor_id)

        for visitor_id in to_remove:
            self.greeting_history.pop(visitor_id, None)
            logger.debug("🧹 Cleaned up old data for %s", visitor_id)

        if to_remove:
            self._save_data()

    # ------------------------------------------------------------------
    # Greeting logic
    # ------------------------------------------------------------------
    def should_greet(self, visitor_id: str) -> bool:
        with self.lock:
            if visitor_id in self.active_sessions:
                logger.debug("⏭️ %s already in active session - no greeting", visitor_id)
                return False

            current_slot = self.get_current_time_slot()
            current_date = self.get_current_date()

            visitor_data = self.greeting_history.get(visitor_id)
            if not visitor_data:
                logger.info("✅ %s first time - can greet", visitor_id)
                return True

            stored_date = visitor_data.get("date")
            greeted_slots = set(visitor_data.get("slots", []))

            if stored_date == current_date:
                if current_slot in greeted_slots:
                    logger.info(
                        "⏭️ %s already greeted in %s slot today - no greeting",
                        visitor_id,
                        current_slot,
                    )
                    return False
                logger.info(
                    "✅ %s can be greeted - new time slot (%s)",
                    visitor_id,
                    current_slot,
                )
                return True

            logger.info("✅ %s can be greeted - new day", visitor_id)
            return True

    def start_session(self, visitor_id: str) -> None:
        with self.lock:
            current_slot = self.get_current_time_slot()
            current_date = self.get_current_date()

            self.active_sessions.add(visitor_id)

            visitor_data = self.greeting_history.setdefault(visitor_id, {})
            if visitor_data.get("date") == current_date:
                slots = set(visitor_data.get("slots", []))
                slots.add(current_slot)
                visitor_data["slots"] = list(slots)
            else:
                visitor_data["date"] = current_date
                visitor_data["slots"] = [current_slot]

            logger.info(
                "🎬 Started session for %s | Greeted in %s slot",
                visitor_id,
                current_slot,
            )
            self._save_data()

            if len(self.greeting_history) % 20 == 0:
                self._cleanup_old_data()

    def end_session(self, visitor_id: str) -> None:
        with self.lock:
            if visitor_id in self.active_sessions:
                self.active_sessions.remove(visitor_id)
                logger.debug("🔚 Ended session for %s", visitor_id)

    def end_all_sessions(self) -> None:
        with self.lock:
            count = len(self.active_sessions)
            self.active_sessions.clear()
            if count:
                logger.info("🔚 Ended %s active sessions", count)

    # ------------------------------------------------------------------
    # Administrative helpers
    # ------------------------------------------------------------------
    def reset_visitor(self, visitor_id: str) -> bool:
        with self.lock:
            if visitor_id not in self.greeting_history:
                return False

            self.greeting_history.pop(visitor_id, None)
            self.active_sessions.discard(visitor_id)
            logger.info("🔄 Reset %s", visitor_id)
            self._save_data()
            return True

    def reset_all(self) -> None:
        with self.lock:
            self.greeting_history.clear()
            self.active_sessions.clear()
            logger.info("🔄 Reset all visitor data")
            self._save_data()

    # ------------------------------------------------------------------
    # API helpers
    # ------------------------------------------------------------------
    def get_visitor_info(self, visitor_id: str) -> Dict[str, object]:
        current_slot = self.get_current_time_slot()
        current_date = self.get_current_date()

        with self.lock:
            visitor_data = self.greeting_history.get(visitor_id)
            in_session = visitor_id in self.active_sessions

            if not visitor_data:
                return {
                    "visitor_id": visitor_id,
                    "status": "never_seen",
                    "in_active_session": in_session,
                    "current_time_slot": current_slot,
                    "current_date": current_date,
                }

            stored_date = visitor_data.get("date")
            greeted_slots = set(visitor_data.get("slots", []))

            can_greet = not in_session
            if stored_date == current_date and current_slot in greeted_slots:
                can_greet = False

            if stored_date != current_date:
                can_greet = True

            return {
                "visitor_id": visitor_id,
                "date": stored_date,
                "is_today": stored_date == current_date,
                "greeted_slots": list(greeted_slots),
                "current_time_slot": current_slot,
                "can_greet_now": can_greet,
                "in_active_session": in_session,
            }

    def get_stats(self) -> Dict[str, object]:
        with self.lock:
            current_date = self.get_current_date()
            current_slot = self.get_current_time_slot()

            greeted_today = sum(
                1
                for data in self.greeting_history.values()
                if data.get("date") == current_date
            )

            greeted_current_slot = sum(
                1
                for data in self.greeting_history.values()
                if data.get("date") == current_date
                and current_slot in data.get("slots", [])
            )

            return {
                "total_visitors_tracked": len(self.greeting_history),
                "greeted_today": greeted_today,
                "greeted_current_slot": greeted_current_slot,
                "active_sessions": len(self.active_sessions),
                "current_date": current_date,
                "current_time_slot": current_slot,
            }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    tracker = VisitorTracker(session_timeout_seconds=5)

    print("\n🧪 Testing Smart Visitor Tracker\n")

    print("Test 1: Alice arrives in current slot")
    print(f"Current slot: {tracker.get_current_time_slot()}")
    print(f"Should greet Alice? {tracker.should_greet('Alice')}")
    tracker.start_session('Alice')

    print("\nTest 2: Alice returns in same slot")
    tracker.end_session('Alice')
    print(f"Should greet Alice? {tracker.should_greet('Alice')}")

    print("\nTest 3: Visitor info")
    info = tracker.get_visitor_info('Alice')
    for key, value in info.items():
        print(f"  {key}: {value}")

    print("\nTest 4: Tracker stats")
    stats = tracker.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")

    print("\n✅ Tests complete!")


