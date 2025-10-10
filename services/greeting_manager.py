"""
Greeting Manager Service
Tracks employee greetings to prevent repetition and manages greeting state
"""

import json
import logging
from pathlib import Path
from datetime import datetime, date, time as datetime_time, timedelta
from typing import Optional, Dict, Any, Set
import threading

logger = logging.getLogger(__name__)


class GreetingManager:
    """Manages greeting history and prevents repetition"""
    
    def __init__(self, state_file: str = "/home/stark/Desktop/Lost---Found-2.0/data/greeting_state.json"):
        """
        Initialize Greeting Manager
        
        Args:
            state_file: Path to JSON file for storing greeting state
        """
        self.state_file = Path(state_file)
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        
        # In-memory state
        self.greeting_state: Dict[str, Any] = {}
        self.lock = threading.Lock()
        
        # Load existing state
        self._load_state()
        
        logger.info(f"✅ Greeting Manager initialized")
    
    def _load_state(self):
        """Load greeting state from file"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    self.greeting_state = json.load(f)
                logger.info(f"📁 Loaded greeting state for {len(self.greeting_state)} employees")
            except Exception as e:
                logger.error(f"❌ Failed to load greeting state: {e}")
                self.greeting_state = {}
        else:
            self.greeting_state = {}
    
    def _save_state(self):
        """Save greeting state to file"""
        try:
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(self.greeting_state, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"❌ Failed to save greeting state: {e}")
    
    def should_greet(self, employee_id: str, employee_name: str, cooldown_seconds: int = 300) -> bool:
        """
        Check if employee should be greeted (cooldown period)
        
        Args:
            employee_id: Employee ID
            employee_name: Employee name
            cooldown_seconds: Minimum seconds between greetings (default: 5 minutes)
            
        Returns:
            True if should greet, False if in cooldown
        """
        with self.lock:
            today = datetime.now().date().isoformat()
            now = datetime.now()
            
            # Initialize employee state if not exists
            if employee_id not in self.greeting_state:
                self.greeting_state[employee_id] = {
                    "name": employee_name,
                    "first_seen_date": today,
                    "last_greeted": None,
                    "greetings_today": [],
                    "total_greetings": 0,
                    "greeting_types_used": []
                }
            
            employee = self.greeting_state[employee_id]
            
            # Check if last greeting was recent (cooldown)
            if employee.get("last_greeted"):
                try:
                    last_greeted = datetime.fromisoformat(employee["last_greeted"])
                    seconds_since_last = (now - last_greeted).total_seconds()
                    
                    if seconds_since_last < cooldown_seconds:
                        logger.debug(f"⏰ Cooldown active for {employee_name} ({int(seconds_since_last)}s / {cooldown_seconds}s)")
                        return False
                except Exception as e:
                    logger.warning(f"⚠️ Failed to parse last_greeted time: {e}")
            
            return True
    
    def mark_greeted(self, employee_id: str, employee_name: str, greeting_type: str, greeting_text: str):
        """
        Mark employee as greeted and save the greeting
        
        Args:
            employee_id: Employee ID
            employee_name: Employee name
            greeting_type: Type of greeting (welcome, time_based, birthday, joke, quote, motivation)
            greeting_text: The actual greeting text
        """
        with self.lock:
            today = datetime.now().date().isoformat()
            now = datetime.now()
            
            # Initialize or get employee state
            if employee_id not in self.greeting_state:
                self.greeting_state[employee_id] = {
                    "name": employee_name,
                    "first_seen_date": today,
                    "last_greeted": None,
                    "greetings_today": [],
                    "total_greetings": 0,
                    "greeting_types_used": []
                }
            
            employee = self.greeting_state[employee_id]
            
            # Reset daily greetings if new day
            if employee.get("last_greeted"):
                try:
                    last_greeted_date = datetime.fromisoformat(employee["last_greeted"]).date()
                    if last_greeted_date.isoformat() != today:
                        employee["greetings_today"] = []
                        employee["greeting_types_used"] = []
                except Exception:
                    pass
            
            # Update state
            employee["last_greeted"] = now.isoformat()
            employee["total_greetings"] = employee.get("total_greetings", 0) + 1
            
            # Track greeting type
            if greeting_type not in employee.get("greeting_types_used", []):
                if "greeting_types_used" not in employee:
                    employee["greeting_types_used"] = []
                employee["greeting_types_used"].append(greeting_type)
            
            # Save greeting details
            greeting_record = {
                "type": greeting_type,
                "text": greeting_text,
                "timestamp": now.isoformat()
            }
            
            if "greetings_today" not in employee:
                employee["greetings_today"] = []
            employee["greetings_today"].append(greeting_record)
            
            # Save to disk
            self._save_state()
            
            logger.info(f"✅ Marked {employee_name} as greeted (type: {greeting_type}, total: {employee['total_greetings']})")
    
    def is_first_time_today(self, employee_id: str) -> bool:
        """
        Check if this is the first time seeing employee today
        
        Args:
            employee_id: Employee ID
            
        Returns:
            True if first appearance today
        """
        with self.lock:
            if employee_id not in self.greeting_state:
                return True
            
            employee = self.greeting_state[employee_id]
            today = datetime.now().date().isoformat()
            
            # Check if greeted today
            if employee.get("greetings_today"):
                try:
                    # Check if any greeting is from today
                    for greeting in employee["greetings_today"]:
                        greeting_date = datetime.fromisoformat(greeting["timestamp"]).date().isoformat()
                        if greeting_date == today:
                            return False
                except Exception:
                    pass
            
            return True
    
    def get_used_greeting_types(self, employee_id: str) -> Set[str]:
        """
        Get set of greeting types already used for employee today
        
        Args:
            employee_id: Employee ID
            
        Returns:
            Set of greeting types used
        """
        with self.lock:
            if employee_id not in self.greeting_state:
                return set()
            
            employee = self.greeting_state[employee_id]
            today = datetime.now().date().isoformat()
            
            # Reset if not from today
            if employee.get("last_greeted"):
                try:
                    last_date = datetime.fromisoformat(employee["last_greeted"]).date().isoformat()
                    if last_date != today:
                        return set()
                except Exception:
                    pass
            
            return set(employee.get("greeting_types_used", []))
    
    def get_greeting_count_today(self, employee_id: str) -> int:
        """
        Get number of times employee was greeted today
        
        Args:
            employee_id: Employee ID
            
        Returns:
            Number of greetings today
        """
        with self.lock:
            if employee_id not in self.greeting_state:
                return 0
            
            employee = self.greeting_state[employee_id]
            today = datetime.now().date().isoformat()
            
            # Count greetings from today
            count = 0
            for greeting in employee.get("greetings_today", []):
                try:
                    greeting_date = datetime.fromisoformat(greeting["timestamp"]).date().isoformat()
                    if greeting_date == today:
                        count += 1
                except Exception:
                    pass
            
            return count
    
    def cleanup_old_data(self, days_to_keep: int = 30):
        """
        Cleanup old greeting data to prevent state file from growing too large
        
        Args:
            days_to_keep: Number of days of history to keep
        """
        with self.lock:
            cutoff_date = (datetime.now().date() - timedelta(days=days_to_keep)).isoformat()
            
            for employee_id in list(self.greeting_state.keys()):
                employee = self.greeting_state[employee_id]
                
                # Remove old daily greetings
                if "greetings_today" in employee:
                    employee["greetings_today"] = [
                        g for g in employee["greetings_today"]
                        if datetime.fromisoformat(g["timestamp"]).date().isoformat() >= cutoff_date
                    ]
            
            self._save_state()
            logger.info(f"🧹 Cleaned up greeting data (kept last {days_to_keep} days)")


# Singleton instance
_greeting_manager_instance: Optional[GreetingManager] = None


def get_greeting_manager() -> GreetingManager:
    """Get or create GreetingManager singleton instance"""
    global _greeting_manager_instance
    
    if _greeting_manager_instance is None:
        _greeting_manager_instance = GreetingManager()
    
    return _greeting_manager_instance

