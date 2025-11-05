#!/usr/bin/env python3
"""
Voice Cache Cleanup Script
Automatically deletes voice cache files older than 7 days
"""

import os
import sys
import time
import logging
from datetime import datetime, timedelta
from pathlib import Path

# Setup logging
log_file = Path(__file__).parent.parent / "logs" / "voice_cache_cleanup.log"
log_file.parent.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Configuration
VOICE_CACHE_DIR = Path(__file__).parent.parent / "outputs" / "voice"
MAX_AGE_DAYS = 3
DRY_RUN = False  # Set to True to see what would be deleted without actually deleting


def get_file_age_days(file_path):
    """Get age of file in days"""
    file_time = os.path.getmtime(file_path)
    age = time.time() - file_time
    return age / (24 * 3600)  # Convert seconds to days


def format_size(size_bytes):
    """Format bytes to human readable size"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"


def cleanup_old_voice_files(max_age_days=7, dry_run=False):
    """
    Delete voice cache files older than specified days
    
    Args:
        max_age_days: Maximum age in days before file is deleted
        dry_run: If True, only show what would be deleted without actually deleting
    """
    if not VOICE_CACHE_DIR.exists():
        logger.warning(f"Voice cache directory not found: {VOICE_CACHE_DIR}")
        return
    
    logger.info("=" * 70)
    logger.info("🧹 VOICE CACHE CLEANUP STARTED")
    logger.info("=" * 70)
    logger.info(f"Directory: {VOICE_CACHE_DIR}")
    logger.info(f"Max age: {max_age_days} days")
    logger.info(f"Mode: {'DRY RUN (no files will be deleted)' if dry_run else 'LIVE'}")
    logger.info("-" * 70)
    
    deleted_count = 0
    deleted_size = 0
    kept_count = 0
    kept_size = 0
    error_count = 0
    
    # Find all voice files (SAFE: only cache/speech/test prefixed files)
    SAFE_PREFIXES = ("cache_", "speech_", "test_")
    for file_path in VOICE_CACHE_DIR.rglob("*.mp3"):
        try:
            base = file_path.name
            if not base.startswith(SAFE_PREFIXES):
                # Keep non-cache greeting files; we never delete employee greets here
                kept_count += 1
                kept_size += file_path.stat().st_size
                continue
            file_age = get_file_age_days(file_path)
            file_size = file_path.stat().st_size
            
            if file_age > max_age_days:
                # File is too old, delete it
                if dry_run:
                    logger.info(f"[DRY RUN] Would delete: {file_path.relative_to(VOICE_CACHE_DIR)} (age: {file_age:.1f} days, size: {format_size(file_size)})")
                else:
                    file_path.unlink()
                    logger.info(f"✅ Deleted: {file_path.relative_to(VOICE_CACHE_DIR)} (age: {file_age:.1f} days, size: {format_size(file_size)})")
                
                deleted_count += 1
                deleted_size += file_size
            else:
                # File is recent, keep it
                logger.debug(f"⏸️  Kept: {file_path.relative_to(VOICE_CACHE_DIR)} (age: {file_age:.1f} days)")
                kept_count += 1
                kept_size += file_size
                
        except Exception as e:
            logger.error(f"❌ Error processing {file_path}: {e}")
            error_count += 1
    
    # Clean up empty directories
    if not dry_run:
        for dir_path in sorted(VOICE_CACHE_DIR.rglob("*"), reverse=True):
            if dir_path.is_dir() and not any(dir_path.iterdir()):
                try:
                    dir_path.rmdir()
                    logger.info(f"🗑️  Removed empty directory: {dir_path.relative_to(VOICE_CACHE_DIR)}")
                except Exception as e:
                    logger.error(f"❌ Could not remove directory {dir_path}: {e}")
    
    # Summary
    logger.info("-" * 70)
    logger.info("📊 CLEANUP SUMMARY")
    logger.info("-" * 70)
    logger.info(f"Files deleted: {deleted_count} ({format_size(deleted_size)})")
    logger.info(f"Files kept: {kept_count} ({format_size(kept_size)})")
    logger.info(f"Errors: {error_count}")
    logger.info(f"Space freed: {format_size(deleted_size)}")
    logger.info("=" * 70)
    logger.info("✅ VOICE CACHE CLEANUP COMPLETED")
    logger.info("=" * 70)
    
    return {
        'deleted_count': deleted_count,
        'deleted_size': deleted_size,
        'kept_count': kept_count,
        'kept_size': kept_size,
        'error_count': error_count
    }


if __name__ == "__main__":
    try:
        # Parse command line arguments
        dry_run = "--dry-run" in sys.argv or DRY_RUN
        
        if "--help" in sys.argv:
            print("Voice Cache Cleanup Script")
            print()
            print("Usage:")
            print("  python cleanup_voice_cache.py [options]")
            print()
            print("Options:")
            print("  --dry-run    Show what would be deleted without actually deleting")
            print("  --help       Show this help message")
            print()
            print(f"Configuration:")
            print(f"  Cache directory: {VOICE_CACHE_DIR}")
            print(f"  Max age: {MAX_AGE_DAYS} days")
            sys.exit(0)
        
        # Run cleanup
        result = cleanup_old_voice_files(max_age_days=MAX_AGE_DAYS, dry_run=dry_run)
        
        # Exit with appropriate code
        sys.exit(0 if result['error_count'] == 0 else 1)
        
    except KeyboardInterrupt:
        logger.info("\n⚠️  Cleanup interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}", exc_info=True)
        sys.exit(1)

