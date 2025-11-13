#!/usr/bin/env python3
from __future__ import annotations

"""Midnight maintenance script for greeting system.

Tasks performed:
- Purge previously synthesized audio clips.
- Reset slot-based greeting tracking.
- Reset unknown visitor tracking caches.

Safe to run multiple times; intended for daily cron execution shortly after midnight.
"""

import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Iterable

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] midnight-reset: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
VOICE_OUTPUT_DIR = PROJECT_ROOT / "outputs" / "voice"
GREETING_TRACKING_FILE = PROJECT_ROOT / "data" / "greeting_tracking.json"
UNKNOWN_TRACKING_FILE = PROJECT_ROOT / "data" / "unknown_tracking.json"
UNKNOWN_FACES_DIR = PROJECT_ROOT / "data" / "unknown_faces"


def _delete_files(directory: Path, patterns: Iterable[str]) -> int:
    removed = 0
    if not directory.exists():
        return removed

    for pattern in patterns:
        for file_path in directory.glob(pattern):
            if not file_path.is_file():
                continue
            try:
                file_path.unlink()
                removed += 1
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed deleting %s: %s", file_path, exc)
    return removed


def reset_voice_outputs() -> None:
    removed = _delete_files(VOICE_OUTPUT_DIR, ("*.mp3", "*.wav", "*.ogg"))
    if removed:
        logger.info("Removed %d synthesized audio files from %s", removed, VOICE_OUTPUT_DIR)
    else:
        logger.info("No synthesized audio files found in %s", VOICE_OUTPUT_DIR)


def reset_greeting_tracking() -> None:
    GREETING_TRACKING_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        GREETING_TRACKING_FILE.write_text("{}\n", encoding="utf-8")
        logger.info("Greeting tracking reset at %s", GREETING_TRACKING_FILE)
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to reset greeting tracking: %s", exc)


def reset_unknown_tracking() -> None:
    try:
        UNKNOWN_TRACKING_FILE.parent.mkdir(parents=True, exist_ok=True)
        UNKNOWN_TRACKING_FILE.write_text("{}\n", encoding="utf-8")
        logger.info("Unknown tracking file reset at %s", UNKNOWN_TRACKING_FILE)
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to reset unknown tracking file: %s", exc)

    if not UNKNOWN_FACES_DIR.exists():
        return

    today_prefix = datetime.now().strftime("%Y-%m-%d")
    removed = 0
    for sub_path in UNKNOWN_FACES_DIR.iterdir():
        if not sub_path.is_dir() or sub_path.name.startswith(today_prefix):
            continue
        try:
            for file in sub_path.rglob("*"):
                if file.is_file():
                    file.unlink()
            for dir_path in sorted(sub_path.rglob("*"), reverse=True):
                if dir_path.is_dir():
                    dir_path.rmdir()
            sub_path.rmdir()
            removed += 1
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to clean %s: %s", sub_path, exc)
    if removed:
        logger.info("Pruned %d dated unknown face directories", removed)


def main() -> int:
    logger.info("Starting midnight reset tasks")
    reset_voice_outputs()
    reset_greeting_tracking()
    reset_unknown_tracking()
    logger.info("Midnight reset completed successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main())

