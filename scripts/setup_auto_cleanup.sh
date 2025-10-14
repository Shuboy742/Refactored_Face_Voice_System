#!/bin/bash
# Setup automatic voice cache cleanup
# This script configures the system to automatically clean voice cache daily

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
CLEANUP_SCRIPT="$SCRIPT_DIR/cleanup_voice_cache.py"

echo "╔════════════════════════════════════════════════════════════════════════════╗"
echo "║                                                                            ║"
echo "║           🧹 VOICE CACHE AUTO-CLEANUP SETUP 🧹                            ║"
echo "║                                                                            ║"
echo "╚════════════════════════════════════════════════════════════════════════════╝"
echo ""

# Check if cleanup script exists
if [ ! -f "$CLEANUP_SCRIPT" ]; then
    echo "❌ Error: Cleanup script not found at $CLEANUP_SCRIPT"
    exit 1
fi

echo "📋 SETUP OPTIONS:"
echo "════════════════════════════════════════════════════════════════════════════"
echo ""
echo "1. Cron Job (Recommended - Simpler)"
echo "   - Runs daily at 2:00 AM"
echo "   - Easy to setup and manage"
echo ""
echo "2. Systemd Timer (Advanced)"
echo "   - More control and logging"
echo "   - Requires sudo/root access"
echo ""
echo "3. Manual Cleanup (Test Now)"
echo "   - Run cleanup once manually"
echo ""
echo "════════════════════════════════════════════════════════════════════════════"
echo ""
read -p "Select option (1/2/3): " choice

case $choice in
    1)
        echo ""
        echo "🔧 SETTING UP CRON JOB..."
        echo "────────────────────────────────────────────────────────────────────────"
        
        # Create cron job entry
        CRON_CMD="0 2 * * * cd $PROJECT_DIR && /usr/bin/python3 $CLEANUP_SCRIPT >> $PROJECT_DIR/logs/voice_cache_cleanup.log 2>&1"
        
        # Check if cron job already exists
        if crontab -l 2>/dev/null | grep -q "cleanup_voice_cache.py"; then
            echo "⚠️  Cron job already exists. Updating..."
            (crontab -l 2>/dev/null | grep -v "cleanup_voice_cache.py"; echo "$CRON_CMD") | crontab -
        else
            echo "➕ Adding new cron job..."
            (crontab -l 2>/dev/null; echo "$CRON_CMD") | crontab -
        fi
        
        echo ""
        echo "✅ Cron job configured!"
        echo ""
        echo "📋 Current cron jobs:"
        crontab -l | grep "cleanup_voice_cache.py"
        echo ""
        echo "📝 Schedule: Daily at 2:00 AM"
        echo "📁 Logs: $PROJECT_DIR/logs/voice_cache_cleanup.log"
        echo ""
        ;;
    
    2)
        echo ""
        echo "🔧 CREATING SYSTEMD SERVICE & TIMER..."
        echo "────────────────────────────────────────────────────────────────────────"
        
        # Create systemd service file
        SERVICE_FILE="/tmp/voice-cache-cleanup.service"
        cat > "$SERVICE_FILE" << EOF
[Unit]
Description=Voice Cache Cleanup Service
After=network.target

[Service]
Type=oneshot
User=$USER
WorkingDirectory=$PROJECT_DIR
ExecStart=/usr/bin/python3 $CLEANUP_SCRIPT
StandardOutput=append:$PROJECT_DIR/logs/voice_cache_cleanup.log
StandardError=append:$PROJECT_DIR/logs/voice_cache_cleanup.log

[Install]
WantedBy=multi-user.target
EOF

        # Create systemd timer file
        TIMER_FILE="/tmp/voice-cache-cleanup.timer"
        cat > "$TIMER_FILE" << EOF
[Unit]
Description=Daily Voice Cache Cleanup Timer
Requires=voice-cache-cleanup.service

[Timer]
OnCalendar=daily
OnCalendar=*-*-* 02:00:00
Persistent=true

[Install]
WantedBy=timers.target
EOF

        echo ""
        echo "📄 Service file created: $SERVICE_FILE"
        echo "📄 Timer file created: $TIMER_FILE"
        echo ""
        echo "📋 To install (requires sudo):"
        echo "────────────────────────────────────────────────────────────────────────"
        echo "sudo cp $SERVICE_FILE /etc/systemd/system/"
        echo "sudo cp $TIMER_FILE /etc/systemd/system/"
        echo "sudo systemctl daemon-reload"
        echo "sudo systemctl enable voice-cache-cleanup.timer"
        echo "sudo systemctl start voice-cache-cleanup.timer"
        echo ""
        
        read -p "Install now? (requires sudo) [y/N]: " install_now
        if [[ $install_now =~ ^[Yy]$ ]]; then
            sudo cp "$SERVICE_FILE" /etc/systemd/system/
            sudo cp "$TIMER_FILE" /etc/systemd/system/
            sudo systemctl daemon-reload
            sudo systemctl enable voice-cache-cleanup.timer
            sudo systemctl start voice-cache-cleanup.timer
            
            echo ""
            echo "✅ Systemd timer installed and started!"
            echo ""
            echo "📋 Check status:"
            sudo systemctl status voice-cache-cleanup.timer
        fi
        ;;
    
    3)
        echo ""
        echo "🧹 RUNNING MANUAL CLEANUP (DRY RUN FIRST)..."
        echo "────────────────────────────────────────────────────────────────────────"
        echo ""
        
        # Run dry run first
        python3 "$CLEANUP_SCRIPT" --dry-run
        
        echo ""
        read -p "Proceed with actual cleanup? [y/N]: " proceed
        if [[ $proceed =~ ^[Yy]$ ]]; then
            echo ""
            python3 "$CLEANUP_SCRIPT"
        else
            echo "❌ Cleanup cancelled"
        fi
        ;;
    
    *)
        echo "❌ Invalid option"
        exit 1
        ;;
esac

echo ""
echo "════════════════════════════════════════════════════════════════════════════"
echo "✅ SETUP COMPLETE!"
echo "════════════════════════════════════════════════════════════════════════════"
echo ""
echo "📝 To manually run cleanup anytime:"
echo "   cd $PROJECT_DIR"
echo "   python3 scripts/cleanup_voice_cache.py"
echo ""
echo "📝 To run dry-run (see what would be deleted):"
echo "   python3 scripts/cleanup_voice_cache.py --dry-run"
echo ""
echo "📁 Logs location:"
echo "   $PROJECT_DIR/logs/voice_cache_cleanup.log"
echo ""
echo "════════════════════════════════════════════════════════════════════════════"

