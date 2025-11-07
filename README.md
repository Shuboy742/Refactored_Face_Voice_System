# 🤖 AI-Powered Face Recognition & Voice Greeting System

**Stark Digital Media Services Private Limited - Developed by Shubham Kamble**

An intelligent face recognition system with personalized voice greetings, time-slot based greeting management, and unknown visitor detection.

---

## 📋 **Table of Contents**

- [Overview](#overview)
- [Features](#features)
- [System Architecture](#system-architecture)
- [Installation](#installation)
- [Camera Configuration](#camera-configuration)
- [Usage](#usage)
- [File Structure](#file-structure)
- [API Documentation](#api-documentation)
- [Midnight Cleanup System](#midnight-cleanup-system)
- [Troubleshooting](#troubleshooting)
- [Development](#development)

---

## 🎯 **Overview**

This system combines state-of-the-art face recognition with intelligent voice greetings to create a welcoming, personalized experience for employees and visitors. It uses YOLO8n for fast face detection, FaceNet for embeddings, Pinecone for vector search, and Edge TTS for natural voice synthesis.

**Key Capabilities:**

- Real-time face detection and recognition
- Time-slot based greeting system (morning, afternoon, evening, night)
- Unique unknown visitor tracking with embeddings
- 4-second confirmation delay for unknown faces
- Automatic daily session reset at midnight
- Smart cooldown management to prevent greeting spam

---

## ✨ **Features**

### **1. Face Recognition**

- ✅ **YOLO8n Detection** - Fast, accurate face detection
- ✅ **FaceNet Embeddings** - 512-dimensional face vectors
- ✅ **Pinecone Vector Search** - Scalable similarity matching
- ✅ **Real-time Processing** - Optimized for live video streams
- ✅ **Confidence Scoring** - Tunable thresholds for accuracy

### **2. Voice Greeting System**

- ✅ **Edge TTS Primary** - High-quality Indian English voice (en-IN-NeerjaNeural)
- ✅ **gTTS Fallback** - Automatic fallback if Edge TTS fails
- ✅ **Time-Based Greetings** - Good morning/afternoon/evening/night
- ✅ **Non-Blocking Audio** - Background playback doesn't freeze video
- ✅ **Energetic Welcome Messages** - Engaging company service announcements

### **3. Smart Greeting Management**

#### **For Known Employees:**

- One greeting per time slot per day
- Example: "Good morning, Sam!" at 9 AM
  - Returns at 10 AM → No greeting (same morning slot)
  - Returns at 12:30 PM → "Good afternoon, Sam!" (new slot)
  - Returns at 1 PM → No greeting (already greeted in afternoon)

#### **For Unknown Visitors:**

- 4-second confirmation delay (prevents greeting people passing by)
- Embedding-based identity tracking (each unique unknown tracked separately)
- One greeting per unique unknown per time slot
- Example: Unknown Person A appears → Welcome message ✅
  - Same unknown returns in same time slot → No greeting
  - Different unknown appears → Welcome message ✅

### **4. Time Slots**

| Slot                | Hours              | Greeting                  |
| ------------------- | ------------------ | ------------------------- |
| **Morning**   | 6:00 AM - 12:00 PM | "Good morning, [Name]!"   |
| **Afternoon** | 12:00 PM - 4:00 PM | "Good afternoon, [Name]!" |
| **Evening**   | 4:00 PM - 8:00 PM  | "Good evening, [Name]!"   |
| **Night**     | 8:00 PM - 12:00 AM | "Hello, [Name]!"          |

### **5. Daily Reset System**

- Automatic midnight cleanup (12:00 AM)
- Resets all employee greeting sessions
- Clears unknown face records
- Deletes voice cache files older than 3 days
- Creates backups before deletion

### **6. Camera Management**

- ✅ **Auto-detection** - Tries multiple camera indices
- ✅ **USB 2.0/3.0 Support** - Works with both (optimized for USB 3.0)
- ✅ **Hot-swapping** - Switch cameras without app restart
- ✅ **Environment Variable Config** - Easy camera selection via `.env`

---

## 🏗️ **System Architecture**

```
┌─────────────────────────────────────────────────────────────┐
│                     Camera Input (USB)                       │
│                   (Index 0 or 2, auto-detect)               │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│              YOLO8n Face Detection                          │
│          (Fast Mode, 320x240 downscaling)                   │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│              FaceNet Embedding Generation                    │
│                 (512-D vectors)                             │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│           Pinecone Vector Search & Recognition              │
│         (Similarity threshold + margin checks)              │
└─────────────────────┬───────────────────────────────────────┘
                      │
          ┌───────────┴───────────┐
          │                       │
          ▼                       ▼
  ┌──────────────┐        ┌──────────────┐
  │Known Employee│        │Unknown Visitor│
  └──────┬───────┘        └──────┬────────┘
         │                       │
         ▼                       ▼
  ┌──────────────┐        ┌──────────────┐
  │VisitorTracker│        │UnknownTracker│
  │(Time-slot)   │        │(Embedding)   │
  └──────┬───────┘        └──────┬────────┘
         │                       │
         │              ┌────────┘
         │              │ (4s confirmation)
         │              │
         ▼              ▼
  ┌─────────────────────────────────┐
  │      Voice Service (TTS)        │
  │   Edge TTS → gTTS fallback      │
  └─────────────────────────────────┘
```

**Tech Stack:**

- **Backend:** Flask + Flask-CORS
- **Face Detection:** Ultralytics YOLOv8n (custom trained)
- **Face Recognition:** FaceNet (facenet-pytorch, InceptionResnetV1)
- **Vector Database:** Pinecone
- **Computer Vision:** OpenCV, PyTorch
- **Voice Synthesis:** Edge TTS (primary), gTTS (fallback), Pygame (playback)
- **Frontend:** HTML/CSS/JavaScript (single-page app)

---

## 📦 **Installation**

### **Prerequisites**

- Python 3.8+
- USB camera (laptop built-in or external)
- Ubuntu 24.04 / Linux (tested on ThinkPad T430s)
- 4GB+ RAM recommended
- USB 3.0 port recommended for external cameras

### **1. Clone Repository**

```bash
cd ~/Desktop
git clone <your-repo-url>
cd Simple_Greet_VoiceAgent
```

### **2. Create Virtual Environment**

```bash
python3 -m venv venv
source venv/bin/activate
```

### **3. Install Dependencies**

```bash
pip install -r requirements.txt
```

**Key Dependencies:**

```txt
flask>=2.3.0
flask-cors>=4.0.0
opencv-python>=4.8.0
torch>=2.0.0
torchvision>=0.15.0
ultralytics>=8.0.0
facenet-pytorch>=2.5.2
pinecone-client>=2.2.0
edge-tts>=6.1.9
gtts>=2.5.0
pygame>=2.5.0
numpy>=1.24.0
pillow>=10.0.0
python-dotenv>=1.0.0
psutil>=5.9.0
```

### **4. Setup Environment Variables**

```bash
cp .env.example .env
nano .env
```

**Configure `.env`:**

```bash
# Pinecone Configuration
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_ENVIRONMENT=us-east-1-aws
PINECONE_INDEX_NAME=face-embeddings

# Camera Configuration
CAMERA_INDEX_OVERRIDE=2  # Set to 0 for laptop camera, 2 for external

# Voice Configuration
VOICE_OUTPUT_DIR=outputs/voice
VOICE_PRIMARY=edge_tts
VOICE_FALLBACK=gtts

# Tracking Configuration
SESSION_TIMEOUT_SECONDS=5
UNKNOWN_CONFIRMATION_DELAY=4

# Performance
PROCESS_EVERY_N_FRAMES=3
CAMERA_WIDTH=640
CAMERA_HEIGHT=480
JPEG_QUALITY=85
```

### **5. Setup Directories**

```bash
mkdir -p outputs/voice
mkdir -p logs
mkdir -p backups/midnight_cleanup
mkdir -p enrolled_faces
```

---

## 📷 **Camera Configuration**

### **Finding Your Camera Index**

#### **Method 1: Quick Check**

```bash
ls /dev/video*
```

Output example:

```
/dev/video0  /dev/video1  /dev/video2
```

- `video0` = Usually laptop built-in camera
- `video2` = Usually external USB camera

#### **Method 2: Detailed Probe Script**

Create `probe_cameras.py`:

```python
#!/usr/bin/env python3
"""
Camera Detection and Probing Script
Finds all available cameras and tests them
"""

import cv2

print("\n🔍 Probing for available cameras...\n")
print("Index | Status | Resolution | FPS | Device")
print("-" * 60)

for index in range(10):  # Check first 10 indices
    cap = cv2.VideoCapture(index)
  
    if cap.isOpened():
        # Get camera properties
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = int(cap.get(cv2.CAP_PROP_FPS))
      
        # Try to read a frame
        ret, frame = cap.read()
      
        if ret:
            status = "✅ WORKING"
        else:
            status = "⚠️  CAN'T READ"
      
        print(f"{index:5} | {status:10} | {width}x{height:4} | {fps:3} | /dev/video{index}")
      
        cap.release()
    else:
        print(f"{index:5} | ❌ NOT FOUND | - | - | -")

print("\n💡 Use the WORKING camera index in your .env file")
print("   Example: CAMERA_INDEX_OVERRIDE=2\n")
```

**Run it:**

```bash
python3 probe_cameras.py
```

**Expected Output:**

```
🔍 Probing for available cameras...

Index | Status     | Resolution | FPS | Device
------------------------------------------------------------
    0 | ✅ WORKING | 1280x720   | 30  | /dev/video0
    1 | ❌ NOT FOUND | -      | -   | -
    2 | ✅ WORKING | 1920x1080  | 30  | /dev/video2
    3 | ❌ NOT FOUND | -      | -   | -

💡 Use the WORKING camera index in your .env file
   Example: CAMERA_INDEX_OVERRIDE=2
```

#### **Method 3: Using v4l2-ctl (Linux)**

```bash
# List all video devices
v4l2-ctl --list-devices

# Check specific camera
v4l2-ctl -d /dev/video2 --all
```

#### **Method 4: Check USB Bus Speed**

```bash
lsusb -t
```

Look for your camera:

- `480M` = USB 2.0 (slower, may lag)
- `5000M` = USB 3.0 (faster, recommended)

### **Setting Camera Index**

#### **Option 1: Environment Variable (Recommended)**

Edit `.env`:

```bash
# For laptop built-in camera
CAMERA_INDEX_OVERRIDE=0

# For external USB camera
CAMERA_INDEX_OVERRIDE=2
```

Then start normally:

```bash
python3 app.py
```

#### **Option 2: Command Line Override**

```bash
# Use laptop camera
CAMERA_INDEX_OVERRIDE=0 python3 app.py

# Use external camera
CAMERA_INDEX_OVERRIDE=2 python3 app.py
```

#### **Option 3: Direct in app.py**

In `app.py`, change:

```python
# At the top of app.py
AVAILABLE_CAMERA_INDICES = [2, 0]  # Try external (2) first, then laptop (0)
```

### **Camera Port Changes**

If you move the USB camera to a different port (which changes its `/dev/videoN` index):

1. **Find the new index:**

```bash
python3 probe_cameras.py
```

2. **Update `.env` file:**

```bash
nano .env
# Change to:
CAMERA_INDEX_OVERRIDE=<new-index>
```

3. **Restart the app:**

```bash
python3 app.py
```

The system automatically reads the updated variable at startup and opens the correct camera.

---

## 🚀 **Usage**

### **Start the Application**

```bash
# Activate virtual environment
source venv/bin/activate

# Start Flask server
python3 app.py
```

**Expected Output:**

```
🎥 Opening camera 2
✅ Camera ready: 640x480
🎤 Voice Service initialized | Edge TTS: True | gTTS: True
👥 Visitor Tracker Ready | Time-slot based greetings
🔍 Unknown Face Tracker initialized | Threshold: 0.70
 * Running on http://127.0.0.1:5000
```

### **Access Web Interface**

Open browser and navigate to:

```
http://localhost:5000
```

### **System Operation**

1. **Start Camera** - Click "Start Camera" button
2. **Face Detection** - System automatically detects and recognizes faces
3. **Green Box** - Known employee (recognized)
4. **Red Box** - Unknown visitor (after 4 seconds)
5. **Voice Greeting** - Plays appropriate greeting based on time slot
6. **Stop Camera** - Click "Stop Camera" when done

### **Greeting Flow Examples**

**Known Employee (Shubham):**

```
9:00 AM  - Shubham detected → "Good morning, Shubham!" ✅
9:30 AM  - Shubham returns  → (Silent - same morning slot)
12:15 PM - Shubham detected → "Good afternoon, Shubham!" ✅
12:45 PM - Shubham returns  → (Silent - already greeted in afternoon)
5:00 PM  - Shubham detected → "Good evening, Shubham!" ✅
```

**Unknown Visitor:**

```
9:00 AM - Unknown Person A appears (stays 4+ seconds)
        → "Welcome to Stark Digital's AI Studio..." ✅
9:10 AM - Same unknown returns
        → (Silent - already greeted in morning)
12:30 PM - Same unknown appears
         → "Welcome to Stark Digital's AI Studio..." ✅ (new time slot)
```

---

## 📁 **File Structure**

```
Simple_Greet_VoiceAgent/
├── app.py                          # Main Flask application
├── model3.py                       # Face recognition model (YOLO + FaceNet)
├── voice_service.py                # TTS module (Edge TTS + gTTS)
├── visitor_tracker.py              # Known employee time-slot tracking
├── unknown_face_tracker.py         # Unknown visitor embedding tracking
├── midnight_reset.py               # Daily cleanup script
├── cleanup_voice_cache.py          # Voice cache cleanup utility
├── probe_cameras.py                # Camera detection script
├── requirements.txt                # Python dependencies
├── .env                            # Environment configuration
├── .env.example                    # Example environment file
├── README.md                       # This file
│
├── Models/
│   └── Face_Models/
│       └── Face_Detect_best.pt    # YOLO8n trained model
│
├── enrolled_faces/                 # Enrolled employee face images
│   ├── metadata.json              # Employee metadata
│   ├── Sam_001.jpg
│   ├── Shubham_001.jpg
│   └── ...
│
├── outputs/
│   └── voice/                     # Generated voice files
│       ├── greeting_20251107_090512.mp3
│       └── ...
│
├── logs/                          # Application logs
│   ├── app.log
│   ├── midnight_cleanup.log
│   └── voice_cache_cleanup.log
│
├── backups/                       # Automatic backups
│   └── midnight_cleanup/
│       ├── visitor_tracking_timeslot_20251107_000001.json
│       └── unknown_faces_20251107_000001.json
│
├── frontend/
│   └── face_recognition_advanced.html  # Web interface
│
└── scripts/                       # Utility scripts
    ├── enroll_face.py            # Add new employees
    └── test_voice.py             # Test voice synthesis
```

---

## 🔌 **API Documentation**

### **Camera Endpoints**

#### **Start Camera**

```http
POST /api/camera/start
Content-Type: application/json

{
  "camera_index": 2  // Optional, uses CAMERA_INDEX_OVERRIDE if not provided
}
```

**Response:**

```json
{
  "status": "success",
  "message": "Camera 2 started successfully",
  "camera_index": 2
}
```

#### **Stop Camera**

```http
POST /api/camera/stop
```

**Response:**

```json
{
  "status": "success",
  "message": "Camera stopped"
}
```

#### **List Available Cameras**

```http
GET /api/camera/list
```

**Response:**

```json
{
  "available_cameras": [
    {
      "index": 0,
      "width": 1280,
      "height": 720,
      "fps": 30,
      "name": "Camera 0"
    },
    {
      "index": 2,
      "width": 1920,
      "height": 1080,
      "fps": 30,
      "name": "Camera 2"
    }
  ],
  "current_camera_index": 2,
  "total_found": 2
}
```

#### **Switch Camera**

```http
POST /api/camera/switch
Content-Type: application/json

{
  "camera_index": 0
}
```

#### **Get Camera Stream**

```http
GET /api/camera/stream
```

Returns MJPEG video stream.

### **Visitor Tracking Endpoints**

#### **Get Visitor Info**

```http
GET /api/visitor/info/<visitor_id>
```

**Example:**

```bash
curl http://localhost:5000/api/visitor/info/Shubham
```

**Response:**

```json
{
  "visitor_id": "Shubham",
  "date": "2025-11-07",
  "is_today": true,
  "greeted_slots": ["morning", "afternoon"],
  "current_time_slot": "evening",
  "can_greet_now": true,
  "in_active_session": false
}
```

#### **Get Current Time Slot**

```http
GET /api/visitor/current-slot
```

**Response:**

```json
{
  "time_slot": "afternoon",
  "date": "2025-11-07"
}
```

#### **Get Visitor Stats**

```http
GET /api/visitor/stats
```

**Response:**

```json
{
  "total_visitors_tracked": 25,
  "greeted_today": 15,
  "greeted_current_slot": 8,
  "active_sessions": 2,
  "current_date": "2025-11-07",
  "current_time_slot": "afternoon"
}
```

#### **Reset Visitor**

```http
POST /api/visitor/reset/<visitor_id>
```

**Example:**

```bash
curl -X POST http://localhost:5000/api/visitor/reset/Shubham
```

#### **Reset All Visitors**

```http
POST /api/visitor/reset-all
```

### **Unknown Face Endpoints**

#### **Get Unknown Face Stats**

```http
GET /api/unknown/stats
```

**Response:**

```json
{
  "total_unique_unknowns": 8,
  "unknowns_today": 8,
  "greeted_current_slot": 3,
  "active_sessions": 1,
  "current_date": "2025-11-07",
  "current_time_slot": "afternoon",
  "similarity_threshold": 0.70
}
```

#### **Update Similarity Threshold**

```http
POST /api/unknown/threshold
Content-Type: application/json

{
  "threshold": 0.75
}
```

#### **Reset Unknown Faces**

```http
POST /api/unknown/reset-all
```

### **Voice Testing Endpoints**

#### **Test Employee Greeting**

```http
POST /api/voice/test-employee
Content-Type: application/json

{
  "name": "Sam"
}
```

#### **Test Visitor Greeting**

```http
POST /api/voice/test-visitor
```

---

## 🌙 **Midnight Cleanup System**

The system automatically resets all sessions at midnight (12:00 AM) for a fresh start each day.

### **What Gets Deleted at Midnight**

1. **Known Employee Sessions**

   - All greeting records (which time slots they were greeted in)
   - Daily greeting history
   - Result: Employees can be greeted again the next day
2. **Unknown Face Sessions**

   - Face embeddings of unknown visitors
   - Unknown greeting history
   - Result: Unknown faces treated as new visitors tomorrow
3. **Voice Cache Files**

   - Audio files older than 3 days
   - Temporary TTS files
   - Result: Frees disk space
4. **Old Session Files**

   - Legacy tracking files (if any)

### **Manual Cleanup**

#### **Test (Dry Run):**

```bash
python3 midnight_reset.py --dry-run
```

#### **Run Manually:**

```bash
python3 midnight_reset.py
```

#### **View Logs:**

```bash
cat logs/midnight_cleanup.log
```

#### **Check Backups:**

```bash
ls backups/midnight_cleanup/
```

### **Schedule Automatic Cleanup**

Add to crontab:

```bash
crontab -e
```

Add this line:

```bash
# Run at midnight every day
0 0 * * * cd /home/stark/Desktop/Simple_Greet_VoiceAgent && /usr/bin/python3 midnight_reset.py >> logs/midnight_cleanup.log 2>&1
```

---

## 🐛 **Troubleshooting**

### **Camera Issues**

**Problem: Camera lag**

```bash
# 1. Check USB port type
lsusb -t
# Look for "5000M" (USB 3.0) - if you see "480M" (USB 2.0), move to blue USB port

# 2. Reduce processing load
# Edit .env:
PROCESS_EVERY_N_FRAMES=5  # Increase from 3
CAMERA_WIDTH=480
CAMERA_HEIGHT=360
```

**Problem: Camera not detected**

```bash
# Check permissions
ls -l /dev/video*

# Fix permissions
sudo chmod 666 /dev/video2

# Add user to video group (permanent fix)
sudo usermod -a -G video $USER
# Then logout and login
```

**Problem: Wrong camera selected**

```bash
# Probe for cameras
python3 probe_cameras.py

# Update .env with correct index
nano .env
# Change: CAMERA_INDEX_OVERRIDE=<correct_index>
```

### **Green Boxes Not Showing**

**Check face recognition is running:**

```bash
# In app logs, you should see:
# 🔍 Recognition: 'Sam', confidence=0.85
```

**Verify drawing code is present in `app.py`:**

```python
# Should have this in process_and_draw_frame():
cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, 2)
```

### **Voice Not Playing**

**Check TTS services:**

```bash
# Test Edge TTS
python3 -c "from voice_service import VoiceService; v = VoiceService(); v.greet_employee('Test', async_mode=False)"

# Check audio system
pactl list short sinks  # PulseAudio
aplay -l                # ALSA
```

**Check pygame:**

```bash
python3 -c "import pygame; pygame.mixer.init(); print('Pygame OK')"
```

### **Greeting Not Triggering**

**Check time-slot system:**

```bash
curl http://localhost:5000/api/debug/current-slot
curl http://localhost:5000/api/debug/visitor/YourName
```

**Check logs:**

```bash
tail -f logs/app.log
# Look for:
# "✅ Sam can be greeted - new time slot"
# "⏭️ Sam already greeted in this time slot"
```

### **USB Autosuspend Issues (Linux)**

```bash
# Disable USB autosuspend
sudo sh -c 'echo -1 > /sys/module/usbcore/parameters/autosuspend'

# Verify
cat /sys/module/usbcore/parameters/autosuspend
# Should show: -1
```

### **Performance Issues**

**Enable performance mode:**

```bash
# CPU performance mode
echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor

# Check CPU usage
htop

# Check temperature
sensors
```

**Reduce resolution in `.env`:**

```bash
CAMERA_WIDTH=480
CAMERA_HEIGHT=360
PROCESS_EVERY_N_FRAMES=7
JPEG_QUALITY=70
```

---

## 👨‍💻 **Development**

### **Project Components**

#### **Face Recognition (model3.py)**

- YOLO8n for detection
- FaceNet for embeddings
- Pinecone for vector search

#### **Voice System (voice_service.py)**

- Edge TTS (primary)
- gTTS (fallback)
- Pygame (playback)
- Time-based greeting generation

#### **Visitor Tracking (visitor_tracker.py)**

- Time-slot management (morning/afternoon/evening/night)
- Daily session reset
- Per-employee greeting history

#### **Unknown Tracking (unknown_face_tracker.py)**

- Embedding-based identity
- Similarity threshold (cosine distance)
- 4-second confirmation delay
- Unique unknown differentiation

### **Adding New Employees**

```bash
# 1. Take photo and add to enrolled_faces/
cp photo.jpg enrolled_faces/NewEmployee_001.jpg

# 2. Update metadata.json
{
  "NewEmployee": {
    "id": "NewEmployee",
    "name": "New Employee",
    "images": ["NewEmployee_001.jpg"]
  }
}

# 3. Re-index in Pinecone (if needed)
python3 scripts/reindex_faces.py
```

### **Testing**

```bash
# Test voice system
python3 scripts/test_voice.py

# Test camera detection
python3 probe_cameras.py

# Test time-slot logic
python3 -c "from visitor_tracker import VisitorTracker; t = VisitorTracker(); print(t.get_current_time_slot())"

# Test unknown tracking
python3 unknown_face_tracker.py
```

### **Configuration Tuning**

**Adjust similarity threshold:**

```bash
# Lower = more lenient (may match different people)
# Higher = more strict (may not match same person)
curl -X POST http://localhost:5000/api/unknown/threshold \
  -H "Content-Type: application/json" \
  -d '{"threshold": 0.75}'
```

**Adjust confirmation delay:**
Edit `app.py`:

```python
UNKNOWN_CONFIRMATION_DELAY = 4  # seconds
```

**Adjust session timeout:**
Edit `.env`:

```bash
SESSION_TIMEOUT_SECONDS=5
```

---

## 📊 **System Requirements**

**Minimum:**

- CPU: Intel Core i3 or equivalent
- RAM: 4GB
- Storage: 10GB free
- USB: USB 2.0 port
- OS: Ubuntu 20.04+

**Recommended:**

- CPU: Intel Core i5 or better
- RAM: 8GB+
- Storage: 20GB+ free
- USB: USB 3.0 port (blue)
- OS: Ubuntu 24.04

**Tested On:**

- ThinkPad T430s
- Ubuntu 24.04 LTS
- Intel Core i5
- 8GB RAM
- USB 2.0 (external camera - Fingers 1080)

---

## 📝 **License**

Copyright © 2025 Stark Digital Media Services Private Limited

---

## 👥 **Credits**

**Developed by:** Sam
**Company:** Stark Digital Media Services Private Limited
**Project:** AI-Powered Face Recognition & Voice Greeting System

**Technologies Used:**

- YOLOv8n (Ultralytics)
- FaceNet (InceptionResnetV1)
- Pinecone Vector Database
- Edge TTS (Microsoft)
- Flask Web Framework

---

## 📞 **Support**

For issues or questions:

1. Check [Troubleshooting](#troubleshooting) section
2. Review logs: `cat logs/app.log`
3. Run diagnostics: `python3 probe_cameras.py`
4. Check API endpoints for status

---

## 🔄 **Version History**

**v1.0.0** (2025-11-07)

- Initial release
- Face recognition with YOLO8n + FaceNet
- Time-slot based greeting system
- Unknown visitor tracking with embeddings
- Automatic midnight cleanup
- Camera auto-detection
- Edge TTS + gTTS voice synthesis

---

**Built with ❤️ by Stark Digital Media Services**
