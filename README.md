# 🎤 EdgeTTS Face Voice Agent

## Intelligent Face Recognition & Voice Greeting System

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0+-green.svg)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An advanced AI-powered face recognition and voice greeting system featuring real-time detection, intelligent visitor tracking, and automated greetings for employees and visitors.

---

## ✨ Key Features

### 🎯 Face Recognition System
- **YOLO8n** for fast, accurate face detection
- **FaceNet (InceptionResnetV1)** for 512-dimensional face embeddings
- **Pinecone Vector Database** for scalable similarity search
- Real-time camera stream processing (MJPEG)
- 95%+ recognition accuracy
- Robust detection at multiple angles

### 🎤 Voice Greeting System
- **Primary**: Edge TTS (en-IN-NeerjaNeural) - Natural Indian English voice
- **Fallback**: gTTS (Google Text-to-Speech) - Indian English accent
- **Time-based greetings** for employees: "Good morning, Sam!"
- **Energetic welcome message** for unknown visitors
- Non-blocking audio playback (threaded)
- Automatic fallback if primary TTS fails

### 👥 Smart Visitor Tracking
- **2-minute cooldown** between greetings for same person
- **Session management** - prevents spam during continuous detection
- **4-second confirmation delay** for unknown faces (avoids greeting passers-by)
- **Immediate greeting** for known employees
- Thread-safe implementation with JSON persistence

### 🛠️ Admin Controls
- View, edit, and delete registered employees
- Upload/update employee photos
- Automatic face re-enrollment on photo update
- Real-time face recognition status

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                  Web Interface (HTML/JS)                    │
│                   http://localhost:5000                     │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────┐
│                  Flask Backend (app.py)                     │
│  • Camera streaming (MJPEG)                                  │
│  • Face recognition API                                      │
│  • Voice greeting orchestration                              │
│  • Admin controls                                            │
└─────┬─────────┬──────────┬─────────────┬───────────────────┘
      │         │          │             │
┌─────▼──┐ ┌───▼────┐ ┌───▼──────┐ ┌───▼──────────────────┐
│ YOLO8n │ │FaceNet │ │ Pinecone │ │ Voice Service         │
│Detector│ │Embedder│ │ Database  │ │ (Edge TTS + gTTS)     │
└────────┘ └────────┘ └──────────┘ └────────────────────────┘
      │         │          │             │
      └─────────┴──────────┴─────────────┘
                        │
            ┌───────────▼──────────────┐
            │   Visitor Tracker        │
            │  • Session Management     │
            │  • Cooldown Tracking     │
            │  • Unknown Face Delay    │
            └──────────────────────────┘
```

---

## 🔄 Complete Workflow

### Face Detection & Recognition Flow

1. **Camera Capture** → Frame captured from webcam
2. **Face Detection** → YOLO8n detects faces in frame
3. **Face Extraction** → Crop and preprocess face region
4. **Embedding Generation** → FaceNet creates 512-D vector
5. **Vector Search** → Query Pinecone for similar faces
6. **Recognition** → Match found → Employee identified
7. **Voice Greeting** → Generate and play appropriate greeting

### Voice Greeting Logic

**Known Employees:**
```
Frame 1: Employee detected → ✅ GREET IMMEDIATELY
         "Good morning, Sam!"
Frame 2-1000: Still in frame → Silent (session active)
```

**Unknown Visitors:**
```
Frame 1: Unknown detected → ⏱️ Start 4s timer
Frame 2-120: Still unknown → Countdown (3.9s, 3.8s...)
Frame 121 (4s passed): Still unknown → ✅ GREET
         "Welcome to Stark Digital's AI Studio!..."
Frame 122-1000: Still unknown → Silent (session active)
```

**Cooldown System:**
- **2-minute cooldown** between greetings for same person
- **Session timeout**: 5 seconds without detection = session ends
- **Unknown confirmation**: 4 seconds before greeting unknown faces

---

## 📋 Prerequisites

- **Python**: 3.11 or higher
- **OS**: Linux (Ubuntu 20.04+), Windows, or macOS
- **RAM**: 8GB minimum, 16GB recommended
- **GPU**: Optional but recommended (CUDA-compatible)
- **Camera**: Webcam for real-time face detection
- **Storage**: 5GB free space

### API Keys Required

1. **Pinecone API Key** - For face embeddings database
   - Sign up: https://www.pinecone.io/
   - Create index: dimension=512, metric=cosine

---

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/Shuboy742/EdgeTTS_Face_VoiceAgent.git
cd EdgeTTS_Face_VoiceAgent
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
# Download Face_Detect_best.pt and place in Models/Face_Models/
```

### 5. Configure Environment

Create a `.env` file in the project root:

```env
# Face Recognition (Pinecone) - REQUIRED
PINECONE_API_KEY=your_pinecone_api_key_here
```

### 5.1 Select the camera you want to use

If you have more than one webcam (e.g. built-in + USB), run the probe script below **from the project root** (with your virtualenv activated) to see which indices are available:

```bash
python3 - <<'PY'
import cv2
for idx in range(6):
    cap = cv2.VideoCapture(idx)
    status = "available" if cap.isOpened() else "not available"
    print(f"Camera {idx}: {status}")
    if cap.isOpened():
        cap.release()
PY
```

Pick the index that corresponds to the camera you want. Add it to your `.env` (or export it before running) using `CAMERA_INDEX_OVERRIDE`. Example:

```env
CAMERA_INDEX_OVERRIDE=2  # use /dev/video2 on Linux (adjust for your system)
```

On Windows you can set it in PowerShell before launching:

```powershell
$env:CAMERA_INDEX_OVERRIDE = "2"
python app.py
```

If you move the camera to another USB port or swap devices, rerun the probe, update the index, and restart the app. The helper will automatically fall back to the built‑in camera if the override isn’t available.

### 6. Initialize Pinecone Index

The system will automatically create the index on first run, or you can create it manually:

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

### 7. Run the Application

```bash
python app.py
```

Or use the start script:

```bash
chmod +x start.sh
./start.sh
```

### 8. Open Web Interface

Navigate to: **http://localhost:5000**

---

## 📖 Usage Guide

### Enrolling New Employees

**Method 1: Via Web Interface**
1. Go to **Admin Controls** tab
2. Click **"Load Employees"**
3. Enter employee name and upload photo
4. Click **"Save"**
5. System automatically enrolls face and updates Pinecone

**Method 2: Via API**
```bash
curl -X POST http://localhost:5000/api/enroll \
  -F "enrollImages=@employee_photo.jpg" \
  -F "faceName=John Doe" \
  -F "faceId=001"
```

### Updating Employee Photos

1. Go to **Admin Controls** tab
2. Click **"Load Employees"**
3. Click **"Choose file"** next to employee
4. Select new photo
5. Click **"Save"**
6. System automatically:
   - Saves new image to `enrolled_faces/{id}.jpg`
   - Re-enrolls face in Pinecone
   - Updates face recognition immediately
   - Shows success message: "✅ Employee image updated successfully!"

### Using Real-Time Camera

1. Open `http://localhost:5000`
2. Click **"Live Camera"** tab
3. Click **"Start Camera"** button
4. Allow camera permissions
5. Face detection and greetings start automatically

### Greeting Behavior

**Known Employee:**
- Detected → Greeted immediately with time-based greeting
- Example: "Good morning, Sam!" (at 9:00 AM)

**Unknown Visitor:**
- Detected → 4-second confirmation timer starts
- Still visible after 4 seconds → Welcome message plays
- Example: "Welcome to Stark Digital's AI Studio! We're here to offer our amazing AI services..."

---

## 🏗️ Project Structure

```
EdgeTTS_Face_VoiceAgent/
├── app.py                          # Main Flask application
├── model3.py                       # Face recognition model (YOLO + FaceNet)
├── voice_service.py                # TTS service (Edge TTS + gTTS)
├── visitor_tracker.py              # Visitor cooldown & session management
├── requirements.txt                # Python dependencies
├── start.sh                        # Quick start script
├── face_recognition_advanced.html # Web interface
│
├── services/                       # Core services
│   ├── auto_sync_service.py       # Metadata sync service
│   ├── db_users.py                # Database operations
│   ├── employee_registration.py  # Employee management
│   └── sync_employees.py          # Employee sync service
│
├── enrolled_faces/                 # Employee face images
│   ├── 001.jpg, 002.jpg, ...      # Employee photos
│   └── metadata.json              # Employee information
│
├── Models/                         # AI Models
│   └── Face_Models/
│       └── Face_Detect_best.pt    # YOLO8n model (download separately)
│
├── outputs/                        # Generated files
│   └── voice/                     # Voice greeting audio files
│       └── YYYY-MM-DD/            # Daily folders
│
├── data/                           # Runtime data
│   ├── greeting_state.json        # Greeting history
│   ├── fairness_tracking.json     # Fairness metrics
│   └── pronunciations.db          # Pronunciation cache
│
├── scripts/                        # Utility scripts
│   └── midnight_reset.py        # Daily reset + voice cache maintenance helper
│
└── README.md                       # This file
```

### Automate voice cache cleanup at midnight

To routinely clear generated voice files, add a cron job (Linux example) that runs shortly after midnight. Edit your crontab:

```bash
crontab -e
```

Add:

```
5 0 * * * cd /home/stark/Desktop/Simple_Greet_VoiceAgent && /usr/bin/env python3 scripts/midnight_reset.py --voice-only --max-age-days 1 >> logs/midnight_cleanup.log 2>&1
```

That removes voice files older than one day and logs the outcome. Adjust the retention (`--max-age-days`) or schedule as needed. On Windows, use Task Scheduler to run `python scripts/midnight_reset.py --voice-only --max-age-days 1` daily.

---

## 🔧 API Endpoints

### Core Endpoints

- **GET** `/` - Web interface
- **GET** `/api/health` - System health check
- **GET** `/api/model-info` - Model information

### Face Recognition

- **POST** `/api/enroll` - Enroll new face (supports multiple images)
- **POST** `/api/process` - Process image/video for face recognition
- **GET** `/api/faces` - Get list of enrolled faces
- **DELETE** `/api/faces/<face_id>` - Delete enrolled face
- **PUT** `/api/faces/<face_id>` - Update face metadata
- **POST** `/api/faces/<face_id>/verify` - Verify face similarity

### Camera & Streaming

- **POST** `/api/camera/start` - Start camera stream
- **POST** `/api/camera/stop` - Stop camera stream
- **GET** `/api/camera/stream` - Live MJPEG video stream

### Employee Management

- **GET** `/api/employees` - List all employees
- **POST** `/api/employees` - Create new employee
- **PUT** `/api/employees/<emp_id>` - Update employee
- **POST** `/api/employees/<emp_id>/photo` - Update employee photo
- **DELETE** `/api/employees/<emp_id>` - Delete employee

### Voice & Visitor Tracking

- **POST** `/api/voice/test-employee` - Test employee greeting
- **POST** `/api/voice/test-visitor` - Test visitor greeting
- **GET** `/api/visitor/stats` - Get visitor tracking statistics
- **POST** `/api/visitor/reset/<visitor_id>` - Reset visitor cooldown
- **POST** `/api/visitor/reset-all` - Reset all visitor cooldowns
- **GET** `/api/voice/debug` - Debug voice and tracking status

---

## 🎤 Voice System Details

### Primary: Edge TTS (en-IN-NeerjaNeural)

- **Quality**: ⭐⭐⭐⭐⭐ Excellent (Natural & Expressive)
- **Voice**: Indian English Female (Neerja)
- **Latency**: ~1–2 seconds
- **File Format**: MP3
- **No API Key Required**: Free and local

### Fallback: gTTS (Google Text-to-Speech)

- **Quality**: ⭐⭐⭐⭐ Very Good
- **Accent**: Indian English (co.in)
- **Latency**: ~1–2 seconds
- **File Format**: MP3
- **No API Key Required**: Free

---

## 🔄 How It Works

### Face Recognition Pipeline

1. **Frame Capture**: Camera captures frame at 30fps
2. **Face Detection**: YOLO8n detects faces (every 5th frame for performance)
3. **Face Preprocessing**: 
   - Crop face region with padding
   - Apply CLAHE for contrast enhancement
   - Resize to 160x160 for FaceNet
4. **Embedding Generation**: FaceNet creates 512-dimensional vector
5. **Vector Search**: Query Pinecone with top_k=3
6. **Recognition**: 
   - Confidence threshold: 0.60
   - Margin check: 0.08 between 1st and 2nd match
   - Returns: (name, confidence, face_id)

### Voice Greeting Pipeline

**For Known Employees:**
1. Face recognized → Extract first name
2. Check visitor tracker (cooldown + session)
3. Generate time-based greeting: "Good {time}, {first_name}!"
4. Generate audio via Edge TTS (fallback to gTTS)
5. Play audio asynchronously (non-blocking)
6. Mark session as active

**For Unknown Visitors:**
1. Unknown face detected → Start 4-second timer
2. Track detection continuously
3. After 4 seconds → Check cooldown
4. Generate welcome message with company services
5. Generate audio and play
6. Mark session as active

### Session Management

- **Active Session**: Person currently being detected
- **Session Timeout**: 5 seconds without detection = session ends
- **Cooldown**: 2 minutes between greetings for same person
- **Unknown Delay**: 4 seconds confirmation before greeting unknown

---

## 🎛️ Configuration

### Voice Settings

```python
# In voice_service.py
UNKNOWN_CONFIRMATION_DELAY = 4  # seconds
COOLDOWN_MINUTES = 2  # minutes
SESSION_TIMEOUT = 5  # seconds
```

### Face Recognition Settings

```python
# In model3.py
RECOGNITION_THRESHOLD = 0.60  # Minimum confidence
MARGIN_THRESHOLD = 0.08  # Margin between 1st and 2nd match
EMBEDDING_DIM = 512  # FaceNet embedding dimension
```

### Camera Settings

```python
# In app.py
PROCESS_EVERY_N_FRAMES = 5  # Process every 5th frame
EMOTION_CHECK_EVERY_N_FRAMES = 30  # Check emotion every 30 frames
```

---

## 🧪 Testing

### Test Voice Service

```bash
python voice_service.py
```

### Test Visitor Tracker

```bash
python visitor_tracker.py
```

### Test API Endpoints

```bash
# Health check
curl http://localhost:5000/api/health

# Test employee greeting
curl -X POST http://localhost:5000/api/voice/test-employee \
  -H "Content-Type: application/json" \
  -d '{"name": "Sam"}'

# Test visitor greeting
curl -X POST http://localhost:5000/api/voice/test-visitor

# Get visitor stats
curl http://localhost:5000/api/visitor/stats

# Debug voice system
curl http://localhost:5000/api/voice/debug
```

---

## 🐛 Troubleshooting

### Issue: Port 5000 Already in Use

```bash
fuser -k 5000/tcp
# Or
lsof -ti:5000 | xargs kill -9
```

### Issue: No Audio Playing

1. Check browser audio permissions
2. Verify audio files in `outputs/voice/`
3. Check console for JavaScript errors
4. Test TTS: `python voice_service.py`

### Issue: Face Not Recognized

1. Ensure YOLO model is in `Models/Face_Models/Face_Detect_best.pt`
2. Check Pinecone connection and API key
3. Re-enroll face with better quality image
4. Check recognition threshold in logs

### Issue: Camera Not Working

1. Check camera permissions
2. Verify camera is not used by another application
3. Try different camera backends (V4L2, DSHOW, etc.)
4. Check logs for camera initialization errors

---

## 🔐 Security

- **API Keys**: Store in `.env` file (not committed to git)
- **Face Data**: Encrypted in Pinecone vector database
- **Employee Info**: Stored in `enrolled_faces/metadata.json`
- **Audio Files**: Stored locally in `outputs/voice/`

---

## 📝 Requirements

Key Python packages:

```txt
flask==3.0.0
opencv-python==4.9.0.80
torch==2.1.2
torchvision==0.16.2
facenet-pytorch==2.5.3
ultralytics==8.1.0
pinecone==5.3.1
edge-tts==6.1.9
gtts==2.5.0
pygame==2.5.2
python-dotenv==1.0.1
```

See `requirements.txt` for complete list.

---

## 🚀 Recent Updates (November 2025)

### ✨ New Features

- **Voice Greeting System**: Standalone TTS module with Edge TTS (primary) and gTTS (fallback)
- **Visitor Tracker**: 2-minute cooldown with session management
- **4-Second Unknown Delay**: Prevents greeting people just passing by
- **Admin Photo Updates**: Automatic face re-enrollment on photo update
- **Success Messages**: User-friendly feedback in admin interface

### 🔧 Improvements

- **Modular Design**: Voice system works independently
- **Non-blocking Audio**: Threaded playback doesn't block face recognition
- **Session Tracking**: Prevents greeting spam during continuous detection
- **Smart Cooldown**: 2-minute cooldown with automatic session management

### 🎯 Greeting Behavior

- **Known Employees**: Immediate greeting (0 seconds)
- **Unknown Visitors**: 4-second confirmation delay
- **Cooldown**: 2 minutes between greetings for same person
- **Session**: 5 seconds without detection = session ends

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 🙏 Acknowledgments

- **Edge TTS**: Primary voice synthesis (free, no API key)
- **gTTS**: Reliable fallback TTS
- **YOLO**: Face detection model
- **FaceNet**: Face recognition embeddings
- **Pinecone**: Vector database
- **Flask**: Web framework
- **Ultralytics**: YOLO implementation

---

## 📞 Support

For issues or questions:

- **GitHub Issues**: https://github.com/Shuboy742/EdgeTTS_Face_VoiceAgent/issues
- **Repository**: https://github.com/Shuboy742/EdgeTTS_Face_VoiceAgent

---

## 🎉 Credits

**Developed by**: Shubham Kamble - Stark Digital Media Services Private Limited  
**Version**: 3.0  
**Last Updated**: November 2025

---

**🎤 Make your employees feel special with AI-powered personalized greetings! ✨**

**Here IS the demo of working application**
<img width="1600" height="900" alt="pic1" src="https://github.com/user-attachments/assets/079ccb16-6384-4f9e-99e3-c75cd24ca807" />

<img width="1600" height="900" alt="pic2" src="https://github.com/user-attachments/assets/aa9ea3bc-0668-42d3-ac43-959d9f0d7e98" />

<img width="1600" height="900" alt="pic3" src="https://github.com/user-attachments/assets/46e09827-64d9-4ea0-a52b-2832548f7674" />

<img width="1600" height="900" alt="pic4" src="https://github.com/user-attachments/assets/44494909-3724-4e37-b3dd-31a0ded99f87" />
