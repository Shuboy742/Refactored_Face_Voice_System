#!/bin/bash
# Quick Start Script - Face Recognition with Smart Voice Greetings

cd /home/stark/Desktop/Face_VoiceRecognition

echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║  🎤 Face Recognition + Smart Voice Greetings - Starting...          ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""

# Activate virtual environment
if [ -d ".venv" ]; then
    source .venv/bin/activate
    echo "✅ Virtual environment activated"
else
    echo "❌ Virtual environment not found!"
    echo "   Run: ./setup_and_run.sh first"
    exit 1
fi

echo ""
echo "🚀 Starting Face Recognition System with Enhanced Voice Greetings..."
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "✨ FEATURES:"
echo "   • AI-Powered Unique Greetings (never repeats!)"
echo "   • Indian English Female Voice"
echo "   • Birthday Detection & Special Wishes"
echo "   • Motivational Messages & Jokes"
echo "   • Smart 60-minute Cooldown"
echo ""
echo "🌐 ACCESS:"
echo "   Main Interface: http://localhost:5000"
echo "   Network Access: http://192.168.0.106:5000"
echo ""
echo "📊 STATS:"
echo "   Enrolled Employees: 4 (Shubham, Yash, Kunal, Prabhuraj)"
echo "   Voice Engine: gTTS Indian English (optimized)"
echo "   Mode: CPU (no GPU detected)"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Start the application
python3 app.py

