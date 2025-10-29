"""
Azure Cognitive Services Voice Assistant - Professional TTS
Uses Azure Speech Services for high-quality, natural Indian English voices
Optimized for low latency and production use
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
import hashlib

# Azure Speech SDK
try:
    import azure.cognitiveservices.speech as speechsdk
    AZURE_SPEECH_AVAILABLE = True
except ImportError:
    AZURE_SPEECH_AVAILABLE = False
    logging.warning("azure-cognitiveservices-speech not available - Azure TTS disabled")

# Audio playback
try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    logging.warning("pygame not available - audio playback disabled")

logger = logging.getLogger(__name__)


class AzureVoiceAssistant:
    """
    Azure Cognitive Services Voice Assistant for professional Indian English voice
    
    Features:
    - Multiple Indian voices (Neerja, Prabhat, etc.)
    - Professional quality TTS
    - Fast API response times
    - Audio caching for repeated greetings
    - WAV output format
    - Emotion-aware voice settings
    """
    
    # Available Azure Indian voices
    INDIAN_VOICES = {
        "neerja": {
            "name": "en-IN-NeerjaNeural",
            "gender": "Female",
            "description": "Professional, warm, friendly"
        },
        "prabhat": {
            "name": "en-IN-PrabhatNeural", 
            "gender": "Male",
            "description": "Professional, clear, authoritative"
        },
        "madhur": {
            "name": "en-IN-MadhurNeural",
            "gender": "Male", 
            "description": "Professional, energetic, engaging"
        }
    }
    
    def __init__(self, 
                 speech_key: str,
                 speech_region: str,
                 voice_name: str = "en-IN-NeerjaNeural",
                 output_dir: str = "outputs/voice"):
        """
        Initialize Azure Voice Assistant
        
        Args:
            speech_key: Azure Speech Service subscription key
            speech_region: Azure Speech Service region
            voice_name: Voice name (e.g., en-IN-NeerjaNeural)
            output_dir: Directory to save generated audio files
        """
        if not speech_key:
            raise ValueError("Azure Speech Service key is required")
        
        if not speech_region:
            raise ValueError("Azure Speech Service region is required")
        
        if not AZURE_SPEECH_AVAILABLE:
            raise ImportError("azure-cognitiveservices-speech package not installed. Run: pip install azure-cognitiveservices-speech")
        
        self.speech_key = speech_key
        self.speech_region = speech_region
        self.voice_name = voice_name
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create today's output directory
        today = datetime.now().strftime('%Y-%m-%d')
        self.today_output_dir = self.output_dir / today
        self.today_output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize Azure Speech SDK
        try:
            self.speech_config = speechsdk.SpeechConfig(
                subscription=speech_key, 
                region=speech_region
            )
            self.speech_config.speech_synthesis_voice_name = voice_name
            
            # Set output format to high quality WAV
            self.speech_config.set_speech_synthesis_output_format(
                speechsdk.SpeechSynthesisOutputFormat.Riff24Khz16BitMonoPcm
            )
            
            self.available = True
            
            logger.info("✅ Azure Voice Assistant initialized")
            logger.info(f"   Voice: {voice_name}")
            logger.info(f"   Region: {speech_region}")
            logger.info(f"   Status: ✓ Connected")
            logger.info(f"   Audio Playback: {'✓' if PYGAME_AVAILABLE else '✗'}")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Azure Speech Service: {e}")
            self.available = False
    
    def _get_voice_settings(self, emotion: str = "neutral") -> Dict[str, Any]:
        """
        Get voice settings based on detected emotion using SSML
        
        Args:
            emotion: Detected emotion (happy, sad, angry, neutral, etc.)
            
        Returns:
            Dictionary with SSML voice settings
        """
        # Emotion-aware voice settings using SSML prosody
        emotion_settings = {
            "happy": {
                "rate": "1.1",  # 10% faster
                "pitch": "+10%",  # Higher pitch
                "volume": "+5%"  # Slightly louder
            },
            "energetic": {
                "rate": "1.15",  # 15% faster
                "pitch": "+15%",  # Higher pitch
                "volume": "+10%"  # Louder
            },
            "sad": {
                "rate": "0.9",  # 10% slower
                "pitch": "-10%",  # Lower pitch
                "volume": "-5%"  # Quieter
            },
            "angry": {
                "rate": "1.05",  # Slightly faster
                "pitch": "+5%",  # Slightly higher
                "volume": "+15%"  # Much louder
            },
            "neutral": {
                "rate": "1.0",  # Normal speed
                "pitch": "+0%",  # Normal pitch
                "volume": "+0%"  # Normal volume
            },
            "surprise": {
                "rate": "1.2",  # 20% faster
                "pitch": "+20%",  # Much higher pitch
                "volume": "+10%"  # Louder
            },
            "fear": {
                "rate": "0.95",  # Slightly slower
                "pitch": "-5%",  # Slightly lower
                "volume": "-10%"  # Quieter
            },
            "disgust": {
                "rate": "0.9",  # Slower
                "pitch": "-5%",  # Lower pitch
                "volume": "+0%"  # Normal volume
            }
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
        cache_string = f"{text}|{emotion}|{self.voice_name}|azure"
        return hashlib.sha256(cache_string.encode("utf-8")).hexdigest()[:16]
    
    def _create_ssml(self, text: str, emotion: str = "neutral") -> str:
        """
        Create SSML markup for enhanced voice control
        
        Args:
            text: Text to speak
            emotion: Emotion for voice modulation
            
        Returns:
            SSML formatted text
        """
        voice_settings = self._get_voice_settings(emotion)
        
        ssml = f"""
        <speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-IN">
            <voice name="{self.voice_name}">
                <prosody rate="{voice_settings['rate']}" pitch="{voice_settings['pitch']}" volume="{voice_settings['volume']}">
                    {text}
                </prosody>
            </voice>
        </speak>
        """
        return ssml.strip()
    
    def generate_speech(self,
                       text: str,
                       output_file: str,
                       emotion: str = "neutral") -> bool:
        """
        Generate speech using Azure Speech Services
        
        Args:
            text: Text to convert to speech
            output_file: Output file path
            emotion: Emotion for voice settings adjustment
            
        Returns:
            True if successful, False otherwise
        """
        if not self.available:
            logger.error("❌ Azure Speech Service not available")
            return False
        
        try:
            logger.debug(f"🎤 Generating with Azure Speech ({self.voice_name}): {text[:50]}...")
            
            # Create SSML for enhanced voice control
            ssml_text = self._create_ssml(text, emotion)
            
            # Create synthesizer
            audio_config = speechsdk.audio.AudioOutputConfig(filename=output_file)
            synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=self.speech_config, 
                audio_config=audio_config
            )
            
            # Synthesize speech
            result = synthesizer.speak_ssml_async(ssml_text).get()
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                logger.info(f"✅ Azure Speech generation successful ({self.voice_name} - {emotion})")
                return True
            elif result.reason == speechsdk.ResultReason.Canceled:
                cancellation_details = result.cancellation_details
                logger.error(f"❌ Azure Speech synthesis canceled: {cancellation_details.reason}")
                if cancellation_details.reason == speechsdk.CancellationReason.Error:
                    logger.error(f"❌ Error details: {cancellation_details.error_details}")
                return False
            else:
                logger.error(f"❌ Azure Speech synthesis failed with reason: {result.reason}")
                return False
            
        except Exception as e:
            logger.error(f"❌ Azure Speech generation failed: {e}")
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
                cached_file = self.today_output_dir / f"cache_{cache_key}.wav"
                
                if cached_file.exists():
                    logger.debug(f"✅ Using cached audio for: {text[:30]}...")
                    
                    # Play cached audio if requested
                    if play_audio and PYGAME_AVAILABLE:
                        self.play_audio(str(cached_file))
                    
                    return str(cached_file)
            
            # Create unique filename
            timestamp = datetime.now().strftime('%H%M%S')
            filename = f"{employee_id}_{timestamp}.wav"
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
                cached_file = self.today_output_dir / f"cache_{cache_key}.wav"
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
        filename = f"speech_{timestamp}.wav"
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
            audio_count = len(list(self.today_output_dir.glob("*.wav")))
            cache_count = len(list(self.today_output_dir.glob("cache_*.wav")))
            
            return {
                "voice_engine": "Azure Cognitive Services",
                "voice_name": self.voice_name,
                "region": self.speech_region,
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
_azure_voice_assistant_instance: Optional[AzureVoiceAssistant] = None


def get_azure_voice_assistant(
    speech_key: Optional[str] = None,
    speech_region: Optional[str] = None,
    voice_name: Optional[str] = None,
    output_dir: str = "outputs/voice"
) -> AzureVoiceAssistant:
    """
    Get or create AzureVoiceAssistant singleton instance
    
    Args:
        speech_key: Azure Speech Service subscription key (defaults to env AZURE_SPEECH_KEY)
        speech_region: Azure Speech Service region (defaults to env AZURE_SPEECH_REGION)
        voice_name: Voice name (defaults to env AZURE_VOICE_NAME or en-IN-NeerjaNeural)
        output_dir: Output directory for audio files
        
    Returns:
        AzureVoiceAssistant instance
    """
    global _azure_voice_assistant_instance
    
    if _azure_voice_assistant_instance is None:
        # Get from environment if not provided
        if speech_key is None:
            speech_key = os.getenv('AZURE_SPEECH_KEY')
        
        if speech_region is None:
            speech_region = os.getenv('AZURE_SPEECH_REGION')
        
        if voice_name is None:
            voice_name = os.getenv('AZURE_VOICE_NAME', 'en-IN-NeerjaNeural')
        
        if not speech_key:
            raise ValueError("Azure Speech Service key required. Set AZURE_SPEECH_KEY env variable or pass speech_key parameter")
        
        if not speech_region:
            raise ValueError("Azure Speech Service region required. Set AZURE_SPEECH_REGION env variable or pass speech_region parameter")
        
        _azure_voice_assistant_instance = AzureVoiceAssistant(
            speech_key=speech_key,
            speech_region=speech_region,
            voice_name=voice_name,
            output_dir=output_dir
        )
    
    return _azure_voice_assistant_instance
