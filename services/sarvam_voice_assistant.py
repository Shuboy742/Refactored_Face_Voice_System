"""
Sarvam AI Voice Assistant - Indian TTS with Native Accent Support
Uses Sarvam AI's Bulbul v2 model for natural Indian English voices
Optimized for low latency and production use
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
import hashlib

# Sarvam AI SDK
try:
    from sarvamai import SarvamAI
    SARVAM_AVAILABLE = True
except ImportError:
    SARVAM_AVAILABLE = False
    logging.warning("sarvamai not available - Sarvam AI TTS disabled")

# Audio playback
try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    logging.warning("pygame not available - audio playback disabled")

logger = logging.getLogger(__name__)


class SarvamVoiceAssistant:
    """
    Sarvam AI Voice Assistant for natural Indian English voice
    
    Features:
    - Multiple Indian voices (Anushka, Meera, Arvind, etc.)
    - Native Indian accent
    - Fast API response times
    - Audio caching for repeated greetings
    - MP3 output format
    - Emotion-aware voice settings
    """
    
    # Available Sarvam AI speakers
    SPEAKERS = {
        "anushka": "Female, energetic, professional",
        "meera": "Female, warm, friendly",
        "arvind": "Male, professional, clear",
        "madhuri": "Female, soft, pleasant"
    }
    
    def __init__(self, 
                 api_key: str,
                 speaker: str = "anushka",
                 output_dir: str = "outputs/voice"):
        """
        Initialize Sarvam AI Voice Assistant
        
        Args:
            api_key: Sarvam AI API subscription key
            speaker: Speaker name (anushka, meera, arvind, madhuri)
            output_dir: Directory to save generated audio files
        """
        if not api_key:
            raise ValueError("Sarvam AI API key is required")
        
        if not SARVAM_AVAILABLE:
            raise ImportError("sarvamai package not installed. Run: pip install sarvamai")
        
        self.api_key = api_key
        self.speaker = speaker if speaker in self.SPEAKERS else "anushka"
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create today's output directory
        today = datetime.now().strftime('%Y-%m-%d')
        self.today_output_dir = self.output_dir / today
        self.today_output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize Sarvam AI client
        try:
            self.client = SarvamAI(api_subscription_key=self.api_key)
            self.available = True
            
            logger.info("✅ Sarvam AI Voice Assistant initialized")
            logger.info(f"   Speaker: {self.speaker} - {self.SPEAKERS.get(self.speaker, 'Unknown')}")
            logger.info(f"   Model: Bulbul v2")
            logger.info(f"   Status: ✓ Connected")
            logger.info(f"   Audio Playback: {'✓' if PYGAME_AVAILABLE else '✗'}")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Sarvam AI: {e}")
            self.available = False
    
    def _get_voice_settings(self, emotion: str = "neutral") -> Dict[str, Any]:
        """
        Get voice settings based on detected emotion
        
        Args:
            emotion: Detected emotion (happy, sad, angry, neutral, etc.)
            
        Returns:
            Dictionary with pitch, pace, and loudness settings
        """
        # Unified voice settings - Very high pitch, slightly slower speed, maximum loudness
        # pitch: 0.6 (very high-pitched, energetic, feminine)
        # pace: 0.9 (10% slower for clarity)
        # loudness: 1.5 (50% louder, very confident and clear)
        emotion_settings = {
            "happy": {"pitch": 0.6, "pace": 0.9, "loudness": 1.5},
            "energetic": {"pitch": 0.6, "pace": 0.9, "loudness": 1.5},
            "sad": {"pitch": 0.6, "pace": 0.9, "loudness": 1.5},
            "angry": {"pitch": 0.6, "pace": 0.9, "loudness": 1.5},
            "neutral": {"pitch": 0.6, "pace": 0.9, "loudness": 1.5},
            "surprise": {"pitch": 0.6, "pace": 0.9, "loudness": 1.5},
            "fear": {"pitch": 0.6, "pace": 0.9, "loudness": 1.5},
            "disgust": {"pitch": 0.6, "pace": 0.9, "loudness": 1.5},
            "birthday": {"pitch": 0.6, "pace": 0.9, "loudness": 1.5}
        }
        
        return emotion_settings.get(emotion.lower(), emotion_settings["neutral"])
    
    def _get_cache_key(self, text: str, emotion: str = "neutral") -> str:
        """
        Generate cache key for audio caching
        
        Args:
            text: Text to speak
            emotion: Emotion setting
            
        Returns:
            Cache key (hash)
        """
        cache_string = f"{text}|{emotion}|{self.speaker}|sarvam"
        return hashlib.sha256(cache_string.encode("utf-8")).hexdigest()[:16]
    
    def generate_speech(self,
                       text: str,
                       output_file: str,
                       emotion: str = "neutral") -> bool:
        """
        Generate speech using Sarvam AI Bulbul v2 API
        
        Args:
            text: Text to convert to speech
            output_file: Output file path
            emotion: Emotion for voice settings adjustment
            
        Returns:
            True if successful, False otherwise
        """
        if not self.available:
            logger.error("❌ Sarvam AI service not available")
            return False
        
        try:
            logger.debug(f"🎤 Generating with Sarvam AI ({self.speaker}): {text[:50]}...")
            
            # Get emotion-based voice settings
            voice_settings = self._get_voice_settings(emotion)
            
            # Generate speech using Sarvam AI
            response = self.client.text_to_speech.convert(
                text=text,
                target_language_code="en-IN",  # Indian English
                speaker=self.speaker,
                pitch=voice_settings["pitch"],
                pace=voice_settings["pace"],
                loudness=voice_settings["loudness"],
                speech_sample_rate=22050,
                enable_preprocessing=True,
                model="bulbul:v2"
            )
            
            # Save audio to file
            # The response can be in different formats depending on the SDK version
            import base64
            
            try:
                # Try different response formats
                audio_data = None
                
                # Format 1: Response has audios attribute with list
                if hasattr(response, 'audios') and response.audios:
                    if hasattr(response.audios[0], 'audio_base64'):
                        audio_data = response.audios[0].audio_base64
                    elif isinstance(response.audios[0], str):
                        audio_data = response.audios[0]
                
                # Format 2: Response is directly a string (base64)
                elif isinstance(response, str):
                    audio_data = response
                
                # Format 3: Response has audio attribute
                elif hasattr(response, 'audio'):
                    audio_data = response.audio
                
                # Format 4: Response is a dict
                elif isinstance(response, dict):
                    if 'audios' in response and response['audios']:
                        audio_data = response['audios'][0]
                    elif 'audio' in response:
                        audio_data = response['audio']
                
                if not audio_data:
                    logger.error(f"❌ Sarvam AI returned no audio data. Response type: {type(response)}")
                    logger.debug(f"Response: {response}")
                    return False
                
                # Decode base64 audio and save
                audio_bytes = base64.b64decode(audio_data)
                
                with open(output_file, 'wb') as f:
                    f.write(audio_bytes)
                
                logger.info(f"✅ Sarvam AI generation successful ({self.speaker} - {emotion})")
                return True
                
            except Exception as decode_error:
                logger.error(f"❌ Failed to decode Sarvam AI audio: {decode_error}")
                logger.debug(f"Response type: {type(response)}, Response: {response}")
                return False
            
        except Exception as e:
            logger.error(f"❌ Sarvam AI generation failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def generate_greeting(self,
                         text: str,
                         employee_id: str,
                         employee_name: str,
                         emotion: str = "neutral",
                         play_audio: bool = True,
                         use_cache: bool = True) -> Optional[str]:
        """
        Generate and optionally play greeting audio
        
        Args:
            text: Greeting text
            employee_id: Employee ID
            employee_name: Employee name
            emotion: Detected emotion for voice modulation
            play_audio: Whether to play audio immediately
            use_cache: Whether to use cached audio for repeated greetings
            
        Returns:
            Path to generated audio file or None if failed
        """
        try:
            # Check cache if enabled
            if use_cache:
                cache_key = self._get_cache_key(text, emotion)
                cached_file = self.today_output_dir / f"cache_{cache_key}.mp3"
                
                if cached_file.exists():
                    logger.debug(f"✅ Using cached audio for: {text[:30]}...")
                    
                    # Play cached audio if requested
                    if play_audio and PYGAME_AVAILABLE:
                        self.play_audio(str(cached_file))
                    
                    return str(cached_file)
            
            # Create unique filename
            timestamp = datetime.now().strftime('%H%M%S')
            filename = f"{employee_id}_{timestamp}.mp3"
            output_file = str(self.today_output_dir / filename)
            
            # Generate speech with emotion-aware settings
            success = self.generate_speech(
                text=text,
                output_file=output_file,
                emotion=emotion
            )
            
            if not success:
                logger.error(f"❌ Failed to generate greeting for {employee_name}")
                return None
            
            # Save to cache if enabled
            if use_cache:
                cache_key = self._get_cache_key(text, emotion)
                cached_file = self.today_output_dir / f"cache_{cache_key}.mp3"
                try:
                    # Copy to cache
                    import shutil
                    shutil.copy2(output_file, cached_file)
                except Exception as e:
                    logger.debug(f"⚠️  Failed to cache audio: {e}")
            
            # Play audio if requested
            if play_audio and PYGAME_AVAILABLE:
                try:
                    self.play_audio(output_file)
                except Exception as e:
                    logger.error(f"❌ Audio playback failed: {e}")
            
            return output_file
            
        except Exception as e:
            logger.error(f"❌ Error generating greeting: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def speak(self, 
             text: str,
             emotion: str = "neutral",
             play: bool = True) -> Optional[str]:
        """
        Generate and optionally play speech
        
        Args:
            text: Text to speak
            emotion: Emotion for voice adjustment
            play: Whether to play the audio immediately
            
        Returns:
            Path to generated audio file or None if failed
        """
        # Generate with generic ID for non-employee speech
        timestamp = datetime.now().strftime('%H%M%S%f')
        filename = f"speech_{timestamp}.mp3"
        output_file = str(self.today_output_dir / filename)
        
        success = self.generate_speech(
            text=text,
            output_file=output_file,
            emotion=emotion
        )
        
        if not success:
            return None
        
        # Play audio if requested
        if play and PYGAME_AVAILABLE:
            try:
                self.play_audio(output_file)
            except Exception as e:
                logger.error(f"❌ Audio playback failed: {e}")
        
        return output_file
    
    def play_audio(self, audio_file: str):
        """
        Play audio file
        
        Args:
            audio_file: Path to audio file
        """
        if not PYGAME_AVAILABLE:
            logger.warning("⚠️  Pygame not available - cannot play audio")
            return
        
        try:
            pygame.mixer.music.load(audio_file)
            pygame.mixer.music.play()
            
            # Wait for playback to finish
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            
            logger.debug(f"🔊 Played audio: {Path(audio_file).name}")
            
        except Exception as e:
            logger.error(f"❌ Failed to play audio: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get voice assistant statistics
        
        Returns:
            Dictionary with statistics
        """
        try:
            # Count audio files generated today
            audio_count = len(list(self.today_output_dir.glob("*.mp3")))
            cache_count = len(list(self.today_output_dir.glob("cache_*.mp3")))
            
            return {
                "voice_engine": "Sarvam AI",
                "voice_name": f"{self.speaker.title()} - {self.SPEAKERS.get(self.speaker, 'Unknown')}",
                "model": "Bulbul v2",
                "speaker": self.speaker,
                "available": self.available,
                "audio_generated_today": audio_count,
                "cached_audio": cache_count,
                "output_directory": str(self.today_output_dir),
                "playback_available": PYGAME_AVAILABLE
            }
        except Exception as e:
            logger.error(f"❌ Error getting stats: {e}")
            return {}


# Singleton instance
_sarvam_voice_assistant_instance: Optional[SarvamVoiceAssistant] = None


def get_sarvam_voice_assistant(
    api_key: Optional[str] = None,
    speaker: str = "anushka",
    output_dir: str = "outputs/voice"
) -> SarvamVoiceAssistant:
    """
    Get or create SarvamVoiceAssistant singleton instance
    
    Args:
        api_key: Sarvam AI API subscription key (defaults to env SARVAM_API_KEY)
        speaker: Speaker name (anushka, meera, arvind, madhuri)
        output_dir: Output directory for audio files
        
    Returns:
        SarvamVoiceAssistant instance
    """
    global _sarvam_voice_assistant_instance
    
    if _sarvam_voice_assistant_instance is None:
        # Get from environment if not provided
        if api_key is None:
            api_key = os.getenv('SARVAM_API_KEY')
        
        if not api_key:
            raise ValueError("Sarvam AI API key required. Set SARVAM_API_KEY env variable or pass api_key parameter")
        
        _sarvam_voice_assistant_instance = SarvamVoiceAssistant(
            api_key=api_key,
            speaker=speaker,
            output_dir=output_dir
        )
    
    return _sarvam_voice_assistant_instance

