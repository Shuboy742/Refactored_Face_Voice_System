import os
import asyncio
import logging
from datetime import datetime
from typing import Optional, Literal
import threading
import platform

# TTS imports
try:
    import edge_tts
    EDGE_TTS_AVAILABLE = True
except ImportError:
    EDGE_TTS_AVAILABLE = False
    logging.warning("edge-tts not installed. Run: pip install edge-tts")

try:
    from gtts import gTTS
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False
    logging.warning("gTTS not installed. Run: pip install gtts")

# Audio playback
try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    logging.warning("pygame not installed. Run: pip install pygame")

logger = logging.getLogger(__name__)

TimeOfDay = Literal["morning", "afternoon", "evening", "night"]


class VoiceService:
    """
    Professional TTS service with Edge TTS and gTTS fallback
    Designed for plug-and-play usage in any project
    """

    def __init__(self, output_dir: str = "outputs/voice"):
        """
        Initialize voice service
        
        Args:
            output_dir: Directory to store voice files
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Voice configuration - Indian English female voice
        self.edge_voice = "en-IN-NeerjaNeural"  # Energetic Indian English voice
        self.gtts_lang = "en"
        self.gtts_tld = "co.in"  # Indian accent
        
        logger.info(f"🎤 Voice Service initialized | Edge TTS: {EDGE_TTS_AVAILABLE} | gTTS: {GTTS_AVAILABLE}")

    def get_time_of_day(self) -> TimeOfDay:
        """Get current time of day for contextual greetings"""
        hour = datetime.now().hour
        
        if 5 <= hour < 12:
            return "morning"
        elif 12 <= hour < 17:
            return "afternoon"
        elif 17 <= hour < 21:
            return "evening"
        else:
            return "night"

    def generate_employee_greeting(self, name: str) -> str:
        """
        Generate simple time-based greeting for registered employee
        
        Args:
            name: Employee's first name
            
        Returns:
            Greeting text
        """
        time_of_day = self.get_time_of_day()
        
        greetings = {
            "morning": f"Good morning, {name}!",
            "afternoon": f"Good afternoon, {name}!",
            "evening": f"Good evening, {name}!",
            "night": f"Hello, {name}!"
        }
        
        return greetings[time_of_day]

    def generate_visitor_greeting(self) -> str:
        """
        Generate energetic welcome message for unknown visitors
        
        Returns:
            Welcome message with company services
        """
        return (
            "Welcome to Stark Digital's AI Studio! "
            "We're here to offer our amazing AI services: "
            "Staff Augmentation, Dedicated Teams, Software Development, "
            "AI Development, Website Development, Frontend Development, "
            "Full Stack Development, and QA Testing and Automation. "
            "Let's build something awesome together!"
        )

    async def _generate_edge_tts(self, text: str, output_path: str) -> bool:
        """
        Generate audio using Edge TTS (primary method)
        
        Args:
            text: Text to convert
            output_path: Where to save audio file
            
        Returns:
            True if successful, False otherwise
        """
        if not EDGE_TTS_AVAILABLE:
            return False
        
        try:
            communicate = edge_tts.Communicate(text, self.edge_voice)
            await communicate.save(output_path)
            logger.info(f"✅ Edge TTS: Generated audio at {output_path}")
            return True
        except Exception as e:
            logger.error(f"❌ Edge TTS failed: {e}")
            return False

    def _generate_gtts(self, text: str, output_path: str) -> bool:
        """
        Generate audio using gTTS (fallback method)
        
        Args:
            text: Text to convert
            output_path: Where to save audio file
            
        Returns:
            True if successful, False otherwise
        """
        if not GTTS_AVAILABLE:
            return False
        
        try:
            tts = gTTS(text=text, lang=self.gtts_lang, tld=self.gtts_tld, slow=False)
            tts.save(output_path)
            logger.info(f"✅ gTTS: Generated audio at {output_path}")
            return True
        except Exception as e:
            logger.error(f"❌ gTTS failed: {e}")
            return False

    def generate_audio(self, text: str, filename: Optional[str] = None) -> Optional[str]:
        """
        Generate audio file using Edge TTS with gTTS fallback
        
        Args:
            text: Text to convert to speech
            filename: Optional custom filename
            
        Returns:
            Path to generated audio file, or None if failed
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"greeting_{timestamp}.mp3"
        
        output_path = os.path.join(self.output_dir, filename)
        
        # Try Edge TTS first
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            success = loop.run_until_complete(self._generate_edge_tts(text, output_path))
            loop.close()
            
            if success and os.path.exists(output_path):
                return output_path
        except Exception as e:
            logger.warning(f"Edge TTS error: {e}, falling back to gTTS")
        
        # Fallback to gTTS
        if self._generate_gtts(text, output_path):
            if os.path.exists(output_path):
                return output_path
        
        logger.error("❌ All TTS methods failed")
        return None

    def play_audio(self, audio_path: str, blocking: bool = False) -> bool:
        """
        Play audio file using pygame
        
        Args:
            audio_path: Path to audio file
            blocking: If True, wait for playback to complete
            
        Returns:
            True if successful, False otherwise
        """
        if not PYGAME_AVAILABLE:
            logger.error("pygame not available for audio playback")
            return False
        
        if not os.path.exists(audio_path):
            logger.error(f"Audio file not found: {audio_path}")
            return False
        
        try:
            pygame.mixer.music.load(audio_path)
            pygame.mixer.music.play()
            logger.info(f"🔊 Playing audio: {audio_path}")
            
            if blocking:
                while pygame.mixer.music.get_busy():
                    pygame.time.Clock().tick(10)
            
            return True
        except Exception as e:
            logger.error(f"❌ Audio playback failed: {e}")
            return False

    def speak(self, text: str, blocking: bool = False) -> bool:
        """
        Generate and play audio (convenience method)
        
        Args:
            text: Text to speak
            blocking: If True, wait for playback to complete
            
        Returns:
            True if successful, False otherwise
        """
        audio_path = self.generate_audio(text)
        if audio_path:
            return self.play_audio(audio_path, blocking=blocking)
        return False

    def speak_async(self, text: str) -> threading.Thread:
        """
        Speak text in background thread (non-blocking)
        
        Args:
            text: Text to speak
            
        Returns:
            Thread object (can be used to wait if needed)
        """
        thread = threading.Thread(target=self.speak, args=(text, False), daemon=True)
        thread.start()
        logger.info(f"🎵 Started async speech: '{text[:50]}...'")
        return thread

    def greet_employee(self, name: str, async_mode: bool = True) -> Optional[threading.Thread]:
        """
        Greet registered employee with time-based greeting
        
        Args:
            name: Employee's first name
            async_mode: If True, play in background (recommended)
            
        Returns:
            Thread object if async, None if blocking
        """
        greeting = self.generate_employee_greeting(name)
        logger.info(f"👤 Greeting employee: {greeting}")
        
        if async_mode:
            return self.speak_async(greeting)
        else:
            self.speak(greeting, blocking=True)
            return None

    def greet_visitor(self, async_mode: bool = True) -> Optional[threading.Thread]:
        """
        Greet unknown visitor with company welcome message
        
        Args:
            async_mode: If True, play in background (recommended)
            
        Returns:
            Thread object if async, None if blocking
        """
        greeting = self.generate_visitor_greeting()
        logger.info(f"👋 Greeting visitor: {greeting[:50]}...")
        
        if async_mode:
            return self.speak_async(greeting)
        else:
            self.speak(greeting, blocking=True)
            return None


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    voice = VoiceService()
    
    print("\n🧪 Testing Voice Service\n")
    
    # Test 1: Employee greeting
    print("Test 1: Employee Greeting")
    voice.greet_employee("Sam", async_mode=False)
    
    # Test 2: Visitor greeting
    print("\nTest 2: Visitor Greeting")
    voice.greet_visitor(async_mode=False)
    
    print("\n✅ Tests complete!")


