"""Greeting system orchestrator combining modular services."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, TypedDict

from services.face_detection import DetectedFace, FaceDetectionResult, FaceDetectionService
from services.face_recognition import FaceRecognitionService, RecognitionResult
from services.greeting_logic import GreetingDecision, GreetingService
from services.text_to_speech import SynthesizedAudio, TTSService

try:  # pragma: no cover - optional dependency
    from pydub import AudioSegment
except ImportError:  # pragma: no cover - optional dependency
    AudioSegment = None  # type: ignore

try:  # pragma: no cover - optional dependency
    from mutagen.mp3 import MP3
except ImportError:  # pragma: no cover - optional dependency
    MP3 = None  # type: ignore

logger = logging.getLogger(__name__)


class ProcessedFace(TypedDict, total=False):
    """Structured result for each processed face in the pipeline."""

    detection: DetectedFace
    recognition: RecognitionResult
    greeting: GreetingDecision
    audio: SynthesizedAudio


class PipelineResult(TypedDict, total=False):
    """Return type for frame-level processing."""

    faces: List[ProcessedFace]


class _GreetingManagerAdapter:
    """Compatibility adapter exposing tracker-like APIs used by legacy code."""

    def __init__(self, service: GreetingService):
        self._service = service
        self._tracker = getattr(service, "tracker", None)

    def should_greet(
        self,
        visitor_id: str,
        visitor_name: Optional[str] = None,
        cooldown_seconds: int = 0,
    ) -> bool:
        if self._tracker is None:
            return True
        # Basic implementation ignores cooldown_seconds for now (legacy usage passes 0)
        try:
            return self._tracker.can_greet(visitor_id)  # type: ignore[attr-defined]
        except AttributeError:
            return True


class GreetingSystemOrchestrator:
    """High-level coordinator composing detection, recognition, greeting, and TTS services."""

    def __init__(
        self,
        *,
        detector: Optional[FaceDetectionService] = None,
        recognizer: Optional[FaceRecognitionService] = None,
        greeting: Optional[GreetingService] = None,
        tts: Optional[TTSService] = None,
    ) -> None:
        try:
            self.detector = detector or FaceDetectionService()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to initialise face detection service: %s", exc)
            self.detector = None

        try:
            self.recognizer = recognizer or FaceRecognitionService()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to initialise face recognition service: %s", exc)
            self.recognizer = None

        try:
            self.greeting = greeting or GreetingService()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to initialise greeting service: %s", exc)
            self.greeting = GreetingService()

        try:
            self.tts = tts or TTSService()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to initialise TTS service: %s", exc)
            self.tts = None

        self.greeting_manager = _GreetingManagerAdapter(self.greeting)

    # ------------------------------------------------------------------
    # Public orchestration helpers
    # ------------------------------------------------------------------
    def process_frame(
        self,
        frame,
        *,
        fast_mode: bool = False,
        confidence_threshold: Optional[float] = None,
        synthesize_audio: bool = False,
        play_audio: bool = False,
    ) -> PipelineResult:
        """Process a video frame through detection → recognition → greeting → TTS."""

        faces_output: List[ProcessedFace] = []
        if self.detector is None:
            logger.debug("Detection service unavailable; skipping frame processing")
            return {"faces": faces_output}

        detection: FaceDetectionResult = self.detector.detect(
            frame,
            fast_mode=fast_mode,
            confidence_threshold=confidence_threshold,
        )

        for face in detection.get("faces", []):
            processed = self._process_detected_face(
                face,
                synthesize_audio=synthesize_audio,
                play_audio=play_audio,
            )
            if processed is not None:
                faces_output.append(processed)

        return {"faces": faces_output}

    def process_face_image(
        self,
        face: DetectedFace,
        *,
        synthesize_audio: bool = False,
        play_audio: bool = False,
    ) -> Optional[ProcessedFace]:
        """Process a single cropped face image."""

        return self._process_detected_face(
            face,
            synthesize_audio=synthesize_audio,
            play_audio=play_audio,
        )

    def greet_employee(
        self,
        employee_id: str,
        employee_name: Optional[str] = None,
        *,
        detected_emotion: str = "neutral",
        play_audio: bool = False,
    ) -> Optional[SynthesizedAudio]:
        """Generate greeting audio for a known employee."""

        if self.greeting is None or self.tts is None:
            logger.warning("Greeting or TTS service unavailable; cannot greet employee")
            return None

        person_data = {
            "person_id": employee_id,
            "name": employee_name,
            "confidence": 1.0,
            "match_source": "database",
            "metadata": {"type": "known", "employee_id": employee_id, "emotion": detected_emotion},
        }
        decision = self.greeting.decide(person_data)
        if not decision.get("should_greet"):
            return None

        greeting_text = decision.get("greeting_text") or self.tts.generate_employee_greeting(
            employee_name or "there"
        )
        audio_result = self.tts.synthesize(
            greeting_text,
            play_audio=play_audio,
        )
        if not audio_result.get("success"):
            return None

        audio_result["greeting_text"] = greeting_text
        audio_result["greeting_type"] = decision.get("greeting_type", "known_employee")
        audio_result["decision"] = decision
        audio_result["audio_file"] = audio_result.get("audio_path")
        audio_result["audio_duration"] = audio_result.get("duration_seconds", 0.0)
        return audio_result

    def greet_unknown(
        self,
        unknown_id: str,
        *,
        play_audio: bool = False,
    ) -> Optional[SynthesizedAudio]:
        """Generate greeting audio for an unknown visitor."""

        if self.greeting is None or self.tts is None:
            logger.warning("Greeting or TTS service unavailable; cannot greet unknown visitor")
            return None

        person_data = {
            "person_id": "unknown",
            "name": None,
            "confidence": 0.0,
            "match_source": "new",
            "metadata": {"type": "unknown", "unknown_id": unknown_id},
        }
        decision = self.greeting.decide(person_data)
        if not decision.get("should_greet"):
            return None

        greeting_text = decision.get("greeting_text") or self.tts.generate_visitor_greeting()
        audio_result = self.tts.synthesize(
            greeting_text,
            play_audio=play_audio,
        )
        if not audio_result.get("success"):
            return None

        audio_result["greeting_text"] = greeting_text
        audio_result["greeting_type"] = decision.get("greeting_type", "unknown_visitor")
        audio_result["decision"] = decision
        audio_result["audio_file"] = audio_result.get("audio_path")
        audio_result["audio_duration"] = audio_result.get("duration_seconds", 0.0)
        return audio_result

    def get_service_status(self) -> Dict[str, Any]:
        """Return availability information for orchestrated services."""

        status = {
            "detector": self.detector is not None,
            "recognizer": self.recognizer is not None,
            "greeting": self.greeting is not None,
            "tts": self.tts is not None,
        }
        return {"service_status": status}

    def _get_audio_duration(self, audio_path: str) -> float:
        """Best-effort estimation of audio duration in seconds."""
        path = Path(audio_path)
        if not path.exists():
            return 0.0
        try:
            if AudioSegment is not None:
                audio = AudioSegment.from_file(path)
                return len(audio) / 1000.0
            if MP3 is not None:
                audio = MP3(path)
                return float(audio.info.length)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Audio duration estimation failed: %s", exc)
        return 5.0

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _process_detected_face(
        self,
        face: DetectedFace,
        *,
        synthesize_audio: bool,
        play_audio: bool,
    ) -> Optional[ProcessedFace]:
        if self.recognizer is None or self.greeting is None:
            return None

        recognition = self.recognizer.recognize(face["face_image"])
        person_data = {
            "person_id": recognition.get("person_id"),
            "name": recognition.get("name"),
            "confidence": recognition.get("confidence", 0.0),
            "match_source": recognition.get("match_source"),
            "metadata": recognition.get("metadata", {}),
        }
        greeting = self.greeting.decide(person_data)

        processed: ProcessedFace = {
            "detection": face,
            "recognition": recognition,
            "greeting": greeting,
        }

        if synthesize_audio and greeting.get("should_greet") and self.tts:
            greeting_text = greeting.get("greeting_text")
            if not greeting_text:
                if greeting.get("greeting_type") == "known_employee":
                    greeting_text = self.tts.generate_employee_greeting(recognition.get("name") or "there")
                else:
                    greeting_text = self.tts.generate_visitor_greeting()
            audio_result = self.tts.synthesize(
                greeting_text,
                play_audio=play_audio,
            )
            if audio_result.get("success"):
                audio_result["greeting_text"] = greeting_text
                audio_result["greeting_type"] = greeting.get("greeting_type")
                processed["audio"] = audio_result

        return processed


__all__ = [
    "GreetingSystemOrchestrator",
    "ProcessedFace",
    "PipelineResult",
]
