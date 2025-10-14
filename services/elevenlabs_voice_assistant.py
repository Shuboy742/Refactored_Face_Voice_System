"""
ElevenLabs Voice Assistant - Fast, High-Quality TTS
Uses Ayesha - Energetic Indian Voice for natural greetings
Supports descriptive voice control with natural language prompts
Optimized for low latency and production use
"""

import os
import logging
import requests
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, Tuple
import hashlib

# Import voice description mapper
try:
    from .voice_description_mapper import get_voice_description_mapper, VOICE_DESCRIPTIONS
    VOICE_DESCRIPTION_AVAILABLE = True
except ImportError as e:
    logger.warning(f"⚠️ Voice description mapper not available: {e}")
    VOICE_DESCRIPTION_AVAILABLE = False

# Audio playback
try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    logging.warning("pygame not available - audio playback disabled")

logger = logging.getLogger(__name__)


class ElevenLabsVoiceAssistant:
    """
    ElevenLabs Voice Assistant for fast, natural Indian English voice
    
    Features:
    - Ayesha - Energetic Indian Voice (ElevenLabs)
    - Fast API response times
    - Audio caching for repeated greetings
    - MP3 output format for efficiency
    - Emotion-aware voice settings
    """
    
    def __init__(self, 
                 api_key: str,
                 voice_id: str = "0ZOhGcBopt9S6GBK8tnj",
                 output_dir: str = "outputs/voice"):
        """
        Initialize ElevenLabs Voice Assistant
        
        Args:
            api_key: ElevenLabs API key
            voice_id: Voice ID (default: Ayesha - Energetic Indian Voice)
            output_dir: Directory to save generated audio files
        """
        if not api_key:
            raise ValueError("ElevenLabs API key is required")
        
        self.api_key = api_key
        self.voice_id = voice_id
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create today's output directory
        today = datetime.now().strftime('%Y-%m-%d')
        self.today_output_dir = self.output_dir / today
        self.today_output_dir.mkdir(parents=True, exist_ok=True)
        
        # API configuration
        self.api_url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
        self.headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        
        # Verify API connection
        self.available = self._verify_connection()
        
        logger.info("✅ ElevenLabs Voice Assistant initialized")
        logger.info(f"   Voice: Ayesha - Energetic Indian Voice")
        logger.info(f"   Voice ID: {self.voice_id}")
        logger.info(f"   Status: {'✓ Connected' if self.available else '✗ Connection Failed'}")
        logger.info(f"   Audio Playback: {'✓' if PYGAME_AVAILABLE else '✗'}")
    
    def _verify_connection(self) -> bool:
        """Verify ElevenLabs API connection"""
        try:
            # Note: Some API keys have limited permissions
            # We'll verify by attempting a simple operation
            # If API key works, it will work for TTS generation
            
            # Try to list available models (lightweight check)
            verify_url = "https://api.elevenlabs.io/v1/models"
            response = requests.get(verify_url, headers=self.headers, timeout=5)
            
            if response.status_code == 200:
                logger.info(f"✅ Connected to ElevenLabs")
                logger.info(f"   Voice ID: {self.voice_id}")
                logger.info(f"   Voice: Ayesha - Energetic Indian Voice")
                return True
            elif response.status_code == 401:
                # API key might have limited permissions but could still work for TTS
                # Let's assume it's valid and let TTS generation verify
                logger.warning(f"⚠️  API key has limited permissions, assuming valid for TTS")
                return True
            else:
                logger.error(f"❌ ElevenLabs API error: {response.status_code}")
                return False
                
        except Exception as e:
            logger.warning(f"⚠️  Connection verification failed: {e}")
            # Assume connection is OK and let TTS generation fail if there's an issue
            return True
    
    def _get_voice_settings(self, emotion: str = "neutral") -> Dict[str, float]:
        """
        Get voice settings based on detected emotion
        Optimized for energetic, cheerful tone (not angry)
        
        Args:
            emotion: Detected emotion (happy, sad, angry, neutral, etc.)
            
        Returns:
            Dictionary with stability and similarity_boost settings
        """
        # Emotion-aware voice settings optimized for energetic, friendly tone
        # Lower stability = more expressive/energetic
        # Higher similarity_boost = more natural to original voice
        emotion_settings = {
            "happy": {"stability": 0.35, "similarity_boost": 0.9},  # Very energetic and cheerful
            "energetic": {"stability": 0.3, "similarity_boost": 0.95},  # Maximum energy
            "sad": {"stability": 0.6, "similarity_boost": 0.75},  # Gentle but not depressing
            "angry": {"stability": 0.4, "similarity_boost": 0.85},  # Calm them down, not match anger
            "neutral": {"stability": 0.4, "similarity_boost": 0.85},  # Default: friendly and energetic
            "surprise": {"stability": 0.35, "similarity_boost": 0.9},  # Excited and energetic
            "fear": {"stability": 0.5, "similarity_boost": 0.8},  # Calm and reassuring
            "disgust": {"stability": 0.45, "similarity_boost": 0.8}  # Neutral to positive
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
        cache_string = f"{text}|{emotion}|{self.voice_id}"
        return hashlib.sha256(cache_string.encode("utf-8")).hexdigest()[:16]
    
    def generate_speech(self,
                       text: str,
                       output_file: str,
                       emotion: str = "neutral",
                       model_id: str = "eleven_multilingual_v2",
                       voice_description: Optional[str] = None) -> bool:
        """
        Generate speech using ElevenLabs API with optional descriptive voice control
        
        Args:
            text: Text to convert to speech
            output_file: Output file path
            emotion: Emotion for voice settings adjustment (used if no voice_description)
            model_id: ElevenLabs model ID (overridden if voice_description used)
            voice_description: Natural language description of desired voice characteristics
            
        Returns:
            True if successful, False otherwise
        """
        if not self.available:
            logger.error("❌ ElevenLabs service not available")
            return False
        
        try:
            logger.debug(f"🎤 Generating with ElevenLabs (Ayesha): {text[:50]}...")
            
            # Choose voice generation method: Descriptive or Emotion-based
            if voice_description and VOICE_DESCRIPTION_AVAILABLE:
                # Use descriptive voice control
                logger.debug(f"🎭 Using descriptive voice control: {voice_description}")
                voice_mapper = get_voice_description_mapper()
                processed_text, payload = voice_mapper.create_voice_prompt(text, voice_description)
            else:
                # Use traditional emotion-based voice settings
                logger.debug(f"🎵 Using emotion-based voice control: {emotion}")
                voice_settings = self._get_voice_settings(emotion)
                
                # Prepare request payload
                # Add style parameter for more energetic, cheerful delivery
                payload = {
                    "text": text,
                    "model_id": model_id,
                    "voice_settings": {
                        **voice_settings,
                        "style": 0.3,  # Add expressiveness (0-1, higher = more expressive)
                        "use_speaker_boost": True  # Enhance voice clarity and energy
                    },
                    "output_format": "mp3_44100_128"  # High quality MP3
                }
            
            # Make API request with streaming
            response = requests.post(
                self.api_url,
                headers=self.headers,
                json=payload,
                stream=True,
                timeout=30
            )
            
            if response.status_code != 200:
                logger.error(f"❌ ElevenLabs API error: {response.status_code} - {response.text}")
                return False
            
            # Save audio to file
            with open(output_file, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            logger.info(f"✅ ElevenLabs generation successful (Ayesha - {emotion})")
            return True
            
        except requests.Timeout:
            logger.error("❌ ElevenLabs API timeout")
            return False
        except Exception as e:
            logger.error(f"❌ ElevenLabs generation failed: {e}")
            return False
    
    def generate_greeting(self,
                         text: str,
                         employee_id: str,
                         employee_name: str,
                         emotion: str = "neutral",
                         play_audio: bool = True,
                         use_cache: bool = True,
                         voice_description: Optional[str] = None) -> Optional[str]:
        """
        Generate and optionally play greeting audio with optional descriptive voice control
        
        Args:
            text: Greeting text
            employee_id: Employee ID
            employee_name: Employee name
            emotion: Detected emotion for voice modulation (used if no voice_description)
            play_audio: Whether to play audio immediately
            use_cache: Whether to use cached audio for repeated greetings
            voice_description: Natural language description of desired voice characteristics
            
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
                emotion=emotion,
                voice_description=voice_description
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
            return None
    
    def speak(self, 
             text: str,
             emotion: str = "neutral",
             play: bool = True,
             voice_description: Optional[str] = None) -> Optional[str]:
        """
        Generate and optionally play speech with optional descriptive voice control
        
        Args:
            text: Text to speak
            emotion: Emotion for voice adjustment (used if no voice_description)
            play: Whether to play the audio immediately
            voice_description: Natural language description of desired voice characteristics
            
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
            emotion=emotion,
            voice_description=voice_description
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
    
    def speak_with_preset(self, 
                         text: str, 
                         preset: str = "indian_female_energetic",
                         play: bool = True) -> Optional[str]:
        """
        Generate speech using predefined voice description presets
        
        Args:
            text: Text to speak
            preset: Predefined voice preset (see VOICE_DESCRIPTIONS)
            play: Whether to play the audio immediately
            
        Returns:
            Path to generated audio file or None if failed
        """
        if not VOICE_DESCRIPTION_AVAILABLE:
            logger.warning("⚠️ Voice description not available, falling back to emotion-based")
            return self.speak(text, emotion="energetic", play=play)
        
        # Get predefined description
        description = VOICE_DESCRIPTIONS.get(preset)
        if not description:
            logger.warning(f"⚠️ Unknown voice preset '{preset}', using default")
            description = VOICE_DESCRIPTIONS["indian_female_energetic"]
        
        logger.info(f"🎭 Using voice preset: {preset}")
        return self.speak(text, voice_description=description, play=play)
    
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
                "voice_engine": "ElevenLabs",
                "voice_name": "Ayesha - Energetic Indian Voice",
                "voice_id": self.voice_id,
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
_elevenlabs_voice_assistant_instance: Optional[ElevenLabsVoiceAssistant] = None


def get_elevenlabs_voice_assistant(
    api_key: Optional[str] = None,
    voice_id: Optional[str] = None,
    output_dir: str = "outputs/voice"
) -> ElevenLabsVoiceAssistant:
    """
    Get or create ElevenLabsVoiceAssistant singleton instance
    
    Args:
        api_key: ElevenLabs API key (defaults to env ELEVEN_API_KEY)
        voice_id: Voice ID (defaults to env VOICE_ID or Ayesha's ID)
        output_dir: Output directory for audio files
        
    Returns:
        ElevenLabsVoiceAssistant instance
    """
    global _elevenlabs_voice_assistant_instance
    
    if _elevenlabs_voice_assistant_instance is None:
        # Get from environment if not provided
        if api_key is None:
            api_key = os.getenv('ELEVEN_API_KEY')
        
        if voice_id is None:
            voice_id = os.getenv('VOICE_ID', '0ZOhGcBopt9S6GBK8tnj')
        
        if not api_key:
            raise ValueError("ElevenLabs API key required. Set ELEVEN_API_KEY env variable or pass api_key parameter")
        
        _elevenlabs_voice_assistant_instance = ElevenLabsVoiceAssistant(
            api_key=api_key,
            voice_id=voice_id,
            output_dir=output_dir
        )
    
    return _elevenlabs_voice_assistant_instance

