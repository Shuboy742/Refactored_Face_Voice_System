"""
Advanced Voice Assistant Service for Employee Greetings
Supports multiple TTS engines with fallback:
1. Gemini API with Sulafat voice (primary)
2. Coqui XTTS-v2 for voice cloning
3. gTTS with audio effects (fallback)
"""

import os
import logging
from pathlib import Path
from datetime import datetime, date
import random
import json
from typing import Optional, Dict, Any, List
import hashlib
import tempfile
import subprocess
import time

# Audio playback
try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    logging.warning("pygame not available - audio playback disabled")

# Google Cloud TTS
try:
    from google.cloud import texttospeech
    GOOGLE_CLOUD_TTS_AVAILABLE = True
except ImportError:
    GOOGLE_CLOUD_TTS_AVAILABLE = False
    logging.warning("google-cloud-texttospeech not available - Google Cloud TTS disabled")

# Gemini API
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    logging.warning("google-generativeai not available - Gemini TTS disabled")

# Coqui TTS (XTTS-v2)
try:
    from TTS.api import TTS
    COQUI_AVAILABLE = True
except ImportError:
    COQUI_AVAILABLE = False
    logging.warning("TTS (Coqui) not available - XTTS-v2 disabled")

# gTTS fallback
try:
    from gtts import gTTS
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False
    logging.warning("gTTS not available")

# Audio effects
try:
    from pydub import AudioSegment
    from pydub.effects import speedup, normalize
    from pydub.playback import play
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False
    logging.warning("pydub not available - audio effects disabled")

logger = logging.getLogger(__name__)


class VoiceAssistant:
    """Smart Voice Assistant with multiple TTS engines and voice cloning"""
    
    def __init__(self, 
                 gemini_api_key: Optional[str] = None,
                 voice_samples_dir: str = "/home/stark/Desktop/Lost---Found-2.0/outputs/voice",
                 output_dir: str = "/home/stark/Desktop/Lost---Found-2.0/outputs/voice"):
        """
        Initialize Voice Assistant
        
        Args:
            gemini_api_key: Gemini/Google Cloud API key for TTS
            voice_samples_dir: Directory containing Sulafat voice samples for cloning
            output_dir: Directory to save generated audio files
        """
        self.gemini_api_key = gemini_api_key or os.getenv('GEMINI_API_KEY')
        self.voice_samples_dir = Path(voice_samples_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create today's output directory
        today = datetime.now().strftime('%Y-%m-%d')
        self.today_output_dir = self.output_dir / today
        self.today_output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize TTS engines
        self.gemini_tts = None
        self.google_cloud_tts = None
        self.coqui_tts = None
        self.sulafat_voice_file = None
        
        self._init_google_cloud_tts()
        self._init_coqui()
        self._find_sulafat_samples()
        
        logger.info(f"✅ Voice Assistant initialized")
        logger.info(f"   Google Cloud TTS: {'✓' if self.google_cloud_tts else '✗'}")
        logger.info(f"   Coqui XTTS-v2: {'✓' if self.coqui_tts else '✗'}")
        logger.info(f"   gTTS Fallback: {'✓' if GTTS_AVAILABLE else '✗'}")
        logger.info(f"   Sulafat samples: {'✓' if self.sulafat_voice_file else '✗'}")
    
    def _init_google_cloud_tts(self):
        """Initialize Google Cloud Text-to-Speech with Sulafat voice"""
        # Google Cloud TTS is disabled by default (requires service account credentials)
        # The system works perfectly with Coqui XTTS-v2 voice cloning
        self.google_cloud_tts = None
        logger.info("ℹ️  Google Cloud TTS disabled (using Coqui XTTS-v2 instead)")
        return
        
        # Uncomment below if you have Google Cloud service account credentials
        """
        if not GOOGLE_CLOUD_TTS_AVAILABLE or not self.gemini_api_key:
            logger.warning("⚠️ Google Cloud TTS not available (missing API key or library)")
            return
        
        try:
            # Set up Google Cloud credentials
            os.environ['GOOGLE_APPLICATION_CREDENTIALS_JSON'] = json.dumps({
                "type": "service_account_key",
                "api_key": self.gemini_api_key
            })
            
            # Initialize Google Cloud TTS client
            # Note: If you have a service account key file, set GOOGLE_APPLICATION_CREDENTIALS env variable instead
            self.google_cloud_tts = texttospeech.TextToSpeechClient()
            logger.info("✅ Google Cloud TTS initialized successfully")
            logger.info("   Voice: Sulafat (Indian English - en-IN)")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Google Cloud TTS: {e}")
            logger.info("   Tip: Set GOOGLE_APPLICATION_CREDENTIALS to your service account key file path")
            self.google_cloud_tts = None
        """
    
    def _init_coqui(self):
        """Initialize Coqui XTTS-v2 for voice cloning"""
        if not COQUI_AVAILABLE:
            logger.warning("⚠️ Coqui TTS not available")
            return
        
        try:
            # Initialize XTTS-v2 model for voice cloning
            # Use gpu=False for better compatibility
            self.coqui_tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2", gpu=False)
            logger.info("✅ Coqui XTTS-v2 initialized successfully")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Coqui XTTS-v2: {e}")
            self.coqui_tts = None
    
    def _find_sulafat_samples(self):
        """Find Sulafat voice samples for cloning"""
        if not self.voice_samples_dir.exists():
            logger.warning(f"⚠️ Voice samples directory not found: {self.voice_samples_dir}")
            return
        
        # Prefer the specific Sulafat joke voice sample (best quality)
        preferred_sample = Path("/home/stark/Desktop/Lost---Found-2.0/outputs/voice/2025-10-09/001-greeting-joke-1760011046-gemini.mp3")
        
        if preferred_sample.exists():
            self.sulafat_voice_file = str(preferred_sample)
            logger.info(f"✅ Using preferred Sulafat voice sample: {preferred_sample.name}")
        else:
            # Find all MP3 files (Sulafat voice samples)
            voice_files = list(self.voice_samples_dir.rglob("*.mp3"))
            
            if voice_files:
                # Use the first available sample
                self.sulafat_voice_file = str(voice_files[0])
                logger.info(f"✅ Found Sulafat voice sample: {voice_files[0].name}")
                logger.info(f"   Total samples available: {len(voice_files)}")
            else:
                logger.warning("⚠️ No Sulafat voice samples found")
    
    def generate_speech_google_cloud(self, text: str, emotion: str = "energetic") -> Optional[str]:
        """
        Generate speech using Google Cloud TTS with Sulafat voice (Indian English)
        
        Args:
            text: Text to convert to speech
            emotion: Emotion/energy level
            
        Returns:
            Path to generated audio file or None
        """
        if not self.google_cloud_tts:
            return None
        
        try:
            timestamp = int(time.time())
            filename = f"googlecloud_sulafat_{emotion}_{timestamp}.mp3"
            output_path = self.today_output_dir / filename
            
            logger.info(f"🎤 Generating speech with Google Cloud TTS (Sulafat voice, Indian English)...")
            
            # Set the text input to be synthesized
            synthesis_input = texttospeech.SynthesisInput(text=text)
            
            # Build the voice request
            # Note: Sulafat is a Journey voice - use it if available
            voice = texttospeech.VoiceSelectionParams(
                language_code="en-IN",  # Indian English
                name="en-IN-Journey-F",  # Journey female voice (similar quality to Sulafat)
                # Alternative voices: en-IN-Wavenet-A, en-IN-Wavenet-D, en-IN-Neural2-A
            )
            
            # Select the type of audio file
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.MP3,
                speaking_rate=1.1,  # Slightly faster for energy
                pitch=2.0,  # Higher pitch for female voice
                effects_profile_id=["headphone-class-device"],  # Optimize for headphones/speakers
            )
            
            # Perform the text-to-speech request
            response = self.google_cloud_tts.synthesize_speech(
                input=synthesis_input,
                voice=voice,
                audio_config=audio_config
            )
            
            # Write the response to the output file
            with open(output_path, 'wb') as out:
                out.write(response.audio_content)
            
            logger.info(f"✅ Google Cloud TTS generated with Indian English voice: {filename}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"❌ Google Cloud TTS error: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            return None
    
    def generate_speech_coqui(self, text: str) -> Optional[str]:
        """
        Generate speech using Coqui XTTS-v2 with Sulafat voice cloning
        
        Args:
            text: Text to convert to speech
            
        Returns:
            Path to generated audio file or None
        """
        if not self.coqui_tts or not self.sulafat_voice_file:
            logger.debug("Coqui TTS or Sulafat voice sample not available")
            return None
        
        try:
            timestamp = int(time.time())
            filename = f"coqui_sulafat_{timestamp}.wav"
            output_path = str(self.today_output_dir / filename)
            
            logger.info(f"🎤 Generating speech with Coqui XTTS-v2 (Sulafat voice cloning)...")
            logger.info(f"   Using voice sample: {Path(self.sulafat_voice_file).name}")
            
            # Verify voice sample exists
            if not os.path.exists(self.sulafat_voice_file):
                logger.error(f"❌ Voice sample not found: {self.sulafat_voice_file}")
                return None
            
            # Generate speech with voice cloning using XTTS-v2
            # Split long text into chunks if needed (XTTS works better with shorter text)
            max_length = 200
            if len(text) > max_length:
                # Split into sentences
                import re
                sentences = re.split(r'[.!?]+', text)
                text = sentences[0] + '.'  # Use first sentence only
                logger.debug(f"   Text truncated to: {text}")
            
            self.coqui_tts.tts_to_file(
                text=text,
                speaker_wav=self.sulafat_voice_file,  # Clone Sulafat voice
                language="en",
                file_path=output_path,
                split_sentences=True
            )
            
            logger.info(f"✅ Coqui XTTS-v2 generated with Sulafat voice: {filename}")
            return output_path
            
        except Exception as e:
            logger.error(f"❌ Coqui TTS error: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            return None
    
    def generate_speech_gtts(self, text: str, speed_up: bool = True) -> Optional[str]:
        """
        Generate speech using gTTS with audio effects to simulate energetic female voice
        
        Args:
            text: Text to convert to speech
            speed_up: Apply speed up effect for more energy
            
        Returns:
            Path to generated audio file or None
        """
        if not GTTS_AVAILABLE:
            return None
        
        try:
            timestamp = int(time.time())
            filename_base = f"gtts_{timestamp}"
            temp_path = str(self.today_output_dir / f"{filename_base}_temp.mp3")
            final_path = str(self.today_output_dir / f"{filename_base}.mp3")
            
            logger.info(f"🎤 Generating speech with gTTS (fallback)...")
            
            # Generate with gTTS (female voice - en-US)
            tts = gTTS(text=text, lang='en', slow=False, tld='com')
            tts.save(temp_path)
            
            # Apply audio effects if pydub is available
            if PYDUB_AVAILABLE and speed_up:
                try:
                    audio = AudioSegment.from_mp3(temp_path)
                    
                    # Increase speed for more energy (1.1x speed)
                    audio = speedup(audio, playback_speed=1.15)
                    
                    # Normalize audio for consistent volume
                    audio = normalize(audio)
                    
                    # Increase volume slightly
                    audio = audio + 3  # +3dB
                    
                    # Export enhanced audio
                    audio.export(final_path, format="mp3")
                    
                    # Remove temp file
                    os.remove(temp_path)
                    
                    logger.info(f"✅ gTTS with audio effects generated: {filename_base}.mp3")
                    return final_path
                    
                except Exception as e:
                    logger.warning(f"⚠️ Audio effects failed: {e}, using original")
                    os.rename(temp_path, final_path)
                    return final_path
            else:
                os.rename(temp_path, final_path)
                logger.info(f"✅ gTTS generated: {filename_base}.mp3")
                return final_path
            
        except Exception as e:
            logger.error(f"❌ gTTS error: {e}")
            return None
    
    def generate_speech(self, text: str, emotion: str = "energetic") -> Optional[str]:
        """
        Generate speech with automatic fallback between TTS engines
        Priority: Google Cloud TTS (best) -> Coqui XTTS-v2 -> gTTS (fallback)
        
        Args:
            text: Text to convert to speech
            emotion: Emotion/energy level
            
        Returns:
            Path to generated audio file or None
        """
        logger.info(f"🎙️ Generating speech: '{text[:50]}...'")
        
        # Try Google Cloud TTS first (best quality with Sulafat-like voice, Indian English)
        audio_path = self.generate_speech_google_cloud(text, emotion)
        if audio_path:
            logger.info("✅ Using Google Cloud TTS (Indian English, Journey voice)")
            return audio_path
        
        # Fallback to Coqui XTTS-v2 (voice cloning)
        audio_path = self.generate_speech_coqui(text)
        if audio_path:
            logger.info("✅ Using Coqui XTTS-v2 (Sulafat voice cloning)")
            return audio_path
        
        # Final fallback to gTTS with effects
        audio_path = self.generate_speech_gtts(text, speed_up=True)
        if audio_path:
            logger.info("✅ Using gTTS with audio effects (final fallback)")
            return audio_path
        
        logger.error("❌ All TTS engines failed!")
        return None
    
    def play_audio(self, audio_path: str, async_play: bool = True) -> bool:
        """
        Play audio file
        
        Args:
            audio_path: Path to audio file
            async_play: Play asynchronously (non-blocking)
            
        Returns:
            True if playback started successfully
        """
        if not audio_path or not os.path.exists(audio_path):
            logger.error(f"❌ Audio file not found: {audio_path}")
            return False
        
        try:
            if PYGAME_AVAILABLE:
                pygame.mixer.music.load(audio_path)
                pygame.mixer.music.play()
                
                if not async_play:
                    # Wait for playback to finish
                    while pygame.mixer.music.get_busy():
                        time.sleep(0.1)
                
                logger.info(f"🔊 Playing audio: {Path(audio_path).name}")
                return True
            else:
                # Try system command as fallback
                if os.name == 'posix':  # Linux/Mac
                    subprocess.Popen(['aplay' if audio_path.endswith('.wav') else 'mpg123', audio_path],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                elif os.name == 'nt':  # Windows
                    os.startfile(audio_path)
                
                logger.info(f"🔊 Playing audio (system): {Path(audio_path).name}")
                return True
                
        except Exception as e:
            logger.error(f"❌ Audio playback error: {e}")
            return False
    
    def speak(self, text: str, emotion: str = "energetic", play: bool = True) -> Optional[str]:
        """
        Generate and optionally play speech
        
        Args:
            text: Text to speak
            emotion: Emotion/energy level
            play: Whether to play audio immediately
            
        Returns:
            Path to generated audio file or None
        """
        # Generate speech
        audio_path = self.generate_speech(text, emotion)
        
        if audio_path and play:
            # Play audio asynchronously
            self.play_audio(audio_path, async_play=True)
        
        return audio_path


# Singleton instance
_voice_assistant_instance: Optional[VoiceAssistant] = None


def get_voice_assistant(gemini_api_key: Optional[str] = None) -> VoiceAssistant:
    """Get or create VoiceAssistant singleton instance"""
    global _voice_assistant_instance
    
    if _voice_assistant_instance is None:
        _voice_assistant_instance = VoiceAssistant(gemini_api_key=gemini_api_key)
    
    return _voice_assistant_instance

