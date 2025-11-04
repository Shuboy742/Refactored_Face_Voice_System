"""
Edge TTS Voice Assistant
Fallback TTS using Microsoft's Edge-TTS (local, free)
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict
import hashlib
import asyncio

logger = logging.getLogger(__name__)


def _ensure_dir(path: Path) -> None:
    try:
        path.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass


def _hash_key(text: str, emotion: str) -> str:
    h = hashlib.sha256()
    h.update((text + "|" + emotion).encode("utf-8"))
    return h.hexdigest()[:16]


def _run_async(coro):
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        # Run in a new loop when inside an existing event loop
        new_loop = asyncio.new_event_loop()
        try:
            return new_loop.run_until_complete(coro)
        finally:
            new_loop.close()
    else:
        return asyncio.run(coro)


class EdgeTTSVoiceAssistant:
    def __init__(self, output_dir: str = "outputs/voice"):
        self.available = False
        self.output_dir = Path(output_dir)
        _ensure_dir(self.output_dir)
        self.today_dir = self.output_dir / datetime.now().strftime('%Y-%m-%d')
        _ensure_dir(self.today_dir)
        self.voice = "en-IN-NeerjaNeural"
        try:
            import edge_tts  # noqa: F401  # type: ignore
            self.available = True
            logger.info("✅ Edge-TTS Voice Assistant initialized")
        except Exception as e:
            logger.warning(f"⚠️ Edge-TTS not available: {e}")

    @property
    def today_output_dir(self) -> Path:
        # Roll over daily
        td = self.output_dir / datetime.now().strftime('%Y-%m-%d')
        _ensure_dir(td)
        return td

    async def _synthesize(self, text: str, output_file: str) -> bool:
        try:
            import edge_tts  # type: ignore
            # Always pass Neerja voice; SSML may include <lang> for name
            communicate = edge_tts.Communicate(text, self.voice)
            await communicate.save(output_file)
            return True
        except Exception as e:
            logger.error(f"❌ Edge-TTS synthesis failed: {e}")
            return False

    def generate_speech(self, text: str, output_file: str, emotion: str = "energetic") -> bool:
        if not self.available:
            return False
        try:
            return bool(_run_async(self._synthesize(text, output_file)))
        except Exception as e:
            logger.error(f"❌ Edge-TTS generate_speech error: {e}")
            return False

    def generate_greeting(
        self,
        text: str,
        employee_id: str,
        employee_name: str,
        emotion: str = "energetic",
        play_audio: bool = True,
        use_cache: bool = True,
    ) -> Optional[str]:
        if not self.available:
            return None
        try:
            cache_key = _hash_key(text, emotion)
            cached_file = self.today_output_dir / f"cache_{cache_key}.mp3"
            if use_cache and cached_file.exists():
                return str(cached_file)

            filename = f"{employee_id}_{datetime.now().strftime('%H%M%S')}.mp3"
            output_file = str(self.today_output_dir / filename)
            ok = self.generate_speech(text=text, output_file=output_file, emotion=emotion)
            if not ok:
                return None
            if use_cache:
                try:
                    import shutil
                    shutil.copy2(output_file, cached_file)
                except Exception:
                    pass
            return output_file
        except Exception as e:
            logger.error(f"❌ Edge-TTS generate_greeting error: {e}")
            return None

    def speak(self, text: str, emotion: str = "energetic", play: bool = True) -> Optional[str]:
        if not self.available:
            return None
        filename = f"speech_{datetime.now().strftime('%H%M%S%f')}.mp3"
        output_file = str(self.today_output_dir / filename)
        ok = self.generate_speech(text=text, output_file=output_file, emotion=emotion)
        return output_file if ok else None

    def get_stats(self) -> Dict:
        try:
            audio_count = len(list(self.today_output_dir.glob("*.mp3")))
        except Exception:
            audio_count = 0
        return {
            "voice_engine": "edge-tts",
            "voice_name": self.voice,
            "available": self.available,
            "audio_generated_today": audio_count,
            "output_directory": str(self.today_output_dir),
        }


_edge_tts_assistant_instance: Optional[EdgeTTSVoiceAssistant] = None


def get_edge_tts_voice_assistant(output_dir: str = "outputs/voice") -> EdgeTTSVoiceAssistant:
    global _edge_tts_assistant_instance
    if _edge_tts_assistant_instance is None:
        _edge_tts_assistant_instance = EdgeTTSVoiceAssistant(output_dir=output_dir)
    return _edge_tts_assistant_instance


