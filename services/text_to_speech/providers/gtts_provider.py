"""gTTS fallback provider implementation."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

try:  # pragma: no cover - optional dependency
    from gtts import gTTS
except ImportError:  # pragma: no cover
    gTTS = None

logger = logging.getLogger(__name__)


class GTTSProvider:
    name = "gtts"

    def __init__(self, *, language: str = "en", slow: bool = False) -> None:
        self.language = language
        self.slow = slow
        self.available = gTTS is not None

    def is_available(self) -> bool:
        return self.available

    def synthesize(self, text: str, output_path: Path) -> bool:
        if not self.available:
            logger.debug("gTTS provider unavailable")
            return False
        try:
            tts = gTTS(text=text, lang=self.language, slow=self.slow)
            tts.save(str(output_path))
            logger.info("gTTS generated audio: %s", output_path)
            return True
        except Exception as exc:  # pragma: no cover - runtime behaviour
            logger.error("gTTS synthesis failed: %s", exc)
            return False
