#!/usr/bin/env python3
"""Unified maintenance script.

Combines the capabilities of the previous helper scripts:

* Daily reset of greeting sessions (known + unknown visitors)
* Voice cache cleanup (configurable retention)
* Cron / systemd setup helpers for scheduling

Run ``python scripts/midnight_reset.py --help`` for usage details.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import platform
import subprocess
import sys
import textwrap
import time
from datetime import datetime
from pathlib import Path
from typing import Optional


PROJECT_ROOT = Path(__file__).parent.parent
LOG_FILE = PROJECT_ROOT / "logs" / "midnight_cleanup.log"
LOG_FILE.parent.mkdir(exist_ok=True, parents=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(LOG_FILE), logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


# File locations
VISITOR_TRACKING_FILE = PROJECT_ROOT / "visitor_tracking_timeslot.json"
UNKNOWN_TRACKING_FILE = PROJECT_ROOT / "data" / "unknown_tracking.json"
LEGACY_DETECTION_FILE = PROJECT_ROOT / "visitor_tracking.json"
VOICE_CACHE_DIR = PROJECT_ROOT / "outputs" / "voice"

# Retention defaults
DEFAULT_VOICE_MAX_AGE = 3
SAFE_VOICE_PREFIXES = ("cache_", "greeting_", "speech_", "test_", "temp_")


def format_size(size_bytes: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} PB"


def backup(path: Path) -> Optional[Path]:
    if not path.exists():
        return None

    backup_dir = PROJECT_ROOT / "backups" / "midnight_cleanup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"{path.stem}_{timestamp}{path.suffix}"
    backup_path.write_bytes(path.read_bytes())
    logger.info("📦 Backup created: %s", backup_path.relative_to(PROJECT_ROOT))
    return backup_path


# ---------------------------------------------------------------------------
# Core reset operations
# ---------------------------------------------------------------------------


def reset_known_visitors(dry_run: bool) -> None:
    logger.info("--- Resetting known employee greeting sessions ---")

    if not VISITOR_TRACKING_FILE.exists():
        logger.info("ℹ️  %s not found", VISITOR_TRACKING_FILE.name)
        return

    try:
        data = json.loads(VISITOR_TRACKING_FILE.read_text()) or {}
    except json.JSONDecodeError:
        logger.warning("Visitor tracking file malformed; rewriting")
        data = {}

    if not data:
        logger.info("✅ Known employee sessions already empty")
        return

    logger.info("📊 Clearing %d employee records", len(data))
    if dry_run:
        logger.info("[DRY RUN] Would reset known employee history")
        return

    backup(VISITOR_TRACKING_FILE)
    VISITOR_TRACKING_FILE.write_text("{}\n")
    logger.info("✅ Known employee sessions reset")


def reset_unknown_visitors(dry_run: bool) -> None:
    logger.info("--- Resetting unknown visitor history ---")

    if not UNKNOWN_TRACKING_FILE.exists():
        logger.info("ℹ️  %s not found", UNKNOWN_TRACKING_FILE)
        return

    try:
        data = json.loads(UNKNOWN_TRACKING_FILE.read_text()) or {}
    except json.JSONDecodeError:
        logger.warning("Unknown tracking file malformed; rewriting")
        data = {}

    if not data:
        logger.info("✅ Unknown visitor history already empty")
        return

    logger.info("📊 Clearing records for %d day entries", len(data))
    if dry_run:
        logger.info("[DRY RUN] Would reset unknown visitor history")
        return

    backup(UNKNOWN_TRACKING_FILE)
    UNKNOWN_TRACKING_FILE.write_text("{}\n")
    logger.info("✅ Unknown visitor history reset")


def cleanup_voice_cache(max_age_days: int, dry_run: bool) -> None:
    logger.info("--- Cleaning voice cache (>%d days) ---", max_age_days)

    if not VOICE_CACHE_DIR.exists():
        logger.info("ℹ️  Voice cache directory not found (%s)", VOICE_CACHE_DIR)
        return

    deleted_count = 0
    deleted_size = 0
    kept_count = 0
    kept_size = 0

    for mp3_file in VOICE_CACHE_DIR.rglob("*.mp3"):
        size = mp3_file.stat().st_size
        age_days = (time.time() - mp3_file.stat().st_mtime) / (24 * 3600)

        if not mp3_file.name.startswith(SAFE_VOICE_PREFIXES):
            kept_count += 1
            kept_size += size
            continue

        if age_days <= max_age_days:
            kept_count += 1
            kept_size += size
            continue

        if dry_run:
            logger.info(
                "[DRY RUN] Would delete %s (%.1f days old, %s)",
                mp3_file.relative_to(VOICE_CACHE_DIR),
                age_days,
                format_size(size),
            )
        else:
            mp3_file.unlink(missing_ok=True)
            logger.info(
                "✅ Deleted %s (%.1f days old, %s)",
                mp3_file.relative_to(VOICE_CACHE_DIR),
                age_days,
                format_size(size),
            )
        deleted_count += 1
        deleted_size += size

    logger.info(
        "📊 Voice cache summary: %d deleted (%s), %d kept (%s)",
        deleted_count,
        format_size(deleted_size),
        kept_count,
        format_size(kept_size),
    )


def remove_legacy_sessions(dry_run: bool) -> None:
    logger.info("--- Removing legacy detection sessions file ---")

    if not LEGACY_DETECTION_FILE.exists():
        logger.info("ℹ️  Legacy detection file absent")
        return

    if dry_run:
        logger.info("[DRY RUN] Would delete %s", LEGACY_DETECTION_FILE.name)
        return

    backup(LEGACY_DETECTION_FILE)
    LEGACY_DETECTION_FILE.unlink(missing_ok=True)
    logger.info("✅ Legacy detection sessions removed")


def run_daily_reset(max_age_days: int, dry_run: bool) -> None:
    logger.info("================ MIDNIGHT RESET START (%s) ================", datetime.now())
    if dry_run:
        logger.info("🧪 DRY RUN MODE – no files will be modified")

    reset_known_visitors(dry_run)
    reset_unknown_visitors(dry_run)
    cleanup_voice_cache(max_age_days=max_age_days, dry_run=dry_run)
    remove_legacy_sessions(dry_run)

    logger.info("================ MIDNIGHT RESET COMPLETE =================")


# ---------------------------------------------------------------------------
# Cron / systemd setup helpers
# ---------------------------------------------------------------------------


def ensure_unix(message: str) -> bool:
    if platform.system() == "Windows":
        logger.error("%s is only supported on Unix-like systems", message)
        return False
    return True


def parse_time(time_str: str) -> tuple[int, int]:
    try:
        hour, minute = map(int, time_str.split(":"))
        if not (0 <= hour < 24 and 0 <= minute < 60):
            raise ValueError
        return hour, minute
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Time must be HH:MM (24h)") from exc


def install_cron(schedule_time: str, voice_only: bool, max_age_days: int) -> None:
    if not ensure_unix("Cron setup"):
        return

    hour, minute = parse_time(schedule_time)
    script_path = PROJECT_ROOT / "scripts" / "midnight_reset.py"

    cmd_parts = [sys.executable, str(script_path)]
    if voice_only:
        cmd_parts.append("--voice-only")
    if max_age_days != DEFAULT_VOICE_MAX_AGE:
        cmd_parts.extend(["--max-age-days", str(max_age_days)])

    cron_cmd = f"{minute} {hour} * * * cd {PROJECT_ROOT} && {' '.join(cmd_parts)} >> {LOG_FILE} 2>&1"

    logger.info("Installing cron job: %s", cron_cmd)

    existing = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    lines = []
    if existing.returncode == 0:
        lines = [line for line in existing.stdout.splitlines() if "midnight_reset.py" not in line]
    lines.append(cron_cmd)
    cron_text = "\n".join(lines) + "\n"
    subprocess.run(["crontab", "-"], input=cron_text, text=True, check=True)
    logger.info("✅ Cron job installed (daily at %s)", schedule_time)


def create_systemd_units(schedule_time: str, voice_only: bool, max_age_days: int) -> None:
    if not ensure_unix("systemd setup"):
        return

    hour, minute = parse_time(schedule_time)
    script_path = PROJECT_ROOT / "scripts" / "midnight_reset.py"
    unit_name = "midnight-reset"

    cmd_parts = [sys.executable, str(script_path)]
    if voice_only:
        cmd_parts.append("--voice-only")
    if max_age_days != DEFAULT_VOICE_MAX_AGE:
        cmd_parts.extend(["--max-age-days", str(max_age_days)])

    service = textwrap.dedent(
        f"""
        [Unit]
        Description=Midnight reset helper
        After=network.target

        [Service]
        Type=oneshot
        User={os.getlogin()}
        WorkingDirectory={PROJECT_ROOT}
        ExecStart={sys.executable} {' '.join(str(p) for p in cmd_parts[1:]) if len(cmd_parts) > 1 else sys.executable}
        StandardOutput=append:{LOG_FILE}
        StandardError=append:{LOG_FILE}

        [Install]
        WantedBy=multi-user.target
        """
    ).strip()

    timer = textwrap.dedent(
        f"""
        [Unit]
        Description=Daily midnight reset timer
        Requires={unit_name}.service

        [Timer]
        OnCalendar=*-*-* {hour:02d}:{minute:02d}:00
        Persistent=true

        [Install]
        WantedBy=timers.target
        """
    ).strip()

    tmp_dir = Path("/tmp")
    service_path = tmp_dir / f"{unit_name}.service"
    timer_path = tmp_dir / f"{unit_name}.timer"
    service_path.write_text(service)
    timer_path.write_text(timer)

    logger.info("Service file: %s", service_path)
    logger.info("Timer file: %s", timer_path)
    logger.info("Copy to /etc/systemd/system and enable with systemctl if desired.")


def interactive_setup(max_age_days: int) -> None:
    print("\n🛠  Midnight Reset Setup\n" + "=" * 40)
    print("1. Install cron job (recommended)")
    print("2. Generate systemd service & timer files")
    print("3. Run voice cleanup now (dry run first)")
    print("4. Exit")

    choice = input("Select option (1-4): ").strip()

    if choice == "1":
        time_str = input("Run daily at (HH:MM, 24h, default 00:00): ").strip() or "00:00"
        install_cron(time_str, voice_only=False, max_age_days=max_age_days)
    elif choice == "2":
        time_str = input("Run daily at (HH:MM, 24h, default 00:00): ").strip() or "00:00"
        create_systemd_units(time_str, voice_only=False, max_age_days=max_age_days)
    elif choice == "3":
        cleanup_voice_cache(max_age_days=max_age_days, dry_run=True)
        proceed = input("Proceed with actual cleanup? [y/N]: ").strip().lower()
        if proceed == "y":
            cleanup_voice_cache(max_age_days=max_age_days, dry_run=False)
    else:
        print("No action taken.")


# ---------------------------------------------------------------------------
# Argument parsing and entry point
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Daily maintenance helper for the Face Voice Agent",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--dry-run", action="store_true", help="Do not modify files")
    parser.add_argument("--max-age-days", type=int, default=DEFAULT_VOICE_MAX_AGE, help="Retention for voice cache")
    parser.add_argument("--voice-only", action="store_true", help="Only clean voice cache")
    parser.add_argument("--setup", action="store_true", help="Interactive scheduling/setup menu")
    parser.add_argument("--install-cron", metavar="HH:MM", help="Install cron job at given time")
    parser.add_argument("--systemd-files", metavar="HH:MM", help="Generate systemd service/timer files")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.setup:
            interactive_setup(args.max_age_days)
            return 0

        if args.install_cron:
            install_cron(args.install_cron, voice_only=args.voice_only, max_age_days=args.max_age_days)
            return 0

        if args.systemd_files:
            create_systemd_units(args.systemd_files, voice_only=args.voice_only, max_age_days=args.max_age_days)
            return 0

        if args.voice_only:
            cleanup_voice_cache(max_age_days=args.max_age_days, dry_run=args.dry_run)
        else:
            run_daily_reset(max_age_days=args.max_age_days, dry_run=args.dry_run)

        return 0
    except Exception as exc:  # pragma: no cover - best effort logging
        logger.exception("Unexpected error: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())

