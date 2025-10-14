"""
ElevenLabs Greeting Orchestrator
Integrates LLM message generation with Multiple TTS providers
Fast, natural-sounding greetings with fallback support
Priority: Sarvam AI > ElevenLabs > XTTS-v2 > gTTS
"""

import logging
from datetime import datetime, date
from typing import Optional, Dict, Any
from pathlib import Path

from .smart_message_orchestrator import get_smart_message_orchestrator
from .greeting_manager import GreetingManager
from .db_users import get_user_by_id
from .pronunciation_mapper import get_tts_pronunciation
from .dynamic_phonetic_converter import get_smart_pronunciation_system  # Keep for fallback
from .dynamic_pronunciation_engine import get_dynamic_pronunciation, get_hybrid_pronunciation_system
from .advanced_pronunciation_system import get_advanced_pronunciation_system  # Enhanced system
from .marathi_name_translator import get_marathi_translator  # Devanagari translation for perfect pronunciation

# Voice assistants in priority order
# Priority 1: Sarvam AI
try:
    from .sarvam_voice_assistant import get_sarvam_voice_assistant
    SARVAM_AVAILABLE = True
except ImportError:
    SARVAM_AVAILABLE = False

# Priority 2: ElevenLabs
try:
    from .elevenlabs_voice_assistant import get_elevenlabs_voice_assistant
    ELEVENLABS_AVAILABLE = True
except ImportError:
    ELEVENLABS_AVAILABLE = False

# Priority 3: XTTS-v2
try:
    from .xtts_voice_cloner import get_voice_cloner
    XTTS_AVAILABLE = True
except ImportError:
    XTTS_AVAILABLE = False

# Priority 4: gTTS (final fallback)
try:
    from .production_voice_assistant import get_production_voice_assistant
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False

logger = logging.getLogger(__name__)


class ElevenLabsGreetingOrchestrator:
    """
    Orchestrates the complete greeting workflow with Multiple TTS providers:
    1. Check if employee should be greeted (cooldown)
    2. Gather context (birthday, first-time, emotion, etc.)
    3. Generate unique message using LLM
    4. Convert to speech using voice assistants (Sarvam AI > ElevenLabs > XTTS > gTTS)
    5. Track greeting history
    
    Preserves all facial detection and emotion recognition functionality
    """
    
    def __init__(self,
                 gemini_api_key: Optional[str] = None,
                 sarvam_api_key: Optional[str] = None,
                 elevenlabs_api_key: Optional[str] = None,
                 voice_id: Optional[str] = None,
                 cooldown_minutes: float = 0.25,
                 voice_sample_path: Optional[str] = None,
                 sarvam_speaker: str = "anushka"):
        """
        Initialize Multi-Voice Greeting Orchestrator with fallback support
        
        Args:
            gemini_api_key: Gemini API key for LLM message generation
            sarvam_api_key: Sarvam AI API key (defaults to env SARVAM_API_KEY)
            elevenlabs_api_key: ElevenLabs API key (defaults to env ELEVEN_API_KEY)
            voice_id: ElevenLabs voice ID (defaults to Ayesha's ID)
            cooldown_minutes: Minutes between greetings (0.25 = 15 seconds)
            voice_sample_path: Path to Sulafat voice sample for XTTS fallback
            sarvam_speaker: Sarvam AI speaker (anushka, meera, arvind, madhuri)
        """
        self.cooldown_minutes = cooldown_minutes
        self.cooldown_seconds = int(cooldown_minutes * 60)
        
        # Initialize LLM message generator
        self.message_orchestrator = get_smart_message_orchestrator(gemini_api_key)
        
        # Priority 1: Initialize Sarvam AI voice assistant (PRIMARY)
        self.sarvam_assistant = None
        self.sarvam_available = False
        if SARVAM_AVAILABLE:
            try:
                self.sarvam_assistant = get_sarvam_voice_assistant(
                    api_key=sarvam_api_key,
                    speaker=sarvam_speaker,
                    output_dir="outputs/voice"
                )
                self.sarvam_available = self.sarvam_assistant.available
                if self.sarvam_available:
                    logger.info(f"✅ Sarvam AI ({sarvam_speaker}) primary voice enabled!")
            except Exception as e:
                logger.warning(f"⚠️  Failed to initialize Sarvam AI: {e}")
        
        # Priority 2: Initialize ElevenLabs voice assistant (FALLBACK 1)
        self.voice_assistant = None
        self.elevenlabs_available = False
        if ELEVENLABS_AVAILABLE:
            try:
                self.voice_assistant = get_elevenlabs_voice_assistant(
                    api_key=elevenlabs_api_key,
                    voice_id=voice_id,
                    output_dir="outputs/voice"
                )
                self.elevenlabs_available = self.voice_assistant.available
                if self.elevenlabs_available:
                    logger.info(f"✅ ElevenLabs (Ayesha) fallback 1 enabled!")
            except Exception as e:
                logger.warning(f"⚠️  Failed to initialize ElevenLabs: {e}")
        
        # Priority 3: Initialize XTTS-v2 Sulafat voice cloner (FALLBACK 2)
        self.xtts_cloner = None
        self.xtts_available = False
        if XTTS_AVAILABLE:
            sulafat_ref = voice_sample_path or "voice_samples/reference/sulafat_reference_1.wav"
            if Path(sulafat_ref).exists():
                try:
                    self.xtts_cloner = get_voice_cloner(sulafat_ref)
                    self.xtts_available = self.xtts_cloner.available
                    if self.xtts_available:
                        logger.info(f"✅ XTTS-v2 Sulafat fallback 2 enabled!")
                except Exception as e:
                    logger.warning(f"⚠️  XTTS initialization failed: {e}")
        
        # Priority 4: Initialize gTTS Indian English (FALLBACK 3)
        self.gtts_assistant = None
        self.gtts_available = False
        if GTTS_AVAILABLE:
            try:
                self.gtts_assistant = get_production_voice_assistant(output_dir="outputs/voice")
                self.gtts_available = self.gtts_assistant.available
                if self.gtts_available:
                    logger.info(f"✅ gTTS Indian fallback 3 enabled!")
            except Exception as e:
                logger.warning(f"⚠️  gTTS initialization failed: {e}")
        
        # Initialize greeting manager
        self.greeting_manager = GreetingManager()
        
        logger.info("✅ Multi-Voice Greeting Orchestrator initialized (with fallbacks)")
        logger.info(f"   Cooldown: {cooldown_minutes} minutes ({self.cooldown_seconds} seconds)")
        logger.info(f"   LLM: {'✓' if self.message_orchestrator.llm_generator.enabled else '✗'}")
        logger.info(f"   Priority 1 - Sarvam AI: {'✓' if self.sarvam_available else '✗'}")
        logger.info(f"   Priority 2 - ElevenLabs: {'✓' if self.elevenlabs_available else '✗'}")
        logger.info(f"   Priority 3 - XTTS-v2 Sulafat: {'✓' if self.xtts_available else '✗'}")
        logger.info(f"   Priority 4 - gTTS Indian: {'✓' if self.gtts_available else '✗'}")
    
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
                      play_audio: bool = True,
                      voice_description: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Generate and play greeting for employee with emotion-aware voice
        
        Args:
            employee_id: Employee ID
            employee_name: Employee name (optional, will lookup if not provided)
            detected_emotion: Detected emotion from facial recognition (happy, sad, angry, neutral, etc.)
            play_audio: Whether to play audio greeting (False for browser playback)
            
        Returns:
            Dictionary with greeting details or None if skipped
        """
        try:
            # Check if any voice assistant is available
            if not (self.sarvam_available or self.elevenlabs_available or self.xtts_available or self.gtts_available):
                logger.error("❌ No voice assistant available")
                return None
            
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
            
            # Convert display name to Marathi Devanagari for perfect pronunciation
            # Devanagari script is phonetic, so TTS pronounces it correctly
            try:
                marathi_translator = get_marathi_translator()
                devanagari_name, metadata = marathi_translator.translate_full_name(employee_name)
                
                if devanagari_name != employee_name and metadata['confidence'] > 0.5:
                    logger.info(f"🇮🇳 Marathi Devanagari: '{employee_name}' → '{devanagari_name}' (confidence: {metadata['confidence']:.0%})")
                    logger.debug(f"   Methods used: {', '.join(metadata['methods'])}")
                    
                    # Replace name in greeting text with Devanagari version
                    greeting_text = greeting_text.replace(employee_name, devanagari_name)
                    
                else:
                    # Fallback to advanced pronunciation system
                    logger.debug(f"⚠️ Devanagari translation unavailable, using phonetic system")
                    
                    advanced_system = get_advanced_pronunciation_system()
                    result = advanced_system.get_pronunciation(employee_name)
                    
                    if result.phonetic != employee_name:
                        logger.info(f"📢 Phonetic fallback ({result.method}): '{employee_name}' → '{result.phonetic}' (confidence: {result.confidence:.0%})")
                        greeting_text = greeting_text.replace(employee_name, result.phonetic)
                        
                        # Log if low confidence
                        if result.confidence < 0.7:
                            logger.warning(f"⚠️ Low confidence pronunciation: '{employee_name}' → '{result.phonetic}' ({result.confidence:.0%})")
                            logger.info(f"💡 Consider adding Devanagari mapping for better results")
                    
            except Exception as e:
                logger.warning(f"⚠️ Devanagari translation failed, using phonetic fallback: {e}")
                
                # Fallback to advanced pronunciation system
                try:
                    advanced_system = get_advanced_pronunciation_system()
                    result = advanced_system.get_pronunciation(employee_name)
                    
                    if result.phonetic != employee_name:
                        logger.info(f"📢 Phonetic fallback: '{employee_name}' → '{result.phonetic}'")
                        greeting_text = greeting_text.replace(employee_name, result.phonetic)
                        
                except Exception as e2:
                    logger.warning(f"⚠️ All pronunciation methods failed: {e2}")
                    # Keep original name as last resort
            
            # Map greeting type and detected emotion to voice emotion
            voice_emotion = self._map_to_voice_emotion(detected_emotion, greeting_type)
            
            # Try voice assistants in priority order
            audio_file = None
            voice_method = None
            
            # Priority 1: Sarvam AI (PRIMARY)
            if self.sarvam_available and audio_file is None:
                try:
                    logger.info(f"🎤 [Primary] Generating with Sarvam AI - Emotion: {voice_emotion}")
                    
                    audio_file = self.sarvam_assistant.generate_greeting(
                        text=greeting_text,
                        employee_id=employee_id,
                        employee_name=employee_name,
                        emotion=voice_emotion,
                        play_audio=play_audio,
                        use_cache=True
                    )
                    
                    if audio_file:
                        voice_method = f"Sarvam AI ({self.sarvam_assistant.speaker.title()})"
                        logger.info(f"✅ [Primary] Used Sarvam AI successfully")
                    else:
                        logger.warning(f"⚠️  [Primary] Sarvam AI returned no audio, trying fallback...")
                        
                except Exception as e:
                    logger.warning(f"⚠️  [Primary] Sarvam AI failed: {e}, trying fallback...")
            
            # Priority 2: ElevenLabs (FALLBACK 1)
            if self.elevenlabs_available and audio_file is None:
                try:
                    logger.info(f"🎤 [Fallback 1] Generating with ElevenLabs (Ayesha) - Emotion: {voice_emotion}")
                    
                    audio_file = self.voice_assistant.generate_greeting(
                        text=greeting_text,
                        employee_id=employee_id,
                        employee_name=employee_name,
                        emotion=voice_emotion,
                        play_audio=play_audio,
                        use_cache=True,
                        voice_description=voice_description
                    )
                    
                    if audio_file:
                        voice_method = "ElevenLabs (Ayesha)"
                        logger.info(f"✅ [Fallback 1] Used ElevenLabs successfully")
                    else:
                        logger.warning(f"⚠️  [Fallback 1] ElevenLabs returned no audio, trying next fallback...")
                        
                except Exception as e:
                    logger.warning(f"⚠️  [Fallback 1] ElevenLabs failed: {e}, trying next fallback...")
            
            # Priority 3: XTTS-v2 Sulafat (FALLBACK 2)
            if self.xtts_available and audio_file is None:
                try:
                    logger.info(f"🎤 [Fallback 2] Generating with XTTS-v2 Sulafat - Emotion: {voice_emotion}")
                    
                    # Create output filename
                    timestamp = datetime.now().strftime('%H%M%S')
                    output_file = f"outputs/voice/{datetime.now().strftime('%Y-%m-%d')}/{employee_id}_{timestamp}.wav"
                    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
                    
                    audio_file = self.xtts_cloner.generate_with_emotion(
                        text=greeting_text,
                        emotion=voice_emotion,
                        output_path=output_file
                    )
                    
                    if audio_file:
                        voice_method = "XTTS-v2 (Sulafat)"
                        logger.info(f"✅ [Fallback 2] Used XTTS-v2 Sulafat successfully")
                    else:
                        logger.warning(f"⚠️  [Fallback 2] XTTS-v2 returned no audio, trying next fallback...")
                        
                except Exception as e:
                    logger.warning(f"⚠️  [Fallback 2] XTTS-v2 failed: {e}, trying next fallback...")
            
            # Priority 4: gTTS Indian English (FALLBACK 3)
            if self.gtts_available and audio_file is None:
                try:
                    logger.info(f"🎤 [Fallback 3] Generating with gTTS Indian English")
                    
                    audio_file = self.gtts_assistant.generate_greeting(
                        text=greeting_text,
                        employee_id=employee_id,
                        employee_name=employee_name,
                        play_audio=play_audio
                    )
                    
                    if audio_file:
                        voice_method = "gTTS (Indian English)"
                        logger.info(f"✅ [Fallback 3] Used gTTS Indian English successfully")
                    else:
                        logger.error(f"❌ [Fallback 3] gTTS returned no audio")
                        
                except Exception as e:
                    logger.error(f"❌ [Fallback 3] gTTS failed: {e}")
            
            if not audio_file:
                logger.error(f"❌ All voice assistants failed for {employee_name}")
                return None
            
            # Record greeting
            self.greeting_manager.record_greeting(
                employee_id=employee_id,
                employee_name=employee_name,
                greeting_text=greeting_text,
                greeting_type=greeting_type,
                audio_file=audio_file
            )
            
            logger.info(f"✅ Greeted {employee_name} successfully with {voice_method}")
            
            return {
                'employee_id': employee_id,
                'employee_name': employee_name,
                'greeting_text': greeting_text,
                'greeting_type': greeting_type,
                'audio_file': audio_file,
                'voice_method': voice_method,  # Which voice system was used
                'voice_emotion': voice_emotion,
                'detected_emotion': detected_emotion,
                'is_first_time': is_first_time,
                'is_birthday': is_birthday,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Error greeting employee {employee_id}: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _map_to_voice_emotion(self, detected_emotion: str, greeting_type: str) -> str:
        """
        Map detected emotion and greeting type to voice emotion setting
        
        Args:
            detected_emotion: Emotion detected from facial recognition
            greeting_type: Type of greeting being generated
            
        Returns:
            Voice emotion setting for ElevenLabs
        """
        # Priority 1: Use detected emotion if it's strong
        emotion_lower = detected_emotion.lower()
        
        # Map facial emotions to voice emotions
        emotion_mapping = {
            'happy': 'happy',
            'sad': 'sad',
            'angry': 'angry',
            'surprise': 'surprise',
            'fear': 'neutral',  # Use neutral for fear to avoid making them uncomfortable
            'disgust': 'neutral',
            'neutral': 'neutral'
        }
        
        # If we have a mapped emotion, use it
        if emotion_lower in emotion_mapping:
            mapped_emotion = emotion_mapping[emotion_lower]
            
            # Override for birthday - always energetic
            if greeting_type == 'birthday':
                return 'energetic'
            
            # Override sad/angry with energetic for motivational/energy greetings
            if greeting_type in ['motivation', 'energy', 'positive_thought']:
                return 'energetic'
            
            # Use mapped emotion for other cases
            return mapped_emotion
        
        # Priority 2: Use greeting type to determine emotion
        greeting_emotion_map = {
            'birthday': 'energetic',
            'motivation': 'energetic',
            'energy': 'energetic',
            'joke': 'happy',
            'appreciation': 'happy',
            'positive_thought': 'energetic',
            'welcome_company': 'neutral',
            'time_based': 'neutral',
            'work_question': 'neutral',
            'general': 'neutral'
        }
        
        return greeting_emotion_map.get(greeting_type, 'neutral')
    
    def get_greeting_stats(self, employee_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get greeting statistics
        
        Args:
            employee_id: Employee ID (optional, for specific employee stats)
            
        Returns:
            Statistics dictionary
        """
        if employee_id:
            stats = self.greeting_manager.get_employee_stats(employee_id)
        else:
            stats = self.greeting_manager.get_overall_stats()
        
        # Add voice assistant stats
        if self.voice_assistant:
            stats['voice_stats'] = self.voice_assistant.get_stats()
        
        return stats
    
    def reset_daily_greetings(self):
        """Reset daily greeting state (called at midnight)"""
        self.greeting_manager.reset_daily_state()
        logger.info("🔄 Daily greeting state reset")
    
    def is_available(self) -> bool:
        """Check if orchestrator is ready to generate greetings"""
        has_voice = self.sarvam_available or self.elevenlabs_available or self.xtts_available or self.gtts_available
        return has_voice and self.message_orchestrator.llm_generator.enabled
    
    def get_voice_status(self) -> Dict[str, Any]:
        """Get status of all voice assistants"""
        return {
            'primary': {
                'name': f'Sarvam AI ({self.sarvam_assistant.speaker.title() if self.sarvam_assistant else "anushka"})',
                'available': self.sarvam_available,
                'priority': 1
            },
            'fallback_1': {
                'name': 'ElevenLabs (Ayesha)',
                'available': self.elevenlabs_available,
                'priority': 2
            },
            'fallback_2': {
                'name': 'XTTS-v2 (Sulafat)',
                'available': self.xtts_available,
                'priority': 3
            },
            'fallback_3': {
                'name': 'gTTS (Indian English)',
                'available': self.gtts_available,
                'priority': 4
            }
        }


# Singleton instance
_elevenlabs_orchestrator_instance: Optional[ElevenLabsGreetingOrchestrator] = None


def get_elevenlabs_greeting_orchestrator(
    gemini_api_key: Optional[str] = None,
    sarvam_api_key: Optional[str] = None,
    elevenlabs_api_key: Optional[str] = None,
    voice_id: Optional[str] = None,
    cooldown_minutes: float = 0.25,
    voice_sample_path: Optional[str] = None,
    sarvam_speaker: str = "anushka"
) -> ElevenLabsGreetingOrchestrator:
    """
    Get or create ElevenLabsGreetingOrchestrator singleton instance
    
    Args:
        gemini_api_key: Gemini API key for LLM
        sarvam_api_key: Sarvam AI API key (priority 1)
        elevenlabs_api_key: ElevenLabs API key (priority 2)
        voice_id: ElevenLabs voice ID
        cooldown_minutes: Minutes between greetings
        voice_sample_path: Path to Sulafat voice sample for XTTS fallback
        sarvam_speaker: Sarvam AI speaker (anushka, meera, arvind, madhuri)
        
    Returns:
        ElevenLabsGreetingOrchestrator instance
    """
    global _elevenlabs_orchestrator_instance
    
    if _elevenlabs_orchestrator_instance is None:
        _elevenlabs_orchestrator_instance = ElevenLabsGreetingOrchestrator(
            gemini_api_key=gemini_api_key,
            sarvam_api_key=sarvam_api_key,
            elevenlabs_api_key=elevenlabs_api_key,
            voice_id=voice_id,
            cooldown_minutes=cooldown_minutes,
            voice_sample_path=voice_sample_path,
            sarvam_speaker=sarvam_speaker
        )
    
    return _elevenlabs_orchestrator_instance

