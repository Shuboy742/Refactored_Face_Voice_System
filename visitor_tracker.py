import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, Set
import json
import os
from threading import Lock

logger = logging.getLogger(__name__)


class VisitorTracker:
    """
    Track visitors and manage greeting cooldowns
    Thread-safe implementation
    """
    
    def __init__(self, cooldown_minutes: int = 2, session_timeout_seconds: int = 5, db_file: Optional[str] = None):
        """
        Initialize visitor tracker
        
        Args:
            cooldown_minutes: Minutes to wait between greetings for same person
            db_file: Optional JSON file to persist visitor data
        """
        self.cooldown_minutes = cooldown_minutes
        self.session_timeout_seconds = session_timeout_seconds
        self.db_file = db_file or "visitor_tracking.json"
        self.lock = Lock()
        
        # Greeting history and active sessions
        self.greeting_history: Dict[str, datetime] = {}
        self.active_sessions: Set[str] = set()
        
        self._load_data()
        logger.info(f"👥 Visitor Tracker Ready | Cooldown: {cooldown_minutes}min | Session timeout: {session_timeout_seconds}s")
    
    def _load_data(self):
        """Load visitor data from file if exists"""
        if os.path.exists(self.db_file):
            try:
                with open(self.db_file, 'r') as f:
                    data = json.load(f)
                    # Convert ISO strings back to datetime
                    self.greeting_history = {
                        k: datetime.fromisoformat(v) 
                        for k, v in data.items()
                    }
                logger.info(f"📂 Loaded {len(self.greeting_history)} visitor records")
            except Exception as e:
                logger.error(f"Failed to load visitor data: {e}")
    
    def _save_data(self):
        """Save visitor data to file"""
        try:
            # Convert datetime to ISO strings for JSON
            data = {k: v.isoformat() for k, v in self.greeting_history.items()}
            with open(self.db_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save visitor data: {e}")
    
    def should_greet(self, visitor_id: str) -> bool:
        """Determine if visitor should be greeted (session + cooldown)."""
        with self.lock:
            # Already in an active session? Prevent re-greeting.
            if visitor_id in self.active_sessions:
                logger.debug(f"⏭️ {visitor_id} already in active session - no greeting")
                return False

            # Cooldown check
            if visitor_id in self.greeting_history:
                now = datetime.now()
                last_greeted = self.greeting_history[visitor_id]
                time_since_last = now - last_greeted
                cooldown_threshold = timedelta(minutes=self.cooldown_minutes)
                if time_since_last < cooldown_threshold:
                    remaining = int((cooldown_threshold - time_since_last).total_seconds())
                    logger.info(f"⏳ {visitor_id} in cooldown - {remaining}s remaining")
                    return False
                else:
                    logger.info(f"✅ {visitor_id} cooldown expired - can greet")
            else:
                logger.info(f"✅ {visitor_id} first time - can greet")
            return True
    
    def start_session(self, visitor_id: str):
        """Start a detection session & record greeting timestamp."""
        with self.lock:
            self.active_sessions.add(visitor_id)
            self.greeting_history[visitor_id] = datetime.now()
            logger.info(f"🎬 Started session for {visitor_id}")
            self._save_data()

    def end_session(self, visitor_id: str):
        """End a detection session for visitor."""
        with self.lock:
            if visitor_id in self.active_sessions:
                self.active_sessions.remove(visitor_id)
                logger.info(f"🔚 Ended session for {visitor_id}")
    
    def get_visitor_info(self, visitor_id: str) -> Optional[Dict]:
        """
        Get information about a visitor
        
        Args:
            visitor_id: Unique identifier for visitor
            
        Returns:
            Dict with visitor info or None if not found
        """
        with self.lock:
            if visitor_id not in self.greeting_history:
                return None
            last_greeted = self.greeting_history[visitor_id]
            time_since = datetime.now() - last_greeted
            return {
                "visitor_id": visitor_id,
                "last_greeted": last_greeted.isoformat(),
                "seconds_since_greeting": int(time_since.total_seconds()),
                "in_cooldown": time_since < timedelta(minutes=self.cooldown_minutes),
                "in_active_session": visitor_id in self.active_sessions
            }
    
    def reset_visitor(self, visitor_id: str) -> bool:
        """
        Reset cooldown for a specific visitor
        
        Args:
            visitor_id: Unique identifier for visitor
            
        Returns:
            True if visitor was found and reset
        """
        with self.lock:
            found = visitor_id in self.greeting_history
            if found:
                del self.greeting_history[visitor_id]
                self.active_sessions.discard(visitor_id)
                logger.info(f"🔄 Reset {visitor_id}")
                self._save_data()
            return found
    
    def reset_all(self):
        """Reset all visitor data"""
        with self.lock:
            self.greeting_history.clear()
            self.active_sessions.clear()
            logger.info("🔄 Reset all visitor data")
            self._save_data()
    
    def cleanup_old_entries(self, days: int = 7):
        """
        Remove visitor entries older than specified days
        
        Args:
            days: Remove entries older than this many days
        """
        with self.lock:
            now = datetime.now()
            threshold = timedelta(days=days)
            old_ids = [vid for vid, last_time in self.greeting_history.items() if now - last_time > threshold]
            for vid in old_ids:
                del self.greeting_history[vid]
            if old_ids:
                logger.info(f"🧹 Cleaned up {len(old_ids)} old visitor entries")
                self._save_data()
    
    def get_stats(self) -> Dict:
        """Get visitor tracking statistics"""
        with self.lock:
            now = datetime.now()
            cooldown_threshold = timedelta(minutes=self.cooldown_minutes)
            in_cooldown = sum(1 for last in self.greeting_history.values() if now - last < cooldown_threshold)
            return {
                "total_visitors": len(self.greeting_history),
                "in_cooldown": in_cooldown,
                "active_sessions": len(self.active_sessions),
                "cooldown_minutes": self.cooldown_minutes
            }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    tracker = VisitorTracker(cooldown_minutes=1)
    
    print("\n🧪 Testing Visitor Tracker\n")
    print("Test 1: Should greet new visitor")
    print(f"Should greet Sam? {tracker.should_greet('Sam')}")
    tracker.mark_greeted('Sam')
    
    print("\nTest 2: Should NOT greet immediately")
    print(f"Should greet Sam? {tracker.should_greet('Sam')}")
    
    print("\nTest 3: Visitor info")
    print(tracker.get_visitor_info('Sam'))
    
    print("\nTest 4: Tracker stats")
    print(tracker.get_stats())
    
    print("\n✅ Tests complete!")


