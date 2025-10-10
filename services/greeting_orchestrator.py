"""
Greeting Orchestrator Service
Main service that coordinates voice assistant, greeting manager, and message generator
to provide intelligent employee greetings
"""

import logging
from datetime import datetime, date
from typing import Optional, Dict, Any
from pathlib import Path

from services.voice_assistant import get_voice_assistant
from services.greeting_manager import get_greeting_manager
from services.message_generator import get_message_generator
from services.db_users import get_user_by_id

logger = logging.getLogger(__name__)


class GreetingOrchestrator:
    """Orchestrates intelligent employee greetings"""
    
    def __init__(self, gemini_api_key: Optional[str] = None):
        """
        Initialize Greeting Orchestrator
        
        Args:
            gemini_api_key: Gemini API key for voice synthesis
        """
        self.voice_assistant = get_voice_assistant(gemini_api_key)
        self.greeting_manager = get_greeting_manager()
        self.message_generator = get_message_generator()
        
        logger.info("✅ Greeting Orchestrator initialized")
    
    def check_birthday(self, employee_id: str) -> bool:
        """
        Check if today is employee's birthday
        
        Args:
            employee_id: Employee ID
            
        Returns:
            True if today is birthday
        """
        try:
            user = get_user_by_id(employee_id)
            if not user or not user.get('dob'):
                return False
            
            dob = user['dob']
            today = datetime.now().date()
            
            # Check if month and day match
            if dob.month == today.month and dob.day == today.day:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Error checking birthday for {employee_id}: {e}")
            return False
    
    def greet_employee(self, 
                      employee_id: str, 
                      employee_name: str,
                      cooldown_seconds: int = 300) -> Optional[Dict[str, Any]]:
        """
        Greet an employee with voice assistant
        
        Args:
            employee_id: Employee ID (e.g., "001", "002")
            employee_name: Employee name
            cooldown_seconds: Minimum seconds between greetings (default: 5 minutes)
            
        Returns:
            Dictionary with greeting info or None if skipped
        """
        try:
            # Check if should greet (cooldown check)
            if not self.greeting_manager.should_greet(employee_id, employee_name, cooldown_seconds):
                logger.debug(f"⏭️ Skipping greeting for {employee_name} (cooldown active)")
                return None
            
            # Check if first time today
            is_first_time = self.greeting_manager.is_first_time_today(employee_id)
            
            # Check birthday
            is_birthday = self.check_birthday(employee_id)
            
            # Get used greeting types
            used_types = self.greeting_manager.get_used_greeting_types(employee_id)
            
            # Generate unique greeting
            greeting_text, greeting_type = self.message_generator.generate_unique_greeting(
                name=employee_name,
                is_first_time=is_first_time,
                is_birthday=is_birthday,
                used_types=used_types
            )
            
            logger.info(f"🎙️ Greeting {employee_name} ({greeting_type}): '{greeting_text[:50]}...'")
            
            # Generate and play voice
            audio_path = self.voice_assistant.speak(
                text=greeting_text,
                emotion="energetic",
                play=True
            )
            
            # Mark as greeted
            self.greeting_manager.mark_greeted(
                employee_id=employee_id,
                employee_name=employee_name,
                greeting_type=greeting_type,
                greeting_text=greeting_text
            )
            
            # Return greeting info
            result = {
                "success": True,
                "employee_id": employee_id,
                "employee_name": employee_name,
                "greeting_type": greeting_type,
                "greeting_text": greeting_text,
                "audio_path": audio_path,
                "is_first_time": is_first_time,
                "is_birthday": is_birthday,
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"✅ Greeted {employee_name} successfully")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error greeting employee {employee_name}: {e}", exc_info=True)
            return None
    
    def get_greeting_stats(self, employee_id: str) -> Dict[str, Any]:
        """
        Get greeting statistics for an employee
        
        Args:
            employee_id: Employee ID
            
        Returns:
            Dictionary with statistics
        """
        try:
            count_today = self.greeting_manager.get_greeting_count_today(employee_id)
            used_types = self.greeting_manager.get_used_greeting_types(employee_id)
            is_first_time = self.greeting_manager.is_first_time_today(employee_id)
            
            return {
                "employee_id": employee_id,
                "greetings_today": count_today,
                "is_first_time_today": is_first_time,
                "greeting_types_used": list(used_types),
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"❌ Error getting stats for {employee_id}: {e}")
            return {}


# Singleton instance
_greeting_orchestrator_instance: Optional[GreetingOrchestrator] = None


def get_greeting_orchestrator(gemini_api_key: Optional[str] = None) -> GreetingOrchestrator:
    """Get or create GreetingOrchestrator singleton instance"""
    global _greeting_orchestrator_instance
    
    if _greeting_orchestrator_instance is None:
        _greeting_orchestrator_instance = GreetingOrchestrator(gemini_api_key)
    
    return _greeting_orchestrator_instance

