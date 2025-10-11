"""
Smart Message Orchestrator
Combines LLM-generated messages with fallback to pre-defined messages
Ensures unique greetings every time
"""

import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
import random

from .llm_message_generator import get_llm_message_generator
from .message_generator import get_message_generator

logger = logging.getLogger(__name__)


class SmartMessageOrchestrator:
    """
    Orchestrates message generation using LLM with fallback
    Tracks greeting history to ensure uniqueness
    """
    
    def __init__(self, gemini_api_key: Optional[str] = None):
        """
        Initialize Smart Message Orchestrator
        
        Args:
            gemini_api_key: Gemini API key for LLM
        """
        # Initialize LLM generator
        self.llm_generator = get_llm_message_generator(gemini_api_key)
        
        # Initialize fallback generator
        self.fallback_generator = get_message_generator()
        
        # Track recent greetings for uniqueness
        self.recent_greetings: Dict[str, List[str]] = {}
        self.max_recent = 10  # Keep last 10 greetings per employee
        
        logger.info(f"✅ Smart Message Orchestrator initialized")
        logger.info(f"   LLM: {'✓' if self.llm_generator.enabled else '✗ (using fallback)'}")
    
    def _get_time_of_day(self) -> str:
        """Get current time of day"""
        hour = datetime.now().hour
        if 5 <= hour < 12:
            return "morning"
        elif 12 <= hour < 17:
            return "afternoon"
        else:
            return "evening"
    
    def _adapt_for_emotion(self, greeting_type: str, detected_emotion: str) -> Optional[str]:
        """
        Adapt greeting type based on detected emotion
        
        Args:
            greeting_type: Current greeting type
            detected_emotion: Detected emotion (happy, sad, angry, neutral, etc.)
            
        Returns:
            Modified greeting type or None if no change
        """
        # If employee seems sad or stressed, prioritize comfort/motivation
        if detected_emotion in ['sad', 'fear', 'disgust']:
            if greeting_type not in ['birthday', 'welcome_company']:
                return 'motivation'  # Motivate/comfort them
        
        # If employee is angry, use gentle motivation instead of jokes
        elif detected_emotion == 'angry':
            if greeting_type == 'joke':
                return 'motivation'  # Don't joke if they're angry
        
        # If employee is very happy, reinforce with positive energy
        elif detected_emotion == 'happy':
            if greeting_type == 'motivation':
                return 'appreciation'  # Appreciate their positive energy
        
        return None  # No override needed
    
    def _add_to_recent(self, employee_id: str, greeting: str):
        """Add greeting to recent history"""
        if employee_id not in self.recent_greetings:
            self.recent_greetings[employee_id] = []
        
        self.recent_greetings[employee_id].append(greeting[:50])  # Store first 50 chars
        
        # Keep only recent greetings
        if len(self.recent_greetings[employee_id]) > self.max_recent:
            self.recent_greetings[employee_id] = self.recent_greetings[employee_id][-self.max_recent:]
    
    def _is_unique(self, employee_id: str, greeting: str) -> bool:
        """Check if greeting is unique enough"""
        if employee_id not in self.recent_greetings:
            return True
        
        # Check similarity with recent greetings
        greeting_start = greeting[:30].lower()
        for recent in self.recent_greetings[employee_id]:
            if recent[:30].lower() == greeting_start:
                return False
        
        return True
    
    def generate_greeting(self,
                         employee_id: str,
                         employee_name: str,
                         is_first_time: bool = False,
                         is_birthday: bool = False,
                         is_new_employee: bool = False,
                         appearance_count: int = 0,
                         detected_emotion: str = "neutral",
                         greeting_types_used: set = None) -> tuple[str, str]:
        """
        Generate a unique, contextual greeting following specific flow
        
        Flow:
        - New employee (never seen): Welcome to company
        - 1st appearance today: Time-based greeting
        - 2nd appearance: Positive thought
        - 3rd appearance: Work-related question
        - 4th appearance: Joke
        - 5th+ appearance: Motivation
        - Birthday: Always birthday greeting
        - Emotion: Adapt based on detected emotion
        
        Args:
            employee_id: Employee ID
            employee_name: Employee name
            is_first_time: Is this first appearance today?
            is_birthday: Is it employee's birthday?
            is_new_employee: Has this employee NEVER been greeted before?
            appearance_count: Number of times appeared today (0, 1, 2, 3...)
            detected_emotion: Detected emotion from facial recognition (happy, sad, angry, neutral)
            greeting_types_used: Set of greeting types already used today
            
        Returns:
            Tuple of (greeting_text, greeting_type)
        """
        if greeting_types_used is None:
            greeting_types_used = set()
        
        # Get recent greetings for context
        recent = self.recent_greetings.get(employee_id, [])
        
        # Priority 1: Birthday always takes precedence
        if is_birthday:
            greeting_type = "birthday"
        
        # Priority 2: New employee (never seen before)
        elif is_new_employee:
            greeting_type = "welcome_company"
        
        # Priority 3: Specific sequence based on appearance count
        elif appearance_count == 0:
            # First appearance today - Time-based greeting
            greeting_type = "time_based"
        elif appearance_count == 1:
            # 2nd appearance - Positive thought
            greeting_type = "positive_thought"
        elif appearance_count == 2:
            # 3rd appearance - Work-related question
            greeting_type = "work_question"
        elif appearance_count == 3:
            # 4th appearance - Joke
            greeting_type = "joke"
        else:
            # 5th+ appearance - Motivation
            greeting_type = "motivation"
        
        # Adapt based on detected emotion
        emotion_override = self._adapt_for_emotion(greeting_type, detected_emotion)
        if emotion_override:
            greeting_type = emotion_override
        
        # Build context
        context = {
            'type': greeting_type,
            'time_of_day': self._get_time_of_day(),
            'is_first_time': is_first_time,
            'is_birthday': is_birthday,
            'is_new_employee': is_new_employee,
            'appearance_count': appearance_count,
            'detected_emotion': detected_emotion,
            'previous_greetings': recent
        }
        
        # Try LLM generation first
        greeting = None
        max_attempts = 3
        
        for attempt in range(max_attempts):
            if self.llm_generator.enabled:
                greeting = self.llm_generator.generate_greeting(employee_name, context)
                
                if greeting and self._is_unique(employee_id, greeting):
                    logger.info(f"🤖 LLM greeting generated for {employee_name}")
                    break
                elif greeting:
                    logger.debug(f"🔄 LLM greeting not unique, retrying... (attempt {attempt + 1})")
                    greeting = None
        
        # Fallback to pre-defined messages if LLM fails
        if not greeting:
            logger.debug(f"📝 Using fallback generator for {employee_name}")
            greeting, _ = self.fallback_generator.generate_unique_greeting(
                employee_name,
                is_first_time,
                is_birthday,
                greeting_types_used
            )
        
        # Track this greeting
        self._add_to_recent(employee_id, greeting)
        
        return (greeting, greeting_type)
    
    def generate_birthday_greeting(self, employee_id: str, employee_name: str) -> str:
        """Generate special birthday greeting"""
        # Try LLM first
        if self.llm_generator.enabled:
            greeting = self.llm_generator.generate_birthday_greeting(employee_name)
            if greeting:
                self._add_to_recent(employee_id, greeting)
                return greeting
        
        # Fallback
        greeting = self.fallback_generator.get_birthday_greeting(employee_name)
        self._add_to_recent(employee_id, greeting)
        return greeting
    
    def generate_welcome_greeting(self, employee_id: str, employee_name: str) -> str:
        """Generate welcome greeting for first-time today"""
        # Try LLM first
        if self.llm_generator.enabled:
            greeting = self.llm_generator.generate_welcome_greeting(employee_name)
            if greeting:
                self._add_to_recent(employee_id, greeting)
                return greeting
        
        # Fallback
        greeting = self.fallback_generator.get_first_time_greeting(employee_name)
        self._add_to_recent(employee_id, greeting)
        return greeting


# Singleton instance
_orchestrator_instance: Optional[SmartMessageOrchestrator] = None


def get_smart_message_orchestrator(gemini_api_key: Optional[str] = None) -> SmartMessageOrchestrator:
    """Get or create SmartMessageOrchestrator singleton instance"""
    global _orchestrator_instance
    
    if _orchestrator_instance is None:
        _orchestrator_instance = SmartMessageOrchestrator(gemini_api_key)
    
    return _orchestrator_instance

