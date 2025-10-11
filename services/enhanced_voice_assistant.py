"""
Enhanced Voice Assistant with Multiple TTS Engines
Primary: Gemini TTS with Native Sulafat Voice
Secondary: Coqui XTTS-v2 with voice cloning
Fallback: gTTS with Indian English accent
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
import tempfile
import subprocess

# Gemini TTS
try:
    from .gemini_tts_assistant import get_gemini_tts_assistant
    GEMINI_TTS_AVAILABLE = True
except ImportError:
    GEMINI_TTS_AVAILABLE = False
    logging.warning("Gemini TTS not available")

# Audio playback
try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    logging.warning("pygame not available - audio playback disabled")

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
    from pydub.effects import normalize
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False
    logging.warning("pydub not available - audio effects disabled")

logger = logging.getLogger(__name__)


class EnhancedVoiceAssistant:
    """
    Enhanced Voice Assistant with XTTS-v2 voice cloning
    Features:
    - Coqui XTTS-v2 for high-quality voice cloning
    - gTTS with Indian English accent as fallback
    - Automatic voice sample management
    """
    
    def __init__(self, 
                 output_dir: str = "outputs/voice",
                 voice_sample_path: Optional[str] = None,
                 gemini_api_key: Optional[str] = None):
        """
        Initialize Enhanced Voice Assistant
        
        Args:
            output_dir: Directory to save generated audio files
            voice_sample_path: Path to Sulafat voice sample for cloning
            gemini_api_key: Gemini API key for TTS
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create today's output directory
        today = datetime.now().strftime('%Y-%m-%d')
        self.today_output_dir = self.output_dir / today
        self.today_output_dir.mkdir(parents=True, exist_ok=True)
        
        # Voice sample for cloning
        self.voice_sample_path = voice_sample_path
        
        # Initialize TTS engines
        self.gemini_tts = None
        self.gemini_available = False
        self.coqui_tts = None
        self.coqui_available = False
        
        # Initialize Gemini TTS (Primary)
        if GEMINI_TTS_AVAILABLE:
            self.gemini_tts = get_gemini_tts_assistant(
                api_key=gemini_api_key,
                output_dir=output_dir
            )
            self.gemini_available = self.gemini_tts.available
        
        # Initialize Coqui (Secondary)
        self._init_coqui()
        
        logger.info("✅ Enhanced Voice Assistant initialized")
        logger.info(f"   Gemini TTS (Sulafat): {'✓' if self.gemini_available else '✗'}")
        logger.info(f"   Coqui XTTS-v2: {'✓' if self.coqui_available else '✗'}")
        logger.info(f"   gTTS Fallback: {'✓' if GTTS_AVAILABLE else '✗'}")
    
    def _init_coqui(self):
        """Initialize Coqui XTTS-v2 for voice cloning"""
        if not COQUI_AVAILABLE:
            logger.warning("⚠️  Coqui TTS not available")
            return
        
        try:
            # Load XTTS-v2 model
            logger.info("🔄 Loading Coqui XTTS-v2 model...")
            self.coqui_tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2")
            self.coqui_available = True
            logger.info("✅ Coqui XTTS-v2 loaded successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Coqui XTTS-v2: {e}")
            self.coqui_tts = None
            self.coqui_available = False
    
    def generate_with_coqui(self, 
                           text: str, 
                           output_file: str,
                           language: str = "en") -> bool:
        """
        Generate speech using Coqui XTTS-v2
        
        Args:
            text: Text to convert to speech
            output_file: Output file path
            language: Language code (default: "en")
            
        Returns:
            True if successful, False otherwise
        """
        if not self.coqui_available:
            return False
        
        try:
            logger.debug(f"🎤 Generating with Coqui XTTS-v2: {text[:50]}...")
            
            if self.voice_sample_path and Path(self.voice_sample_path).exists():
                # Voice cloning mode
                self.coqui_tts.tts_to_file(
                    text=text,
                    speaker_wav=self.voice_sample_path,
                    language=language,
                    file_path=output_file
                )
                logger.info("✅ Coqui voice cloning successful")
            else:
                # Default voice mode
                self.coqui_tts.tts_to_file(
                    text=text,
                    language=language,
                    file_path=output_file
                )
                logger.info("✅ Coqui TTS successful (default voice)")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Coqui generation failed: {e}")
            return False
    
    def generate_with_gtts(self,
                          text: str,
                          output_file: str,
                          slow: bool = False) -> bool:
        """
        Generate speech using gTTS with Indian English accent
        
        Args:
            text: Text to convert to speech
            output_file: Output file path
            slow: Speak slowly (default: False)
            
        Returns:
            True if successful, False otherwise
        """
        if not GTTS_AVAILABLE:
            return False
        
        try:
            logger.debug(f"🎤 Generating with gTTS (Indian English): {text[:50]}...")
            
            # Generate with Indian English accent
            tts = gTTS(
                text=text,
                lang='en',
                tld='co.in',  # Indian English accent
                slow=slow
            )
            
            # Save to file
            tts.save(output_file)
            
            # Optional: Enhance audio quality with pydub
            if PYDUB_AVAILABLE:
                try:
                    audio = AudioSegment.from_mp3(output_file)
                    
                    # Normalize audio
                    audio = normalize(audio)
                    
                    # Export with better quality
                    audio.export(output_file, format="mp3", bitrate="192k")
                    logger.debug("🎵 Audio enhanced with pydub")
                    
                except Exception as e:
                    logger.debug(f"⚠️  Audio enhancement skipped: {e}")
            
            logger.info("✅ gTTS generation successful (Indian English accent)")
            return True
            
        except Exception as e:
            logger.error(f"❌ gTTS generation failed: {e}")
            return False
    
    def generate_greeting(self,
                         text: str,
                         employee_id: str,
                         employee_name: str,
                         play_audio: bool = True) -> Optional[str]:
        """
        Generate and optionally play greeting audio
        
        Args:
            text: Greeting text
            employee_id: Employee ID
            employee_name: Employee name
            play_audio: Whether to play audio immediately
            
        Returns:
            Path to generated audio file or None if failed
        """
        # Create unique filename
        timestamp = datetime.now().strftime('%H%M%S')
        filename = f"{employee_id}_{timestamp}.wav"
        output_file = str(self.today_output_dir / filename)
        
        success = False
        method_used = None
        
        # Try Gemini TTS first (Primary - Native Sulafat voice)
        if self.gemini_available:
            logger.info(f"🎤 Attempting Gemini TTS (Sulafat) for {employee_name}...")
            success = self.gemini_tts.generate_speech(text, output_file, voice_name="Sulafat")
            
            if success:
                method_used = "Gemini TTS (Sulafat)"
                logger.info(f"✅ Used Gemini TTS (Sulafat) for {employee_name}")
        
        # Try Coqui XTTS-v2 second (Secondary)
        if not success and self.coqui_available:
            output_file = output_file.replace('.wav', '.mp3')  # Coqui uses mp3
            logger.info(f"🎤 Attempting Coqui XTTS-v2 for {employee_name}...")
            success = self.generate_with_coqui(text, output_file)
            
            if success:
                method_used = "Coqui XTTS-v2"
                logger.info(f"✅ Used Coqui XTTS-v2 for {employee_name}")
        
        # Fallback to gTTS with Indian English accent (Tertiary)
        if not success and GTTS_AVAILABLE:
            output_file = output_file.replace('.wav', '.mp3')  # gTTS uses mp3
            logger.info(f"🎤 Falling back to gTTS (Indian English) for {employee_name}...")
            success = self.generate_with_gtts(text, output_file)
            
            if success:
                method_used = "gTTS (Indian English)"
                logger.info(f"✅ Used gTTS fallback for {employee_name}")
        
        if not success:
            logger.error(f"❌ All TTS methods failed for {employee_name}")
            return None
        
        # Play audio if requested
        if play_audio and PYGAME_AVAILABLE:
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
    
    def set_voice_sample(self, sample_path: str):
        """
        Set voice sample for cloning
        
        Args:
            sample_path: Path to voice sample file
        """
        if Path(sample_path).exists():
            self.voice_sample_path = sample_path
            logger.info(f"✅ Voice sample updated: {sample_path}")
        else:
            logger.error(f"❌ Voice sample not found: {sample_path}")
    
    def generate_sample_voice(self, text: str = None) -> Optional[str]:
        """
        Generate a sample voice file for Sulafat voice
        This creates a female voice sample using gTTS
        
        Args:
            text: Sample text (optional)
            
        Returns:
            Path to generated sample file or None
        """
        if text is None:
            text = "Hello! I am your friendly voice assistant. Welcome to our office!"
        
        sample_dir = self.output_dir / "samples"
        sample_dir.mkdir(exist_ok=True)
        
        sample_file = str(sample_dir / "sulafat_sample.mp3")
        
        # Generate with gTTS (Indian English, female voice)
        if self.generate_with_gtts(text, sample_file):
            logger.info(f"✅ Sample voice generated: {sample_file}")
            return sample_file
        
        return None


# Singleton instance
_enhanced_voice_assistant_instance: Optional[EnhancedVoiceAssistant] = None


def get_enhanced_voice_assistant(
    output_dir: str = "outputs/voice",
    voice_sample_path: Optional[str] = None,
    gemini_api_key: Optional[str] = None
) -> EnhancedVoiceAssistant:
    """Get or create EnhancedVoiceAssistant singleton instance"""
    global _enhanced_voice_assistant_instance
    
    if _enhanced_voice_assistant_instance is None:
        _enhanced_voice_assistant_instance = EnhancedVoiceAssistant(
            output_dir=output_dir,
            voice_sample_path=voice_sample_path,
            gemini_api_key=gemini_api_key
        )
    
    return _enhanced_voice_assistant_instance

