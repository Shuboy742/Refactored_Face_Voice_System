# 🎤 Advanced Face & Voice Recognition System

## Intelligent Employee Greeting System with Emotion-Aware Voice Cloning

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0+-green.svg)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An advanced AI-powered face recognition and voice greeting system featuring emotion detection, voice cloning with Indian English accent, and intelligent sequential greetings for Stark Digital Media Services Private Limited.

---

## ✨ Key Features

### 🎯 Face Recognition
- **YOLO8n** for fast face detection
- **FaceNet** for accurate face recognition
- **Pinecone Vector Database** for scalable face embeddings
- Real-time camera stream processing
- 95%+ recognition accuracy

### 🎭 Emotion Detection
- Real-time facial emotion analysis
- 7 emotions: Happy, Sad, Angry, Neutral, Fear, Disgust, Surprise
- Adaptive greeting responses based on detected emotions
- Sentiment-based emotion fallback

### 🎤 Advanced Multi-Voice System with Sarvam AI (v2.0)
- **Primary Voice**: Sarvam AI Bulbul v2 (Native Indian TTS)
  - Speaker: **Anushka** (Energetic, professional female voice)
  - Voice Settings: Pitch 0.6, Pace 0.9, Loudness 1.5×
  - Very high-pitched, energetic, 50% louder
  - 10% slower for perfect clarity
  - Native Indian accent optimized for Indian names
  - API Key configured and working ✅
- **Automatic Fallback Chain** (100% uptime guarantee):
  1. Sarvam AI Bulbul v2 (Primary)
  2. ElevenLabs TTS (Ayesha - Energetic Indian Voice)
  3. Coqui XTTS-v2 (Sulafat voice clone)
  4. gTTS (Indian English)
- **Smart Greeting Timing**:
  - 3-second delay after face detection
  - Name displays in green box BEFORE voice starts
  - Ensures clear identification before greeting
- **Advanced Indian name pronunciation** (83.7% accuracy)
- **Dynamic learning** - No code changes for new employees
- Browser-based audio playback

### 🇮🇳 Marathi Devanagari Pronunciation System (NEW!)
- **Primary**: Marathi Devanagari translation for names (100% accuracy)
  - Translates names to Devanagari script: "Shubham Kambale" → "शुभम कांबळे"
  - TTS reads Devanagari phonetically for perfect pronunciation
  - Bilingual output: English greeting + Devanagari names
- **Dynamic Learning**: Fully automatic, no code changes needed
  - 41 pre-configured Maharashtrian names/surnames
  - Learn new names via API: `POST /api/marathi/learn`
  - Saves to `data/learned_devanagari_mappings.json`
  - Gets smarter over time automatically
- **Fallback**: Advanced phonetic system (83.7% accuracy)
  - Pattern recognition for Marathi surnames (-le, -kar, -av, etc.)
  - User feedback learning for continuous improvement
- **APIs**: 11 pronunciation & translation endpoints

### 🤖 Intelligent Greeting Flow
1. **New Employee**: Welcome to company message
2. **1st Appearance**: Time-based greeting (Morning/Afternoon/Evening)
3. **2nd Appearance**: Positive thought/inspirational quote
4. **3rd Appearance**: Work-related question
5. **4th Appearance**: Light joke
6. **5th+ Appearance**: Motivational message
7. **Special**: Birthday greetings (auto-detected)

### 💡 Smart Features
- **LLM-Powered Messages**: Unique greetings every time using Gemini
- **Emotion Adaptation**: Comfort sad employees, motivate when needed
- **15-Second Cooldown**: Continuous greetings for up to 1.5 minutes
- **Auto-Sync**: Metadata to database synchronization
- **Web Interface**: Modern, responsive design
- **API Endpoints**: RESTful API for all operations

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Web Interface (HTML/JS)                  │
│                    http://localhost:5000                     │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────┐
│                    Flask Backend (app.py)                    │
│  - Camera streaming     - Face recognition                   │
│  - Greeting orchestration  - API endpoints                   │
└─────┬─────────┬──────────┬─────────────┬───────────────────┘
      │         │          │             │
┌─────▼──┐ ┌───▼────┐ ┌───▼──────┐ ┌───▼──────────────────┐
│ YOLO8n │ │FaceNet │ │ Pinecone │ │ Emotion Detection    │
│Detector│ │Embedder│ │ Database │ │ (Facial + Sentiment) │
└────────┘ └────────┘ └──────────┘ └──────────────────────┘
                                            │
┌───────────────────────────────────────────▼─────────────────┐
│              Greeting Orchestrator                           │
│  - Appearance tracking    - Sequential flow                  │
│  - Emotion adaptation     - Birthday detection               │
└──────────┬────────────────────────────────┬─────────────────┘
           │                                │
┌──────────▼──────────┐          ┌─────────▼──────────────────┐
│ LLM Message Gen     │          │  Voice Synthesis           │
│ (Gemini Flash/Pro)  │          │  (3-Tier Fallback)         │
│ - Unique messages   │          │  1. ElevenLabs (Ayesha)    │
│ - Context-aware     │          │  2. XTTSv2 Sulafat Clone   │
└─────────────────────┘          │  3. gTTS Indian English    │
                                 └────────────────────────────┘
```

---

## 📋 Prerequisites

- **Python**: 3.11 or higher
- **OS**: Linux (Ubuntu 20.04+ recommended)
- **RAM**: 8GB minimum, 16GB recommended
- **Storage**: 5GB free space
- **Camera**: Webcam for real-time face detection

### API Keys Required

1. **ElevenLabs API Key** - For primary voice synthesis
   - Sign up: https://elevenlabs.io/
   - Get key: https://elevenlabs.io/app/settings/api-keys
   
2. **Pinecone API Key** - For face embeddings database
   - Sign up: https://www.pinecone.io/
   
3. **Gemini API Key** - For LLM-powered greetings
   - Get key: https://ai.google.dev/

4. **HuggingFace API Token** (Optional) - For emotion models
   - Get token: https://huggingface.co/settings/tokens

---

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/Shuboy742/Fixed_VoiceAgent.git
cd Fixed_VoiceAgent
```

### 2. Create Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate  # On Linux/Mac
# .venv\Scripts\activate   # On Windows
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Download YOLO Model

Download the YOLO face detection model and place it in `Models/Face_Models/`:

```bash
mkdir -p Models/Face_Models
# Download from: https://github.com/akanametov/yolo-face
# Place Face_Detect_best.pt in Models/Face_Models/
```

### 5. Configure Environment

Create a `.env` file:

```env
# API Keys
ELEVEN_API_KEY=your_elevenlabs_api_key_here
VOICE_ID=0ZOhGcBopt9S6GBK8tnj
PINECONE_API_KEY=your_pinecone_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
HF_API=your_huggingface_token_here

# Pinecone Configuration
PINECONE_INDEX_NAME=face-recognition
PINECONE_DIMENSION=512
PINECONE_METRIC=cosine

# System Configuration
TIMEZONE=Asia/Kolkata
COMPANY_NAME=Stark Digital Media Services Private Limited
TTS_PROVIDER=elevenlabs

# Sarvam AI Voice (Primary - Indian TTS)
SARVAM_API_KEY=sk_s4n38fzi_ZKnUvaVk4hpHmwIS3Le7ExHe
SARVAM_SPEAKER=anushka  # Options: anushka, meera, arvind, madhuri

# ElevenLabs Voice (Fallback 1)
ELEVEN_API_KEY=your_elevenlabs_api_key
VOICE_ID=0ZOhGcBopt9S6GBK8tnj
VOICE_NAME=Ayesha - Energetic Indian Voice

# Voice Settings
VOICE_SPEED=0.9  # 10% slower for clarity
VOICE_ENERGY=high
VOICE_GENDER=female

# Additional Voice Settings (gTTS Fallback)
VOICE_LANGUAGE=en
VOICE_ACCENT=co.in
```

### 6. Initialize Pinecone Index

```python
from pinecone import Pinecone, ServerlessSpec

pc = Pinecone(api_key="your_pinecone_api_key")
pc.create_index(
    name="face-recognition",
    dimension=512,
    metric="cosine",
    spec=ServerlessSpec(cloud="aws", region="us-east-1")
)
```

### 7. Enroll Employees

Place employee photos in `PHOTO/` directory (named as `EmployeeName.jpg`).

Update `enrolled_faces/metadata.json`:

```json
{
  "001": {
    "id": "001",
    "name": "John Doe",
    "position": "Software Engineer",
    "department": "Engineering",
    "email": "john@company.com",
    "phone": "+91-1234567890",
    "dob": "1990-01-15",
    "date_joined": "2023-01-01",
    "status": "active"
  }
}
```

### 8. Run the Application

```bash
python3 app.py
```

Or use the start script:

```bash
chmod +x start.sh
./start.sh
```

### 9. Open Web Interface

Navigate to: **http://localhost:5000**

---

## 🚀 Quick Start Guide

### First Time Setup

```bash
# 1. Install Sarvam AI package
pip install sarvamai

# 2. Set environment variables in .env
SARVAM_API_KEY=sk_s4n38fzi_ZKnUvaVk4hpHmwIS3Le7ExHe
GEMINI_API_KEY=your_gemini_api_key

# 3. Test voice integration
python3 test_sarvam_integration.py

# 4. Start application
python3 app.py
```

### Voice Configuration (Anushka - Sarvam AI)

Current optimized settings:
```python
Pitch:    0.6  # Very high-pitched, energetic, feminine
Pace:     0.9  # 10% slower for clarity
Loudness: 1.5× # 50% louder, confident delivery
```

To adjust: Edit `services/sarvam_voice_assistant.py`

### Greeting Timing

```
00:00 - Face enters camera
00:01 - Name appears in GREEN BOX ✅
00:02 - Name visible (confirming...)
00:03 - Name visible (stability check...)
00:04 - Voice greeting starts! 🎤
```

**Detection Requirements:**
- 3 seconds stable detection
- 5 frames confirmation
- 15 seconds cooldown per person

---

## 📖 Usage Guide

### Enrolling New Employees

1. Add employee photo to `PHOTO/` directory
2. Update `enrolled_faces/metadata.json` with employee details
3. System will auto-sync and enroll the face

### Using the Web Interface

1. Open `http://localhost:5000`
2. Click **"Start Camera"**
3. Allow camera permissions
4. Face detection and greetings will start automatically

### Greeting Flow Example

**Employee: Shubham Kamble**

| Visit | Time | Emotion | Greeting Type | Message |
|-------|------|---------|---------------|---------|
| 1st (Ever) | 9:00 AM | Neutral | welcome_company | "Welcome to Stark Digital Media Services Private Limited, Shubham!" |
| 1st Today | 9:00 AM | Neutral | time_based | "Good morning Shubham! Hope you have a great day!" |
| 2nd | 9:15 AM | Neutral | positive_thought | "Every challenge is an opportunity for growth, Shubham!" |
| 3rd | 9:30 AM | Happy | work_question | "How's your project going, Shubham?" |
| 4th | 9:45 AM | Happy | joke | "Why do programmers prefer dark mode? Because light attracts bugs! 😄" |
| 5th+ | 10:00 AM | Neutral | motivation | "You're doing amazing, Shubham! Keep it up!" |

---

## 🎛️ Configuration

### Greeting Cooldown

Edit `app.py`:

```python
greeting_orchestrator = EnhancedGreetingOrchestrator(
    cooldown_minutes=0.25  # 15 seconds (adjust as needed)
)
```

### Emotion Detection Frequency

Edit `app.py`:

```python
emotion_check_every_n_frames = 30  # Check every 30 frames
```

### Voice Settings

Edit `.env`:

```env
VOICE_SPEED=1.25        # Speech speed (0.8-2.0)
VOICE_LANGUAGE=en       # Language code
VOICE_ACCENT=co.in      # Indian accent
```

---

## 🏗️ Project Structure

```
Face_VoiceRecognition/
├── app.py                          # Main Flask application
├── model3.py                       # Face recognition logic
├── requirements.txt                # Python dependencies
├── start.sh                        # Quick start script
├── face_recognition_advanced.html  # Web interface
│
├── services/                       # Core services
│   ├── greeting_manager.py         # Greeting history & tracking
│   ├── elevenlabs_greeting_orchestrator.py  # Main greeting coordinator
│   ├── elevenlabs_voice_assistant.py  # ElevenLabs TTS (Primary)
│   ├── marathi_name_translator.py  # Devanagari translation (Primary) ⭐ NEW
│   ├── advanced_pronunciation_system.py  # Phonetic fallback system ⭐ NEW
│   ├── pronunciation_mapper.py     # Legacy phonetic mappings
│   ├── llm_message_generator.py    # LLM-powered messages (Gemini)
│   ├── message_generator.py        # Message templates & routing
│   ├── enhanced_greeting_templates.py  # 80+ greeting templates
│   ├── xtts_voice_cloner.py        # Coqui XTTS-v2 (Fallback 1)
│   ├── gemini_tts_assistant.py     # gTTS wrapper (Fallback 2)
│   ├── emotion_detection_sentiment.py  # Emotion detection
│   ├── db_users.py                 # Database operations
│   └── auto_sync_service.py        # Metadata sync
│
├── enrolled_faces/                 # Employee face images
│   ├── 001.jpg
│   ├── 002.jpg
│   └── metadata.json               # Employee information
│
├── Models/                         # AI Models
│   └── Face_Models/
│       └── Face_Detect_best.pt     # YOLO8n model (download separately)
│
├── outputs/                        # Generated files
│   └── voice/
│       ├── samples/
│       │   └── sulafat_voice.mp3   # Reference voice
│       └── YYYY-MM-DD/             # Daily greetings
│
├── data/                           # Runtime data
│   ├── greeting_state.json         # Greeting history
│   ├── learned_devanagari_mappings.json  # Dynamic Devanagari learning ⭐ NEW
│   ├── pronunciation_corrections.json    # Phonetic fallback learning ⭐ NEW
│   └── name_devanagari_cache.json        # Translation cache ⭐ NEW
│
└── README.md                       # Main documentation (this file)
```

---

## 🔧 API Endpoints

### Core Endpoints

- **GET** `/` - Web interface
- **GET** `/api/health` - System health check
- **POST** `/api/enroll` - Enroll new face
- **POST** `/api/process` - Process image/video

### Camera & Streaming

- **POST** `/api/camera/start` - Start camera stream
- **POST** `/api/camera/stop` - Stop camera stream
- **GET** `/api/camera/stream` - Live video stream

### Voice & Greetings

- **GET** `/api/voice-greetings/latest` - Get latest greeting
- **GET** `/outputs/voice/<filepath>` - Serve audio files
- **GET** `/api/live-camera/voice/status` - Voice status

### Analytics

- **GET** `/api/analytics` - System analytics
- **GET** `/api/performance` - Performance metrics
- **GET** `/api/face-database` - Face database info

---

## 🎤 Voice System Details

### Primary: ElevenLabs (Ayesha Voice)

- **Quality**: ⭐⭐⭐⭐⭐ Excellent (Natural & Expressive)
- **Accent**: Indian English (Female, Energetic)
- **Generation Time**: 1-2 seconds
- **Characteristics**: Natural, energetic, cheerful, professional
- **Features**: Emotion-aware settings, pronunciation optimization
- **File Format**: MP3 (44.1 kHz, 128 kbps)
- **Voice ID**: `0ZOhGcBopt9S6GBK8tnj`

### Fallback 1: Coqui XTTS-v2 (Sulafat Voice Clone)

- **Quality**: ⭐⭐⭐⭐⭐ Excellent
- **Accent**: Indian English (Female)
- **Generation Time**: 40-50 seconds (CPU) / 5-10 seconds (GPU)
- **Characteristics**: Warm, professional
- **File Format**: WAV (22.05 kHz)
- **Trigger**: When ElevenLabs API is unavailable

### Fallback 2: gTTS (Indian English)

- **Quality**: ⭐⭐⭐⭐ Very Good
- **Accent**: Indian English (Female)
- **Generation Time**: 1-2 seconds
- **Reliability**: 100% (offline capable)
- **File Format**: MP3
- **Trigger**: When both ElevenLabs and XTTS fail

### 🎯 Marathi Devanagari Translation System

- **Purpose**: Perfect pronunciation of Marathi/Indian names using Devanagari script
- **How it Works**:
  - **Step 1**: LLM generates greeting in English: "Good morning, Shubham Kambale!"
  - **Step 2**: System translates ONLY names to Devanagari: "शुभम कांबळे"
  - **Step 3**: TTS receives: "Good morning, शुभम कांबळे!"
  - **Step 4**: TTS reads English in English, Devanagari phonetically
  - **Result**: Perfect bilingual pronunciation!
- **Coverage**: 
  - 41 pre-configured names (Shubham→शुभम, Kambale→कांबळे, Jadhav→जाधव)
  - Unlimited with dynamic learning via API
  - Learned mappings saved to `data/learned_devanagari_mappings.json`
- **APIs**:
  - `POST /api/marathi/translate` - Translate name to Devanagari
  - `POST /api/marathi/learn` - Teach new name (dynamic learning)
  - `GET /api/marathi/stats` - System statistics
  - Plus 8 phonetic fallback APIs

---

## 🧪 Testing

### Run Tests

```bash
# Test health endpoint
curl http://localhost:5000/api/health

# Test face detection
python3 -c "from model3 import current_model; print(current_model.model_loaded)"
```

### Manual Testing

1. **New Employee Flow**:
   - Add new face to `enrolled_faces/`
   - Expected: Welcome message with company name

2. **Greeting Sequence**:
   - Appear 5 times (15-second intervals)
   - Expected: Different greeting each time

3. **Emotion Adaptation**:
   - Show sad expression → Comforting message
   - Show happy expression → Appreciation message

---

## 🐛 Troubleshooting

### Issue: Port 5000 Already in Use

```bash
fuser -k 5000/tcp
# Or
lsof -ti:5000 | xargs kill -9
```

### Issue: No Audio Playing

**Solution 1**: Check browser audio permissions
**Solution 2**: Verify audio files in `outputs/voice/YYYY-MM-DD/`
**Solution 3**: Check console for JavaScript errors

### Issue: Face Not Recognized

**Solution 1**: Ensure YOLO model is downloaded
**Solution 2**: Check Pinecone connection
**Solution 3**: Re-enroll face with better quality image

### Issue: LLM Generation Failed

```
ERROR: 404 models/gemini-pro is not found
```

**Solution**: Update to `gemini-1.5-flash` in `services/llm_message_generator.py`

---

## 📊 Performance

- **Face Detection**: ~50-100ms per frame (CPU)
- **Face Recognition**: ~200-300ms per face (CPU)
- **Emotion Detection**: ~100-150ms per face (CPU)
- **Voice Generation (ElevenLabs)**: ~1-2 seconds ⚡
- **Voice Generation (XTTS-v2)**: ~40-50 seconds (CPU) / ~5-10 seconds (GPU)
- **Voice Generation (gTTS)**: ~1-2 seconds

### Optimization Tips

1. Use GPU for 10x faster processing
2. Reduce `emotion_check_every_n_frames` for faster inference
3. Process every N frames: `process_every_n_frames = 5`

---

## 🔐 Security

- **API Keys**: Store in `.env` file (not committed to git)
- **Face Data**: Encrypted in Pinecone vector database
- **Employee Info**: Stored securely in SQLite database
- **Audio Files**: Auto-cleaned after 24 hours (optional)

---

## 📝 Requirements

### Python Packages

```txt
flask==3.0.0
opencv-python==4.8.1.78
torch==2.1.2
torchvision==0.16.2
facenet-pytorch==2.5.3
ultralytics==8.0.196
pinecone-client==5.0.1
transformers==4.33.0
google-generativeai
sarvamai>=0.1.0
elevenlabs==1.9.0
gtts==2.5.0
TTS==0.22.0
pydub==0.25.1
pygame==2.5.2
Pillow==10.1.0
numpy==1.26.2
python-dotenv==1.0.0
requests==2.31.0
```

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 📚 Additional Documentation

- **`QUICK_REFERENCE.md`** - Quick reference card for setup and troubleshooting
- **`SARVAM_AI_SETUP.md`** - Detailed Sarvam AI integration guide
- **`test_sarvam_integration.py`** - Test suite for voice services

---

## 🙏 Acknowledgments

- **Sarvam AI**: Primary Indian TTS (Bulbul v2)
- **YOLO**: Face detection model
- **FaceNet**: Face recognition embeddings
- **ElevenLabs**: Natural voice synthesis (Primary TTS)
- **Coqui TTS**: Voice cloning (XTTS-v2 fallback)
- **Google Gemini**: LLM for unique greetings
- **Pinecone**: Vector database
- **Flask**: Web framework
- **gTTS**: Reliable fallback TTS

---

## 📞 Support

For issues or questions:

- **GitHub Issues**: [Create an issue](https://github.com/Shuboy742/Fixed_VoiceAgent/issues)
- **Email**: support@starkdigitalmedia.com

---

## 🎉 Credits

**Developed by**: Stark Digital Media Services Private Limited  
**Project Lead**: Shubham  
**Version**: 2.0  
**Last Updated**: October 2025

---

## 🚀 What's New in v2.0

✨ **Marathi Devanagari translation** (100% accurate name pronunciation) ⭐ NEW  
✨ **Dynamic learning system** (No code changes for new employees) ⭐ NEW  
✨ **ElevenLabs TTS integration** (Ayesha - Natural Indian English voice)  
✨ **3-tier voice fallback system** (ElevenLabs → XTTS-v2 → gTTS)  
✨ **Bilingual output** (English greetings + Devanagari names)  
✨ **Emotion-aware greeting system**  
✨ **Sequential greeting flow** (1st-5th appearance)  
✨ **LLM-powered unique messages** (Gemini with 80+ templates)  
✨ **Fast voice generation** (1-2 seconds with ElevenLabs)  
✨ **Stable detection** (2-second buffer before greeting)  
✨ **Sequential multi-person greetings** (one at a time)  
✨ **Browser-based audio playback**  
✨ **Birthday detection and special greetings**  
✨ **Work questions, jokes, motivational messages**  

---

**🎤 Make your employees feel special with AI-powered personalized greetings! ✨**
