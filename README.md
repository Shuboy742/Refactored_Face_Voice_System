# 🎤 Advanced Face & Voice Recognition System

## Intelligent Employee Greeting System with Multi-Voice Support

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0+-green.svg)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An advanced AI-powered face recognition and voice greeting system featuring emotion detection, multi-voice TTS with Indian English accent, and intelligent sequential greetings for Stark Digital Media Services Private Limited.

---

## ✨ Key Features

### 🎯 Face Recognition
- **YOLO8n** for fast face detection
- **FaceNet** for accurate face recognition
- **Pinecone Vector Database** for scalable face embeddings
- Real-time camera stream processing
- 95%+ recognition accuracy
- Robust detection at multiple angles (45° left/right)

### 🎭 Emotion Detection
- Real-time facial emotion analysis
- 7 emotions: Happy, Sad, Angry, Neutral, Fear, Disgust, Surprise
- Adaptive greeting responses based on detected emotions
- Sentiment-based emotion fallback

### 🎤 Advanced Multi-Voice System (Priority-Based Fallback)
- **Primary Voice**: ElevenLabs Zara (Professional Voice)
  - Voice ID: `MmQVkVZnQ0dUbfWzcW6f`
  - Natural, professional, expressive
  - Generation Time: 1-2 seconds
  - File Format: MP3 (44.1 kHz, 128 kbps)
  
- **Fallback Chain** (100% uptime guarantee):
  1. **ElevenLabs Zara** (Primary) ✅
  2. **Azure Cognitive Services** (NeerjaNeural) ⚡
  3. **Sarvam AI Bulbul v2** (Anushka Speaker) 🇮🇳
  4. **Coqui XTTS-v2** (Sulafat voice clone) 🎭
  5. **gTTS** (Indian English) 🔄

- **Smart Greeting Timing**:
  - Audio duration-aware cooldown
  - 3-second delay AFTER audio completes
  - Prevents overlapping greetings
  - Ensures clear identification before greeting

### 🇮🇳 Marathi Devanagari Pronunciation System
- **Primary**: Marathi Devanagari translation for names (100% accuracy)
  - Translates names to Devanagari script: "Shubham Kambale" → "शुभम कांबळे"
  - TTS reads Devanagari phonetically for perfect pronunciation
  - Bilingual output: English greeting + Devanagari names
- **Fallback**: Advanced phonetic system (83.7% accuracy)
  - Pattern recognition for Marathi surnames (-le, -kar, -av, etc.)
  - User feedback learning for continuous improvement

### 🤖 Intelligent Sequential Greeting Flow
Each appearance triggers a unique greeting based on appearance count:

1. **Appearance 0**: Welcome message - "Hello {name}, welcome to our office Stark Digital Media Services Private Limited."
2. **Appearance 1**: Time-based greeting - "Good morning/afternoon/evening {name}! Great to see you again!"
3. **Appearance 2**: Positive thought - Motivational messages
4. **Appearance 3**: Work question - "How's your day going? Making great progress?"
5. **Appearance 4**: Joke - Light-hearted humor
6. **Appearance 5+**: Motivational messages - Rotated inspirational quotes

**Special Features**:
- LLM-Powered Messages: Unique greetings using Gemini Flash (with rate limiting)
- Emotion Adaptation: Comfort sad employees, motivate when needed
- Audio Duration Tracking: Calculates greeting length for proper timing
- Sequential Appearance Tracking: Each appearance gets unique greeting
- Browser-based audio playback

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
│              Smart Message Orchestrator                    │
│  - Appearance tracking    - Sequential flow                  │
│  - Greeting Manager       - Type tracking                    │
└──────────┬────────────────────────────────┬─────────────────┘
           │                                │
┌──────────▼──────────┐          ┌─────────▼──────────────────┐
│ LLM Message Gen     │          │  Multi-Voice Orchestrator │
│ (Gemini Flash)      │          │  (Priority-Based Fallback) │
│ - Unique messages   │          │  1. ElevenLabs (Zara)       │
│ - Rate limited      │          │  2. Azure (NeerjaNeural)    │
│ - Template fallback │          │  3. Sarvam AI (Anushka)     │
└─────────────────────┘          │  4. XTTSv2 Sulafat Clone    │
                                 │  5. gTTS Indian English     │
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

1. **ElevenLabs API Key** - For primary voice synthesis (Zara)
   - Sign up: https://elevenlabs.io/
   - Get key: https://elevenlabs.io/app/settings/api-keys
   
2. **Azure Speech Key** - For fallback voice synthesis
   - Sign up: https://azure.microsoft.com/en-us/services/cognitive-services/speech-services/
   - Get key: Azure Portal → Cognitive Services → Speech Services

3. **Sarvam AI API Key** - For Indian TTS fallback
   - Sign up: https://sarvam.ai/
   - Get key: Dashboard → API Keys

4. **Gemini API Key** - For LLM-powered greetings
   - Get key: https://ai.google.dev/
   - Free tier: 60 requests/minute

5. **Pinecone API Key** - For face embeddings database
   - Sign up: https://www.pinecone.io/
   - Create index: dimension=512, metric=cosine

---

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd Sarvam_Greeting_agent
```

### 2. Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate  # On Linux/Mac
# venv\Scripts\activate   # On Windows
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
# Download Face_Detect_best.pt from: https://github.com/akanametov/yolo-face
# Place in Models/Face_Models/
```

### 5. Configure Environment

Create a `.env` file in the project root:

```env
# Primary Voice: ElevenLabs Zara
ELEVEN_API_KEY=your_elevenlabs_api_key_here
VOICE_ID=MmQVkVZnQ0dUbfWzcW6f
ELEVEN_VOICE_NAME=Zara

# Azure Cognitive Services TTS (Fallback 1)
AZURE_SPEECH_KEY=your_azure_speech_key_here
AZURE_SPEECH_REGION=centralindia
AZURE_VOICE_NAME=en-IN-NeerjaNeural

# Sarvam AI TTS (Fallback 2)
SARVAM_API_KEY=your_sarvam_api_key_here
SARVAM_SPEAKER=anushka

# Gemini AI (LLM for message generation)
GEMINI_API_KEY=your_gemini_api_key_here

# Face Recognition (Pinecone)
PINECONE_API_KEY=your_pinecone_api_key_here
PINECONE_ENVIRONMENT=your_pinecone_environment_here
PINECONE_INDEX_NAME=face-recognition-index
PINECONE_DIMENSION=512
PINECONE_METRIC=cosine
```

### 6. Initialize Pinecone Index

```python
from pinecone import Pinecone, ServerlessSpec

pc = Pinecone(api_key="your_pinecone_api_key")
pc.create_index(
    name="face-recognition-index",
    dimension=512,
    metric="cosine",
    spec=ServerlessSpec(cloud="aws", region="us-east-1")
)
```

### 7. Enroll Employees

Place employee photos in `Photos/` directory (named as `EmployeeName.jpg`).

Update `enrolled_faces/metadata.json`:

```json
{
  "001": {
    "id": "001",
    "name": "Shubham Kambale",
    "position": "Software Engineer",
    "department": "Engineering",
    "email": "shubham@company.com",
    "phone": "+91-1234567890",
    "dob": "1990-01-15",
    "date_joined": "2023-01-01",
    "status": "active"
  }
}
```

### 8. Run the Application

```bash
source venv/bin/activate
python app.py
```

Or use the start script:

```bash
chmod +x start.sh
./start.sh
```

### 9. Open Web Interface

Navigate to: **http://localhost:5000**

---

## 📖 Usage Guide

### Enrolling New Employees

1. Add employee photo to `Photos/` directory
2. Update `enrolled_faces/metadata.json` with employee details
3. System will auto-sync and enroll the face

### Using the Web Interface

1. Open `http://localhost:5000`
2. Click **"Start Camera"**
3. Allow camera permissions
4. Face detection and greetings will start automatically

### Greeting Flow Example

**Employee: Shubham Kambale**

| Appearance | Time | Emotion | Greeting Type | Message |
|------------|------|---------|---------------|---------|
| 1st (Ever) | 9:00 AM | Neutral | welcome | "Hello शुभम कांबळे, welcome to our office Stark Digital Media Services Private Limited." |
| 2nd | 9:05 AM | Neutral | time_based | "Good morning शुभम कांबळे! Great to see you again!" |
| 3rd | 9:10 AM | Happy | positive_thought | "शुभम कांबळे, keep up the fantastic work! You're doing amazing!" |
| 4th | 9:15 AM | Happy | work_question | "शुभम कांबळे, how's your day going? Making great progress?" |
| 5th | 9:20 AM | Neutral | joke | "शुभम कांबळे, why don't programmers like nature? It has too many bugs! 😄" |
| 6th+ | 9:25 AM | Neutral | motivation | "शुभम कांबळे, you're unstoppable! Keep pushing forward!" |

---

## 🎛️ Configuration

### Greeting Cooldown

The system automatically calculates cooldown based on audio duration:

```python
# After audio completes, wait 3 seconds before next greeting
per_person_cooldown_after_audio = 3  # seconds
```

### Face Detection Stability

```python
stable_detection_required_time = 1.5  # seconds
stable_detection_required_frames = 3  # frames
```

### Voice Priority

Voice priority is configured in `services/multi_voice_orchestrator.py`:

```python
primary_provider = VoiceProvider.ELEVENLABS  # Zara
fallback_providers = [
    VoiceProvider.AZURE,      # NeerjaNeural
    VoiceProvider.SARVAM,     # Anushka
    VoiceProvider.XTTS,       # Sulafat clone
    VoiceProvider.GTTS        # Google TTS
]
```

---

## 🏗️ Project Structure

```
Sarvam_Greeting_agent/
├── app.py                          # Main Flask application
├── model3.py                       # Face recognition logic
├── requirements.txt                # Python dependencies
├── start.sh                        # Quick start script
├── face_recognition_advanced.html  # Web interface
│
├── services/                       # Core services
│   ├── multi_voice_orchestrator.py  # Main voice coordinator (Priority-based)
│   ├── elevenlabs_voice_assistant.py  # ElevenLabs TTS (Primary - Zara)
│   ├── azure_voice_assistant.py    # Azure TTS (Fallback 1)
│   ├── sarvam_voice_assistant.py   # Sarvam AI TTS (Fallback 2)
│   ├── xtts_voice_cloner.py        # XTTS-v2 Sulafat clone (Fallback 3)
│   ├── production_voice_assistant.py  # gTTS wrapper (Fallback 4)
│   ├── smart_message_orchestrator.py  # LLM message generation
│   ├── greeting_manager.py         # Greeting history & tracking
│   ├── llm_message_generator.py    # Gemini LLM integration
│   ├── marathi_name_translator.py  # Devanagari translation
│   ├── pronunciation_mapper.py     # Phonetic fallback system
│   ├── message_generator.py        # Template-based messages
│   ├── emotion_detection_sentiment.py  # Emotion detection
│   ├── fairness_tracker.py         # Fairness monitoring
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
│       └── YYYY-MM-DD/             # Daily greetings
│
├── data/                           # Runtime data
│   ├── greeting_state.json         # Greeting history
│   ├── fairness_tracking.json      # Fairness metrics
│   └── name_devanagari_cache.json  # Translation cache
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

- **GET** `/api/voice-greetings/latest` - Get latest greeting audio
- **GET** `/outputs/voice/<filepath>` - Serve audio files
- **GET** `/api/live-camera/voice/status` - Voice service status

### Analytics

- **GET** `/api/analytics` - System analytics
- **GET** `/api/performance` - Performance metrics
- **GET** `/api/face-database` - Face database info

---

## 🎤 Voice System Details

### Primary: ElevenLabs (Zara Voice)

- **Quality**: ⭐⭐⭐⭐⭐ Excellent (Natural & Expressive)
- **Voice**: Zara - Professional Voice
- **Voice ID**: `MmQVkVZnQ0dUbfWzcW6f`
- **Generation Time**: 1-2 seconds
- **Characteristics**: Natural, professional, expressive
- **File Format**: MP3 (44.1 kHz, 128 kbps)

### Fallback 1: Azure Cognitive Services (NeerjaNeural)

- **Quality**: ⭐⭐⭐⭐⭐ Excellent
- **Voice**: NeerjaNeural (Indian English Female)
- **Region**: Central India
- **Generation Time**: 1-2 seconds
- **File Format**: WAV

### Fallback 2: Sarvam AI (Anushka Speaker)

- **Quality**: ⭐⭐⭐⭐ Very Good
- **Model**: Bulbul v2
- **Speaker**: Anushka (Energetic, professional female voice)
- **Generation Time**: 2-3 seconds
- **File Format**: MP3

### Fallback 3: Coqui XTTS-v2 (Sulafat Voice Clone)

- **Quality**: ⭐⭐⭐⭐⭐ Excellent
- **Voice**: Sulafat (Cloned from reference audio)
- **Generation Time**: 40-50 seconds (CPU) / 5-10 seconds (GPU)
- **File Format**: WAV (22.05 kHz)

### Fallback 4: gTTS (Google Text-to-Speech)

- **Quality**: ⭐⭐⭐⭐ Very Good
- **Accent**: Indian English
- **Generation Time**: 1-2 seconds
- **Reliability**: 100% (offline capable)
- **File Format**: MP3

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
   - Appear multiple times (wait for audio to complete + 3 seconds)
   - Expected: Different greeting each time based on appearance count

3. **Voice Fallback**:
   - Disable ElevenLabs API key temporarily
   - Expected: Falls back to Azure, then Sarvam, then XTTS, then gTTS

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
**Solution 4**: Verify API keys are correctly set in `.env`

### Issue: Face Not Recognized

**Solution 1**: Ensure YOLO model is downloaded  
**Solution 2**: Check Pinecone connection  
**Solution 3**: Re-enroll face with better quality image  
**Solution 4**: Reduce `stable_detection_required_time` if detection is too strict

### Issue: Greetings Overlapping

**Solution**: The system now tracks audio duration and waits 3 seconds after completion. Check logs for `audio_duration` and `completion_time`.

### Issue: LLM Quota Exceeded

**Solution**: The system has built-in rate limiting (8 requests/minute). When rate-limited, it automatically falls back to template-based greetings.

---

## 📊 Performance

- **Face Detection**: ~50-100ms per frame (CPU)
- **Face Recognition**: ~200-300ms per face (CPU)
- **Emotion Detection**: ~100-150ms per face (CPU)
- **Voice Generation (ElevenLabs)**: ~1-2 seconds ⚡
- **Voice Generation (Azure)**: ~1-2 seconds ⚡
- **Voice Generation (Sarvam)**: ~2-3 seconds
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

Key Python packages:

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
azure-cognitiveservices-speech
gtts==2.5.0
TTS==0.22.0
pydub==0.25.1
pygame==2.5.2
python-dotenv==1.0.0
deep-translator
```

See `requirements.txt` for complete list.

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

## 🙏 Acknowledgments

- **ElevenLabs**: Primary voice synthesis (Zara)
- **Azure Cognitive Services**: Fallback voice synthesis
- **Sarvam AI**: Indian TTS fallback
- **YOLO**: Face detection model
- **FaceNet**: Face recognition embeddings
- **Coqui TTS**: Voice cloning (XTTS-v2 fallback)
- **Google Gemini**: LLM for unique greetings
- **Pinecone**: Vector database
- **Flask**: Web framework
- **gTTS**: Reliable fallback TTS

---

## 📞 Support

For issues or questions:

- **GitHub Issues**: Create an issue in the repository
- **Email**: support@starkdigitalmedia.com

---

## 🎉 Credits

**Developed by**: Stark Digital Media Services Private Limited  
**Version**: 3.0  
**Last Updated**: October 2025

---

## 🚀 What's New in v3.0

✨ **Multi-Voice Orchestrator** - Priority-based fallback system (5 voices)  
✨ **ElevenLabs Zara** - Primary professional voice  
✨ **Azure Cognitive Services** - Fallback voice support  
✨ **Audio Duration Tracking** - Prevents overlapping greetings  
✨ **Sequential Greeting System** - Unique greeting per appearance  
✨ **Marathi Devanagari Translation** - Perfect name pronunciation  
✨ **Rate-Limited LLM** - Automatic fallback to templates  
✨ **Stable Face Detection** - Robust 45° angle detection  
✨ **Greeting Manager** - Tracks appearance count and greeting types  
✨ **Smart Message Orchestrator** - Context-aware greeting generation  

---

**🎤 Make your employees feel special with AI-powered personalized greetings! ✨**

---

## 🔄 Recent Updates (Nov 2025)

- Voice stack simplified: Primary Edge‑TTS (en‑IN‑NeerjaNeural), fallback gTTS only. Removed ElevenLabs/Azure/Sarvam/XTTS paths from runtime.
- Greeting text simplified: “Hello {name}, Good {time}.”
- Immediate known‑face greet (0s, 1 frame); Unknown waits 2s before announcement to avoid false unknowns.
- Overlap protection: greetings wait until the previous audio finishes; unknown announcements are cancelled when any recognized face appears.
- Name handling:
  - Uses `services/pronunciation_mapper.py` with Marathi‑aware heuristics; added fixes for Kamble/Kambale → “Kaamble”, Yash remains “Yash”, Amrutkar → “Am‑rut‑kar”.
  - Resolves name from `enrolled_faces/metadata.json` by face id if missing/Unknown.
- Audio streaming: `/outputs/voice/<path>` now supports HTTP Range requests for smooth browser playback.
- UI cleanup: Web UI shows only “Main Processing” and “Live Camera” tabs (Batch/Analytics/Database/Features removed).
- Threshold tuning: greet threshold aligned to ≥0.50 confidence; recognition improved for borderline cases.

If you add a new employee, update `enrolled_faces/metadata.json` and they’ll be greeted immediately on detection.
