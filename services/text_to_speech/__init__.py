"""Text-to-speech service orchestrating primary and fallback providers."""

from __future__ import annotations

import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, TypedDict
from uuid import uuid4

try:  # pragma: no cover - optional dependency
    import pygame
except ImportError:  # pragma: no cover
    pygame = None

try:  # pragma: no cover - optional dependency
    from mutagen import File as MutagenFile
except ImportError:  # pragma: no cover
    MutagenFile = None

try:  # pragma: no cover - optional dependency
    from pydub import AudioSegment
except ImportError:  # pragma: no cover
    AudioSegment = None

from services.greeting_slots import get_current_slot

from .providers.edge_tts_provider import EdgeTTSProvider
from .providers.gtts_provider import GTTSProvider

logger = logging.getLogger(__name__)


class SynthesizedAudio(TypedDict, total=False):
    success: bool
    provider: str
    audio_path: str
    audio_duration: float
    message: str


class TTSService:
    """High level text-to-speech manager with Edge TTS primary and gTTS fallback."""

    def __init__(
        self,
        *,
        output_dir: str = "outputs/voice",
        primary: str = "edge_tts",
        fallback: str = "gtts",
    ) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.providers: List[Any] = []
        self._register_providers(primary, fallback)

    # ------------------------------------------------------------------
    # Provider orchestration
    # ------------------------------------------------------------------
    def _register_providers(self, primary: str, fallback: str) -> None:
        def build(provider_name: str) -> Optional[Any]:
            provider_name = provider_name.lower()
            if provider_name == "edge_tts":
                provider = EdgeTTSProvider(
                    voice=os.getenv("EDGE_TTS_VOICE", "en-IN-NeerjaNeural"),
                    rate=os.getenv("EDGE_TTS_RATE"),
                    volume=os.getenv("EDGE_TTS_VOLUME"),
                )
                return provider if provider.is_available() else None
            if provider_name == "gtts":
                provider = GTTSProvider(language=os.getenv("GTTS_LANG", "en"))
                return provider if provider.is_available() else None
            return None

        # ✅ CRITICAL: Add primary FIRST, then fallback to guarantee order
        # This ensures Edge TTS is always tried before gTTS
        for name in [primary, fallback]:
            provider = build(name)
            if provider and provider not in self.providers:
                self.providers.append(provider)
                logger.info("✅ Registered TTS provider: %s (order: %d)", name, len(self.providers))

        if not self.providers:
            logger.warning("No TTS providers available; audio synthesis will be disabled")
        else:
            logger.info("🎙️ TTS provider order: %s", [p.name for p in self.providers])

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------
    def generate_employee_greeting(self, employee_name: str) -> str:
        slot = get_current_slot()
        first_name = (employee_name or "there").strip().split()[0]
        phrases = {
            "morning": f"Good morning, {first_name}!",
            "afternoon": f"Good afternoon, {first_name}!",
            "evening": f"Good evening, {first_name}!",
            "night": f"Hello, {first_name}!",
        }
        return phrases.get(slot, f"Hello, {first_name}!")

    def generate_visitor_greeting(self) -> str:
        slot = get_current_slot()
        base = {
            "morning": "Good morning! Welcome to Stark Digital's AI Studio.",
            "afternoon": "Good afternoon! Welcome to Stark Digital's AI Studio.",
            "evening": "Good evening! Welcome to Stark Digital's AI Studio.",
            "night": "Hello! Welcome to Stark Digital's AI Studio.",
        }.get(slot, "Hello! Welcome to Stark Digital's AI Studio.")
        services_blurb = (
            "We offer AI Development, Staff Augmentation, Dedicated Teams, "
            "Software Development, Website Development, Frontend Development, "
            "Full Stack Development, and QA Automation services, "
            "Lets build something amazing together!"
        )
        return f"{base} {services_blurb}"

    def synthesize(
        self,
        text: str,
        *,
        play_audio: bool = False,
        filename: Optional[str] = None,
    ) -> SynthesizedAudio:
        if not text:
            return {"success": False, "message": "No text provided"}

        output_path = self._build_output_path(filename)

        # Try providers in order (Edge TTS first, then gTTS)
        for idx, provider in enumerate(self.providers):
            provider_name = getattr(provider, "name", "unknown")
            logger.info("🎙️ Attempting synthesis with provider #%d: %s", idx + 1, provider_name)
            try:
                if provider.synthesize(text, output_path):
                    duration = self._estimate_duration(output_path, text)
                    logger.info("✅ Synthesis succeeded with: %s (duration: %.2fs)", provider_name, duration)
                    if play_audio:
                        self.play_audio(str(output_path), blocking=True)
                    return {
                        "success": True,
                        "provider": provider_name,
                        "audio_path": str(output_path),
                        "audio_duration": duration,
                    }
                else:
                    logger.warning("⚠️ Synthesis failed with %s, trying next provider", provider_name)
            except Exception as e:
                logger.error("❌ Provider %s error: %s, trying next provider", provider_name, e)
                continue

        logger.error("❌ All TTS providers failed!")
        return {
            "success": False,
            "message": "All TTS providers failed",
            "audio_path": None,
        }

    def play_audio(self, audio_path: str, *, blocking: bool = False) -> bool:
        if pygame is None:  # pragma: no cover
            logger.warning("pygame not installed; cannot play audio")
            return False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.load(audio_path)
            pygame.mixer.music.play()
            logger.info("Playing audio: %s", audio_path)
            if blocking:
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)
            return True
        except Exception as exc:  # pragma: no cover - runtime behaviour
            logger.error("Audio playback failed: %s", exc)
            return False

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _build_output_path(self, filename: Optional[str]) -> Path:
        if filename:
            return self.output_dir / filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return self.output_dir / f"tts_{timestamp}_{uuid4().hex[:6]}.mp3"

    def _estimate_duration(self, audio_path: Path, text: str) -> float:
        if MutagenFile is not None:
            try:
                file = MutagenFile(str(audio_path))
                if file and file.info and getattr(file.info, "length", None):
                    return float(file.info.length)
            except Exception:  # pragma: no cover - best effort
                pass
        if AudioSegment is not None:
            try:
                segment = AudioSegment.from_file(str(audio_path))
                return len(segment) / 1000.0
            except Exception:  # pragma: no cover
                pass
        # Fallback: rough estimate based on word count (2.5 words/sec + buffer)
        words = len(text.split()) or 1
        return max(3.0, words / 2.5 + 1.0)


__all__ = ["TTSService", "SynthesizedAudio"]
