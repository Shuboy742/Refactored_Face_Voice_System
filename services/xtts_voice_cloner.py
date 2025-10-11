"""
XTTSv2 Voice Cloning Implementation
Clones Gemini Sulafat voice for employee greetings
"""

import torch
import os
import logging
from pathlib import Path
from typing import Optional
from datetime import datetime

# Coqui TTS
try:
    from TTS.api import TTS
    COQUI_AVAILABLE = True
except ImportError:
    COQUI_AVAILABLE = False
    logging.warning("TTS (Coqui) not available - XTTSv2 disabled")

# Audio playback
try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    logging.warning("pygame not available")

# Audio processing
try:
    from pydub import AudioSegment
    from pydub.effects import normalize
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False
    logging.warning("pydub not available")

logger = logging.getLogger(__name__)


class VoiceCloner:
    """
    Handles voice cloning using Coqui XTTSv2 with Sulafat voice reference.
    
    Features:
    - Clones Sulafat voice from reference audio
    - Supports emotion-based speech variations
    - Indian English accent preservation
    - GPU acceleration if available
    """
    
    def __init__(self, reference_audio_path: str = "voice_samples/reference/sulafat_reference_1.wav"):
        """
        Initialize XTTSv2 voice cloner.
        
        Args:
            reference_audio_path: Path to Sulafat reference audio for cloning
        """
        self.reference_audio = Path(reference_audio_path)
        self.cache_dir = Path(os.getenv('VOICE_CACHE_DIR', 'outputs/voice'))
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Check for reference audio
        if not self.reference_audio.exists():
            logger.warning(
                f"⚠️  Reference audio not found: {self.reference_audio}\n"
                f"   Run: python scripts/capture_sulafat_voice.py"
            )
            self.available = False
            return
        
        if not COQUI_AVAILABLE:
            logger.warning("⚠️  Coqui TTS not available")
            self.available = False
            return
        
        logger.info("🔄 Initializing XTTSv2 model...")
        
        # Check device
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"   Using device: {device}")
        
        try:
            # Load XTTSv2 model
            self.tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
            self.device = device
            self.available = True
            
            logger.info("✅ XTTSv2 model loaded successfully")
            logger.info(f"✅ Using reference voice: {self.reference_audio}")
            
        except Exception as e:
            logger.error(f"❌ Failed to load XTTSv2: {e}")
            self.available = False
    
    def clone_voice(self,
                   text: str,
                   output_path: Optional[str] = None,
                   language: str = "en",
                   speed: float = 1.0) -> Optional[str]:
        """
        Generate speech using cloned Sulafat voice.
        
        Args:
            text: Text to convert to speech
            output_path: Where to save audio file (auto-generated if None)
            language: Language code (default: "en" for English)
            speed: Speech speed multiplier (1.0 = normal, 1.25 = energetic)
            
        Returns:
            Path to generated audio file or None if failed
        """
        if not self.available:
            return None
        
        if output_path is None:
            # Auto-generate output filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.cache_dir / f"greeting_{timestamp}.wav"
        else:
            output_path = Path(output_path)
        
        logger.info(f"🎤 Generating speech with cloned Sulafat voice: {text[:50]}...")
        
        try:
            # Generate audio using XTTSv2 with voice cloning
            self.tts.tts_to_file(
                text=text,
                file_path=str(output_path),
                speaker_wav=str(self.reference_audio),
                language=language,
                speed=speed
            )
            
            logger.info(f"✅ Audio generated: {output_path.name}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"❌ Error generating audio: {str(e)}")
            return None
    
    def generate_with_emotion(self,
                            text: str,
                            emotion: str = "neutral",
                            output_path: Optional[str] = None) -> Optional[str]:
        """
        Generate speech with emotional context.
        Adjusts speed based on emotion.
        
        Args:
            text: Text to speak
            emotion: Emotion type (happy, neutral, sad, energetic)
            output_path: Output file path
            
        Returns:
            Path to generated audio or None if failed
        """
        # Emotion-based speed configuration
        emotion_config = {
            "happy": 1.3,      # Faster for happiness
            "neutral": 1.25,   # Slightly energetic
            "sad": 1.1,        # Slower for empathy
            "energetic": 1.4,  # Very fast for energy
            "birthday": 1.35   # Fast and exciting
        }
        
        speed = emotion_config.get(emotion.lower(), 1.25)
        
        # Generate audio with adjusted speed
        audio_path = self.clone_voice(text, output_path, speed=speed)
        
        # Apply audio enhancement if available
        if audio_path and PYDUB_AVAILABLE:
            try:
                audio = AudioSegment.from_wav(audio_path)
                audio = normalize(audio)
                audio.export(audio_path, format="wav")
                logger.debug("🎵 Audio enhanced (normalized)")
            except Exception as e:
                logger.debug(f"⚠️  Audio enhancement skipped: {e}")
        
        return audio_path
    
    def play_audio(self, audio_path: str):
        """
        Play generated audio file.
        
        Args:
            audio_path: Path to audio file to play
        """
        if not PYGAME_AVAILABLE:
            logger.warning("⚠️  Pygame not available - cannot play audio")
            return
        
        try:
            pygame.mixer.music.load(audio_path)
            pygame.mixer.music.play()
            
            # Wait for playback to finish
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            
            logger.debug(f"🔊 Audio played: {Path(audio_path).name}")
            
        except Exception as e:
            logger.error(f"❌ Playback error: {str(e)}")


# Singleton instance
_voice_cloner_instance: Optional[VoiceCloner] = None


def get_voice_cloner(reference_audio_path: str = "voice_samples/reference/sulafat_reference_1.wav") -> VoiceCloner:
    """Get or create VoiceCloner singleton instance"""
    global _voice_cloner_instance
    
    if _voice_cloner_instance is None:
        _voice_cloner_instance = VoiceCloner(reference_audio_path)
    
    return _voice_cloner_instance


# Test function
def test_voice_cloning():
    """Test the voice cloning with sample greetings."""
    
    print("=" * 80)
    print("🧪 TESTING XTTSV2 VOICE CLONING WITH SULAFAT VOICE")
    print("=" * 80)
    print()
    
    cloner = get_voice_cloner()
    
    if not cloner.available:
        print("❌ Voice cloner not available!")
        print("   Make sure you have:")
        print("   1. Run: python scripts/capture_sulafat_voice.py")
        print("   2. Reference audio exists in voice_samples/reference/")
        return
    
    test_greetings = [
        ("Happy birthday! Wishing you a fantastic year ahead!", "birthday"),
        ("Good morning! Hope you have a great day at work.", "neutral"),
        ("You're doing amazing work! Keep it up!", "energetic")
    ]
    
    for idx, (text, emotion) in enumerate(test_greetings, 1):
        print(f"🧪 Test {idx}/{len(test_greetings)}")
        print(f"   Emotion: {emotion}")
        print(f"   Text: {text}")
        print("-" * 80)
        
        audio_path = cloner.generate_with_emotion(text, emotion)
        
        if audio_path:
            size = Path(audio_path).stat().st_size / 1024
            print(f"   ✅ Generated: {Path(audio_path).name} ({size:.1f} KB)")
            
            # Play the audio
            print("   🔊 Playing audio...")
            cloner.play_audio(audio_path)
        else:
            print("   ❌ Failed to generate")
        
        print()
    
    print("=" * 80)
    print("✅ VOICE CLONING TEST COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    test_voice_cloning()

