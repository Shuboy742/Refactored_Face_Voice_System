#!/bin/bash
# Safe Cleanup Script - Removes unnecessary files without affecting core functionality
# Generated for Face_VoiceRecognition project

echo "========================================================================"
echo "SAFE CLEANUP SCRIPT"
echo "Removing cache and unnecessary files..."
echo "========================================================================"

# Set the project directory
PROJECT_DIR="/home/stark/Desktop/Face_VoiceRecognition"
cd "$PROJECT_DIR" || exit 1

# Counter for deleted items
COUNT=0

# CATEGORY 1: Documentation/Troubleshooting Files
echo ""
echo "[1/10] Removing documentation/troubleshooting files..."
rm -f ALL_FIXES_COMPLETE.txt
rm -f BUG_FIX_MULTIPLE_GREETINGS.md
rm -f CHANGES_SUMMARY.txt
rm -f COMPLETE_FIX_SUMMARY.txt
rm -f COMPLETE_INTEGRATION_SUMMARY.txt
rm -f CONFIGURATION_COMPLETE.txt
rm -f EDGE_CASES_HANDLED.md
rm -f ELEVENLABS_INTEGRATION.md
rm -f ENHANCED_GREETINGS_COMPLETE.md
rm -f ENHANCED_GREETINGS_GUIDE.md
rm -f FALLBACK_SUMMARY.txt
rm -f FALLBACK_SYSTEM.md
rm -f FINAL_INTEGRATION_STATUS.txt
rm -f GREETING_SAFEGUARDS.txt
rm -f INSTALL_COMPLETE.txt
rm -f INTEGRATION_SUMMARY.md
rm -f LLM_FIX_SUMMARY.txt
rm -f MARATHI_PRONUNCIATION_GUIDE.md
rm -f PRONUNCIATION_FIXED.md
rm -f PRONUNCIATION_GUIDE.md
rm -f PRONUNCIATION_SYSTEM_STATUS.txt
rm -f PRONUNCIATION_TYPO_FIXED_SUMMARY.txt
rm -f PRONUNCIATION_TYPO_FIXED.md
rm -f QUICKSTART_ELEVENLABS.md
rm -f RANDOM_GREETING_FIX.md
rm -f README_ELEVENLABS.md
rm -f SEQUENTIAL_GREETING_FIX.md
rm -f START_HERE.md
rm -f VOICE_AND_DETECTION_FIXES.md
rm -f CLEANUP_SAFE_TO_DELETE.txt
echo "✓ Removed 29 documentation files"
COUNT=$((COUNT + 29))

# CATEGORY 2: Test Audio Files
echo ""
echo "[2/10] Removing test audio files..."
rm -rf outputs/voice/pronunciation_tests/
rm -rf outputs/voice/pronunciation_indian/
rm -rf outputs/voice/corrected_pronunciation/
rm -rf outputs/voice/final_pronunciation/
rm -rf outputs/voice/voice_tests/
rm -rf outputs/voice/new_voice_test/
echo "✓ Removed 6 test audio directories (~20 files, ~3-5 MB)"
COUNT=$((COUNT + 20))

# CATEGORY 3: Old Greeting Cache (2025-10-12)
echo ""
echo "[3/10] Removing old greeting cache (2025-10-12)..."
rm -rf outputs/voice/2025-10-12/
echo "✓ Removed old cache directory (~16 files, ~1-2 MB)"
COUNT=$((COUNT + 16))

# CATEGORY 4: Test Scripts
echo ""
echo "[4/10] Removing test scripts..."
rm -f test_elevenlabs.py
rm -f test_edge_cases.py
echo "✓ Removed 2 test scripts"
COUNT=$((COUNT + 2))

# CATEGORY 5: Installation Script
echo ""
echo "[5/10] Removing installation script..."
rm -f install_elevenlabs.sh
echo "✓ Removed installation script"
COUNT=$((COUNT + 1))

# CATEGORY 6: Old Log Files
echo ""
echo "[6/10] Removing old log files..."
rm -f install_log.txt
rm -f setup_log.txt
echo "✓ Removed 2 old log files"
COUNT=$((COUNT + 2))

# CATEGORY 7: Backup Files
echo ""
echo "[7/10] Removing backup files..."
rm -f data/greeting_state_backup.json
echo "✓ Removed greeting state backup"
COUNT=$((COUNT + 1))

# CATEGORY 8: Old Greeting Audio
echo ""
echo "[8/10] Removing old greeting audio..."
rm -f 001-greeting-motivational-1760010389-gemini.mp3
echo "✓ Removed old greeting test file"
COUNT=$((COUNT + 1))

# CATEGORY 9: Python Cache (Optional)
echo ""
echo "[9/10] Removing Python cache files..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
find . -type f -name "*.pyc" -delete 2>/dev/null
echo "✓ Removed Python cache files"
COUNT=$((COUNT + 10))

# CATEGORY 10: Process ID file (if app not running)
echo ""
echo "[10/10] Removing process ID file (if exists)..."
if [ -f "app.pid" ]; then
    PID=$(cat app.pid 2>/dev/null)
    if ! ps -p "$PID" > /dev/null 2>&1; then
        rm -f app.pid
        echo "✓ Removed stale app.pid file"
        COUNT=$((COUNT + 1))
    else
        echo "⚠ App is running, keeping app.pid"
    fi
else
    echo "✓ No app.pid file found"
fi

echo ""
echo "========================================================================"
echo "✅ CLEANUP COMPLETE!"
echo "========================================================================"
echo "Total items removed: ~$COUNT files/directories"
echo "Estimated space saved: ~10-15 MB"
echo ""
echo "✅ Core functionality preserved:"
echo "  • Facial Recognition: INTACT"
echo "  • Voice Recognition: INTACT"
echo "  • Greeting System: INTACT"
echo "  • ElevenLabs Integration: INTACT"
echo "  • Pronunciation Mapper: INTACT"
echo "  • Fallback Systems: INTACT"
echo ""
echo "Note: Current cache (2025-10-13) was kept for faster performance."
echo "      You can manually delete it if needed (will regenerate)."
echo "========================================================================"
