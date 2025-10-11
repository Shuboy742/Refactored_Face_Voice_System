"""
Enhanced Greeting Orchestrator
Integrates LLM message generation with voice synthesis
Smart, contextual, unique greetings every time
"""

import logging
from datetime import datetime, date
from typing import Optional, Dict, Any
from pathlib import Path

from .smart_message_orchestrator import get_smart_message_orchestrator
from .xtts_voice_cloner import get_voice_cloner
from .production_voice_assistant import get_production_voice_assistant
from .greeting_manager import GreetingManager
from .db_users import get_user_by_id

logger = logging.getLogger(__name__)


class EnhancedGreetingOrchestrator:
    """
    Orchestrates the complete greeting workflow:
    1. Check if employee should be greeted (cooldown)
    2. Gather context (birthday, first-time, etc.)
    3. Generate unique message using LLM
    4. Convert to speech using Coqui XTTS-v2 (with gTTS fallback)
    5. Play greeting
    6. Track greeting history
    """
    
    def __init__(self,
                 gemini_api_key: Optional[str] = None,
                 cooldown_minutes: float = 0.25,  # 15 seconds default for continuous greetings
                 voice_sample_path: Optional[str] = None):
        """
        Initialize Enhanced Greeting Orchestrator
        
        Args:
            gemini_api_key: Gemini API key for LLM
            cooldown_minutes: Minutes between greetings (0.25 = 15 seconds for continuous engagement)
            voice_sample_path: Path to Sulafat voice sample for cloning
        """
        self.cooldown_minutes = cooldown_minutes
        self.cooldown_seconds = int(cooldown_minutes * 60)
        
        # Initialize components
        self.message_orchestrator = get_smart_message_orchestrator(gemini_api_key)
        
        # Initialize voice cloner (XTTSv2 with Sulafat)
        self.voice_cloner = None
        sulafat_ref = voice_sample_path or "voice_samples/reference/sulafat_reference_1.wav"
        if Path(sulafat_ref).exists():
            try:
                self.voice_cloner = get_voice_cloner(sulafat_ref)
                if self.voice_cloner.available:
                    logger.info(f"✅ XTTSv2 Sulafat voice cloning enabled!")
            except Exception as e:
                logger.warning(f"⚠️  XTTSv2 initialization failed: {e}")
                self.voice_cloner = None
        
        # Fallback voice assistant
        self.voice_assistant = get_production_voice_assistant(output_dir="outputs/voice")
        self.greeting_manager = GreetingManager()
        
        logger.info("✅ Enhanced Greeting Orchestrator initialized")
        logger.info(f"   Cooldown: {cooldown_minutes} minutes")
        logger.info(f"   LLM: {'✓' if self.message_orchestrator.llm_generator.enabled else '✗'}")
        logger.info(f"   Voice Cloning (XTTSv2): {'✓' if (self.voice_cloner and self.voice_cloner.available) else '✗'}")
        logger.info(f"   Fallback (gTTS): ✓")
    
    def _is_birthday(self, employee_data: Dict[str, Any]) -> bool:
        """
        Check if today is employee's birthday
        
        Args:
            employee_data: Employee data dictionary
            
        Returns:
            True if birthday, False otherwise
        """
        try:
            dob_str = employee_data.get('dob') or employee_data.get('date_of_birth')
            if not dob_str:
                return False
            
            # Parse DOB
            if isinstance(dob_str, str):
                dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
            else:
                dob = dob_str
            
            today = date.today()
            
            # Check if month and day match
            return dob.month == today.month and dob.day == today.day
            
        except Exception as e:
            logger.debug(f"⚠️  Failed to check birthday: {e}")
            return False
    
    def _get_employee_context(self, employee_id: str) -> Dict[str, Any]:
        """
        Get employee context from database
        
        Args:
            employee_id: Employee ID
            
        Returns:
            Employee context dictionary
        """
        try:
            # Try to get from database
            employee_data = get_user_by_id(employee_id)
            
            if employee_data:
                return {
                    'name': employee_data.get('name', 'Employee'),
                    'position': employee_data.get('position'),
                    'department': employee_data.get('department'),
                    'dob': employee_data.get('dob'),
                    'is_birthday': self._is_birthday(employee_data)
                }
            
        except Exception as e:
            logger.debug(f"⚠️  Failed to get employee context: {e}")
        
        return {
            'name': 'Employee',
            'position': None,
            'department': None,
            'dob': None,
            'is_birthday': False
        }
    
    def greet_employee(self,
                      employee_id: str,
                      employee_name: Optional[str] = None,
                      detected_emotion: str = "neutral",
                      play_audio: bool = True) -> Optional[Dict[str, Any]]:
        """
        Generate and play greeting for employee with emotion-aware sequence
        
        Args:
            employee_id: Employee ID
            employee_name: Employee name (optional, will lookup if not provided)
            detected_emotion: Detected emotion from facial recognition (happy, sad, angry, neutral, etc.)
            play_audio: Whether to play audio greeting
            
        Returns:
            Dictionary with greeting details or None if skipped
        """
        try:
            # Get employee context
            context = self._get_employee_context(employee_id)
            if not employee_name:
                employee_name = context['name']
            
            is_birthday = context['is_birthday']
            
            # Check if should greet (cooldown)
            if not self.greeting_manager.should_greet(
                employee_id,
                employee_name,
                self.cooldown_seconds
            ):
                logger.debug(f"⏰ Cooldown active for {employee_name}")
                return None
            
            # Check if first time today
            is_first_time = self.greeting_manager.is_first_time_today(employee_id)
            
            # Check if brand new employee (never greeted before)
            is_new_employee = self.greeting_manager.is_new_employee(employee_id)
            
            # Get appearance count today (for greeting sequence)
            appearance_count = self.greeting_manager.get_appearance_count_today(employee_id)
            
            # Get greeting types used today
            greeting_types_used = self.greeting_manager.get_used_greeting_types(employee_id)
            
            # Generate unique greeting message using LLM with full context
            logger.info(f"🤖 Generating greeting for {employee_name}")
            logger.info(f"   New: {is_new_employee}, First today: {is_first_time}, Appearance: {appearance_count + 1}")
            logger.info(f"   Birthday: {is_birthday}, Emotion: {detected_emotion}")
            
            greeting_text, greeting_type = self.message_orchestrator.generate_greeting(
                employee_id=employee_id,
                employee_name=employee_name,
                is_first_time=is_first_time,
                is_birthday=is_birthday,
                is_new_employee=is_new_employee,
                appearance_count=appearance_count,
                detected_emotion=detected_emotion,
                greeting_types_used=greeting_types_used
            )
            
            logger.info(f"💬 Greeting: \"{greeting_text}\"")
            
            # Generate audio using XTTSv2 Sulafat cloning (with gTTS fallback)
            audio_file = None
            
            # Try XTTSv2 Sulafat cloning first (if available)
            if self.voice_cloner and self.voice_cloner.available:
                logger.info(f"🎤 Generating with XTTSv2 Sulafat cloning for {employee_name}...")
                
                # Determine emotion based on greeting type
                emotion_map = {
                    'birthday': 'birthday',
                    'welcome_company': 'neutral',
                    'time_based': 'neutral',
                    'positive_thought': 'energetic',
                    'work_question': 'neutral',
                    'motivation': 'energetic',
                    'joke': 'happy',
                    'appreciation': 'happy',
                    'energy': 'energetic',
                    'general': 'neutral'
                }
                emotion = emotion_map.get(greeting_type, 'neutral')
                
                # Create output filename
                timestamp = datetime.now().strftime('%H%M%S')
                output_file = f"outputs/voice/{datetime.now().strftime('%Y-%m-%d')}/{employee_id}_{timestamp}.wav"
                Path(output_file).parent.mkdir(parents=True, exist_ok=True)
                
                audio_file = self.voice_cloner.generate_with_emotion(
                    text=greeting_text,
                    emotion=emotion,
                    output_path=output_file
                )
                
                if audio_file:
                    logger.info(f"✅ Used XTTSv2 Sulafat cloning for {employee_name}")
                    
                    # Don't play audio on server (browser will play it)
                    # Audio will be served to browser via /outputs/voice/ endpoint
                else:
                    logger.warning(f"⚠️  XTTSv2 failed, using gTTS fallback...")
            
            # Fallback to gTTS if XTTSv2 not available or failed
            if not audio_file:
                logger.info(f"🎤 Using gTTS Indian English for {employee_name}...")
                audio_file = self.voice_assistant.generate_greeting(
                    text=greeting_text,
                    employee_id=employee_id,
                    employee_name=employee_name,
                    play_audio=False  # Don't play on server, browser will play it
                )
            
            if not audio_file:
                logger.error(f"❌ Failed to generate audio for {employee_name}")
                return None
            
            # Record greeting
            self.greeting_manager.record_greeting(
                employee_id=employee_id,
                employee_name=employee_name,
                greeting_text=greeting_text,
                greeting_type=greeting_type,
                audio_file=audio_file
            )
            
            logger.info(f"✅ Greeted {employee_name} successfully")
            
            return {
                'employee_id': employee_id,
                'employee_name': employee_name,
                'greeting_text': greeting_text,
                'greeting_type': greeting_type,
                'audio_file': audio_file,
                'is_first_time': is_first_time,
                'is_birthday': is_birthday,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Error greeting employee {employee_id}: {e}")
            return None
    
    def get_greeting_stats(self, employee_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get greeting statistics
        
        Args:
            employee_id: Employee ID (optional, for specific employee stats)
            
        Returns:
            Statistics dictionary
        """
        if employee_id:
            return self.greeting_manager.get_employee_stats(employee_id)
        else:
            return self.greeting_manager.get_overall_stats()
    
    def reset_daily_greetings(self):
        """Reset daily greeting state (called at midnight)"""
        self.greeting_manager.reset_daily_state()
        logger.info("🔄 Daily greeting state reset")
    
    def setup_voice_sample(self):
        """Generate a sample voice file for Sulafat voice cloning"""
        logger.info("🎤 Generating Sulafat voice sample...")
        
        sample_text = "Hello! Welcome to Stark Digital Media Services. I am your friendly voice assistant, here to greet you every day with warmth and positivity!"
        
        sample_file = self.voice_assistant.generate_sample_voice(sample_text)
        
        if sample_file:
            self.voice_assistant.set_voice_sample(sample_file)
            logger.info(f"✅ Voice sample ready: {sample_file}")
            return sample_file
        else:
            logger.error("❌ Failed to generate voice sample")
            return None


# Singleton instance
_enhanced_orchestrator_instance: Optional[EnhancedGreetingOrchestrator] = None


def get_enhanced_greeting_orchestrator(
    gemini_api_key: Optional[str] = None,
    cooldown_minutes: int = 60,
    voice_sample_path: Optional[str] = None
) -> EnhancedGreetingOrchestrator:
    """Get or create EnhancedGreetingOrchestrator singleton instance"""
    global _enhanced_orchestrator_instance
    
    if _enhanced_orchestrator_instance is None:
        _enhanced_orchestrator_instance = EnhancedGreetingOrchestrator(
            gemini_api_key=gemini_api_key,
            cooldown_minutes=cooldown_minutes,
            voice_sample_path=voice_sample_path
        )
    
    return _enhanced_orchestrator_instance

