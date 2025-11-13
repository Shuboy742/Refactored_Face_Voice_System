#!/usr/bin/env python3
"""Standalone text-to-speech test script."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from services.text_to_speech import TTSService


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthesize speech using the configured TTS providers.")
    parser.add_argument("text", help="Text to synthesize (use quotes for phrases)")
    parser.add_argument("--voice", help="Override Edge TTS voice for this run")
    parser.add_argument("--output", help="Optional filename for the generated audio (saved under outputs/voice)")
    parser.add_argument("--play", action="store_true", help="Play audio after synthesis")
    args = parser.parse_args()

    if args.voice:
        os.environ["EDGE_TTS_VOICE"] = args.voice

    tts = TTSService()
    result = tts.synthesize(args.text, play_audio=args.play, filename=args.output)
    if result["success"]:
        print("✅ Synthesis successful")
        print(f"Provider     : {result.get('provider')}")
        print(f"Audio Path   : {result.get('audio_path')}")
        print(f"Audio Length : {result.get('audio_duration', 0.0):.2f}s")
    else:
        print("❌ Synthesis failed")
        print(f"Reason: {result.get('message')}")


if __name__ == "__main__":
    main()
