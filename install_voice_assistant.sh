#!/bin/bash
# Installation script for Voice Assistant dependencies

echo "╔════════════════════════════════════════════════════════════╗"
echo "║   🎤 Voice Assistant - Installation Script                ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "⚠️  Virtual environment not found!"
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source .venv/bin/activate

# Upgrade pip
echo "📦 Upgrading pip..."
pip install --upgrade pip

# Install system dependencies (if on Linux)
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo ""
    echo "🐧 Linux detected - Installing system dependencies..."
    echo "You may need to enter your password for sudo commands:"
    echo ""
    
    sudo apt-get update
    sudo apt-get install -y python3-pygame ffmpeg libsndfile1 portaudio19-dev python3-dev build-essential
    
    # Start PulseAudio if not running
    if ! pgrep -x "pulseaudio" > /dev/null; then
        echo "🔊 Starting PulseAudio..."
        pulseaudio --start
    fi
fi

# Install Python dependencies
echo ""
echo "📦 Installing voice assistant dependencies..."
echo ""

pip install google-generativeai==0.3.2
pip install TTS==0.22.0
pip install gTTS==2.5.0
pip install pygame==2.5.2
pip install pydub==0.25.1
pip install SpeechRecognition==3.10.1

echo ""
echo "✅ Installation complete!"
echo ""

# Create data directory
echo "📁 Creating data directory..."
mkdir -p data

# Test installation
echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║   🧪 Running Tests                                         ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

python test_voice_assistant.py

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║   ✨ Setup Complete!                                       ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "Next steps:"
echo "  1. Set environment variables (if not already set):"
echo "     export PINECONE_API_KEY='your-key'"
echo "     export GEMINI_API_KEY='your-key'  # Optional"
echo ""
echo "  2. Start the application:"
echo "     python app.py"
echo ""
echo "  3. Open browser and test:"
echo "     http://localhost:5000"
echo ""
echo "📚 Read the guides:"
echo "   - VOICE_ASSISTANT_QUICK_START.txt"
echo "   - VOICE_ASSISTANT_README.md"
echo "   - SETUP_VOICE_ASSISTANT.md"
echo ""

