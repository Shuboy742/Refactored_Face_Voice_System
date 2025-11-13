from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Literal, Optional, TypedDict

from services.greeting_slots import (
    cleanup_old_tracking,
    get_current_date,
    get_current_slot,
    load_greeting_tracking,
    mark_known_greeted,
    mark_unknown_greeted,
    save_greeting_tracking,
    should_greet_known,
    should_greet_unknown,
)


GreetingType = Literal["known_employee", "unknown_visitor"]


class GreetingDecision(TypedDict, total=False):
    should_greet: bool
    greeting_text: Optional[str]
    greeting_type: GreetingType
    time_slot: str
    reason: str
    person_id: str
    metadata: Dict[str, Any]


@dataclass
class GreetingServiceConfig:
    """Configuration for the greeting decision service."""

    history_file: Path = Path("data/greeting_state.json")
    max_history_days: int = 7
    confirmation_delay: timedelta = timedelta(seconds=4)
    session_timeout: timedelta = timedelta(seconds=30)
    cleanup_interval: timedelta = timedelta(seconds=30)


def _friendly_name(name: Optional[str]) -> str:
    if not name:
        return "there"
    return name.strip().split()[0]


def render_known_employee(name: Optional[str], slot: str) -> str:
    first = _friendly_name(name)
    return {
        "morning": f"Good morning, {first}!",
        "afternoon": f"Good afternoon, {first}!",
        "evening": f"Good evening, {first}!",
        "night": f"Good night, {first}!",
    }.get(slot, f"Good night, {first}!")


def render_unknown_visitor(slot: str) -> str:
    base = {
        "morning": "Good morning! Welcome to Stark Digital's AI Studio.",
        "afternoon": "Good afternoon! Welcome to Stark Digital's AI Studio.",
        "evening": "Good evening! Welcome to Stark Digital's AI Studio.",
        "night": "Hello! Welcome to Stark Digital's AI Studio.",
    }.get(slot, "Hello! Welcome to Stark Digital's AI Studio.")
    services = (
        "We offer AI Development, Staff Augmentation, Dedicated Teams, "
        "Software Development, Website Development, Frontend Development, "
        "Full Stack Development, and QA Automation services, "
        "Lets build something amazing together!"
    )
    return f"{base} {services}"


class SlotGreetingTracker:
    """Simple tracker that persists slot greetings using greeting_slots helpers."""

    def __init__(self, config: GreetingServiceConfig) -> None:
        self.config = config
        self.history_file = config.history_file
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.history_file.exists():
            self.history_file.write_text("{}\n", encoding="utf-8")

    # ------------------------------------------------------------------
    # Helper methods built on top of greeting_slots persistence
    # ------------------------------------------------------------------
    def _load_tracking(self) -> Dict[str, Any]:
        return load_greeting_tracking()

    def _save_tracking(self, data: Dict[str, Any]) -> None:
        save_greeting_tracking(data)

    def can_greet(self, visitor_id: str, *, person_type: GreetingType) -> bool:
        if person_type == "known_employee":
            return should_greet_known(visitor_id)
        return should_greet_unknown(visitor_id)

    def mark_greeted(self, visitor_id: str, *, person_type: GreetingType) -> None:
        if person_type == "known_employee":
            mark_known_greeted(visitor_id)
        else:
            mark_unknown_greeted(visitor_id)

    # ------------------------------------------------------------------
    # CRUD helpers exposed for admin/debug APIs
    # ------------------------------------------------------------------
    def reset_all(self) -> None:
        save_greeting_tracking({})

    def reset_visitor(self, visitor_id: str) -> None:
        data = self._load_tracking()
        changed = False
        for day_slots in data.values():
            for slot in day_slots.values():
                if visitor_id in slot:
                    slot.remove(visitor_id)
                    changed = True
        if changed:
            self._save_tracking(data)

    def stats(self) -> Dict[str, Any]:
        data = self._load_tracking()
        totals = {"known": 0, "unknown": 0}
        for day_slots in data.values():
            for slot_name, ids in day_slots.items():
                if slot_name not in ("known", "unknown") and isinstance(ids, dict):
                    totals["known"] += len(ids.get("known", []))
                    totals["unknown"] += len(ids.get("unknown", []))
                elif isinstance(ids, list):
                    # legacy format
                    totals["known"] += len(ids)
        return {"days_tracked": len(data), "totals": totals}

    def visitor_info(self, visitor_id: str) -> Dict[str, Any]:
        info: Dict[str, Any] = {"visitor_id": visitor_id, "slots": []}
        data = self._load_tracking()
        for day, slots in data.items():
            for slot_name, payload in slots.items():
                if isinstance(payload, dict):
                    if visitor_id in payload.get("known", []) or visitor_id in payload.get("unknown", []):
                        info["slots"].append({"day": day, "slot": slot_name})
                elif visitor_id in payload:
                    info["slots"].append({"day": day, "slot": slot_name})
        return info

    def cleanup(self) -> None:
        cleanup_old_tracking(self.config.max_history_days)

    def current_slot(self) -> str:
        return get_current_slot()

    def current_date(self) -> str:
        return get_current_date()


class GreetingService:
    """Decides whether a person should be greeted based on slot rules."""

    def __init__(self, config: Optional[GreetingServiceConfig] = None) -> None:
        self.config = config or GreetingServiceConfig()
        self.tracker = SlotGreetingTracker(self.config)
        self.unknown_first_seen: Dict[str, float] = {}

    # ------------------------------------------------------------------
    # Decision engine
    # ------------------------------------------------------------------
    def decide(self, person_data: Dict[str, Any]) -> GreetingDecision:
        metadata = dict(person_data.get("metadata") or {})
        person_id = person_data.get("person_id") or metadata.get("person_id")
        now = datetime.now().timestamp()
        slot = self.tracker.current_slot()

        if metadata.get("type") == "unknown" or person_id in (None, "unknown"):
            tracker_id = metadata.get("unknown_id") or metadata.get("detection_id") or person_id or "unknown"
            return self._decide_unknown(tracker_id, metadata, now, slot)

        tracker_id = person_id or metadata.get("employee_id")
        if not tracker_id:
            return self._decision(
                should_greet=False,
                person_type="known_employee",
                reason="missing_identifier",
                slot=slot,
                tracker_id="",
                metadata=metadata,
            )
        return self._decide_known(person_data, tracker_id, metadata, slot)

    def _decide_known(
        self,
        person_data: Dict[str, Any],
        tracker_id: str,
        metadata: Dict[str, Any],
        slot: str,
    ) -> GreetingDecision:
        if not self.tracker.can_greet(tracker_id, person_type="known_employee"):
            return self._decision(
                should_greet=False,
                person_type="known_employee",
                reason="already_greeted",
                slot=slot,
                tracker_id=tracker_id,
                metadata=metadata,
            )

        greeting_text = render_known_employee(person_data.get("name"), slot)
        self.tracker.mark_greeted(tracker_id, person_type="known_employee")
        return self._decision(
            should_greet=True,
            person_type="known_employee",
            reason="first_greeting_in_slot",
            slot=slot,
            tracker_id=tracker_id,
            metadata=metadata,
            greeting_text=greeting_text,
        )

    def _decide_unknown(
        self,
        tracker_id: str,
        metadata: Dict[str, Any],
        now_ts: float,
        slot: str,
    ) -> GreetingDecision:
        first_seen = self.unknown_first_seen.get(tracker_id)
        if first_seen is None:
            self.unknown_first_seen[tracker_id] = now_ts
            return self._decision(
                should_greet=False,
                person_type="unknown_visitor",
                reason="confirmation_pending",
                slot=slot,
                tracker_id=tracker_id,
                metadata=metadata,
            )

        if now_ts - first_seen < self.config.confirmation_delay.total_seconds():
            return self._decision(
                should_greet=False,
                person_type="unknown_visitor",
                reason="confirmation_pending",
                slot=slot,
                tracker_id=tracker_id,
                metadata=metadata,
            )

        if not self.tracker.can_greet(tracker_id, person_type="unknown_visitor"):
            return self._decision(
                should_greet=False,
                person_type="unknown_visitor",
                reason="already_greeted",
                slot=slot,
                tracker_id=tracker_id,
                metadata=metadata,
            )

        greeting_text = render_unknown_visitor(slot)
        self.tracker.mark_greeted(tracker_id, person_type="unknown_visitor")
        self.unknown_first_seen.pop(tracker_id, None)
        return self._decision(
            should_greet=True,
            person_type="unknown_visitor",
            reason="first_greeting_in_slot",
            slot=slot,
            tracker_id=tracker_id,
            metadata=metadata,
            greeting_text=greeting_text,
        )

    def _decision(
        self,
        *,
        should_greet: bool,
        person_type: GreetingType,
        reason: str,
        slot: str,
        tracker_id: str,
        metadata: Dict[str, Any],
        greeting_text: Optional[str] = None,
    ) -> GreetingDecision:
        return {
            "should_greet": should_greet,
            "greeting_text": greeting_text,
            "greeting_type": person_type,
            "time_slot": slot,
            "reason": reason,
            "person_id": tracker_id,
            "metadata": metadata,
        }

    # ------------------------------------------------------------------
    # Maintenance helpers used by Flask APIs
    # ------------------------------------------------------------------
    def cleanup_sessions(self) -> None:
        if not self.unknown_first_seen:
            return
        cutoff = datetime.now().timestamp() - self.config.session_timeout.total_seconds()
        stale = [uuid for uuid, ts in self.unknown_first_seen.items() if ts < cutoff]
        for uuid in stale:
            self.unknown_first_seen.pop(uuid, None)
        self.tracker.cleanup()

    def reset_unknown_cache(self) -> None:
        self.unknown_first_seen.clear()

    def reset_all(self) -> None:
        self.reset_unknown_cache()
        self.tracker.reset_all()

    def reset_visitor(self, visitor_id: str) -> None:
        self.tracker.reset_visitor(visitor_id)
        self.unknown_first_seen.pop(visitor_id, None)

    def end_all_sessions(self) -> None:
        self.reset_unknown_cache()

    def get_tracker_stats(self) -> Dict[str, Any]:
        return self.tracker.stats()

    def current_time_slot(self) -> str:
        return self.tracker.current_slot()

    def current_date(self) -> str:
        return self.tracker.current_date()

    def visitor_info(self, visitor_id: str) -> Dict[str, Any]:
        return self.tracker.visitor_info(visitor_id)

    def debug_state(self) -> Dict[str, Any]:
        now = datetime.now().timestamp()
        return {
            "unknown_cache_size": len(self.unknown_first_seen),
            "unknown_timers": {uuid: now - ts for uuid, ts in self.unknown_first_seen.items()},
            "session_timeout": self.config.session_timeout.total_seconds(),
            "confirmation_delay": self.config.confirmation_delay.total_seconds(),
            "current_slot": self.current_time_slot(),
        }
