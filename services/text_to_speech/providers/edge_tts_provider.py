"""Edge TTS provider implementation."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Optional

try:  # pragma: no cover - optional dependency
    import edge_tts
except ImportError:  # pragma: no cover - gracefully handled by TTSService
    edge_tts = None

logger = logging.getLogger(__name__)


class EdgeTTSProvider:
    name = "edge_tts"

    def __init__(
        self,
        *,
        voice: str = "en-US-JennyNeural",
        rate: Optional[str] = None,
        volume: Optional[str] = None,
    ) -> None:
        self.voice = voice
        self.rate = rate
        self.volume = volume
        self.available = edge_tts is not None

    def is_available(self) -> bool:
        return self.available

    async def _synthesize_async(self, text: str, output_path: Path) -> bool:
        if edge_tts is None:
            raise RuntimeError("edge-tts package not installed")

        kwargs = {}
        if self.rate is not None:
            kwargs["rate"] = self.rate
        if self.volume is not None:
            kwargs["volume"] = self.volume

        communicate = edge_tts.Communicate(text, self.voice, **kwargs)
        await communicate.save(str(output_path))
        return output_path.exists()

    def synthesize(self, text: str, output_path: Path) -> bool:
        if not self.available:
            logger.debug("Edge TTS provider unavailable")
            return False
        try:
            asyncio.run(self._synthesize_async(text, output_path))
            logger.info("Edge TTS generated audio: %s", output_path)
            return True
        except Exception as exc:  # pragma: no cover - runtime behaviour
            logger.error("Edge TTS synthesis failed: %s", exc)
            return False
