# 🤖 AI-Powered Face Recognition & Voice Greeting System

**Stark Digital Media Services Private Limited – Developed by Shubham Kamble**

An intelligent visitor experience platform that blends real-time face recognition, smart voice greetings, responsive UI captions, and daily automation.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Highlights](#highlights)
- [System Architecture](#system-architecture)
- [Installation](#installation)
- [Camera Setup](#camera-setup)
- [Usage](#usage)
- [File Structure](#file-structure)
- [Key API Endpoints](#key-api-endpoints)
- [Midnight Automation](#midnight-automation)
- [Troubleshooting](#troubleshooting)
- [Development Notes](#development-notes)
- [Support](#support)

---

## 🎯 Overview

This system combines YOLOv8 face detection, FaceNet embeddings, Pinecone search, and Edge TTS to welcome employees and visitors with personalised audio and captioned greetings. A smart time-slot engine guarantees exactly one greeting per person per slot (morning / afternoon / evening / night), while unknown visitors are handled with confirmation delays, cooldowns, and a persistent embedding catalogue.

**What’s New (November 2025):**

- Smart camera module with automatic USB camera preference and `.env` override.
- Time-slot visitor tracker for employees + 15‑minute cooldown lock for unknown visitors.
- Unknown greeting lock & debounce to end repeated audio loops.
- Real-time caption bubble via SSE, synchronised with audio playback.
- Response-time comparison card on UI (`before → after`).
- Consolidated midnight maintenance script (`scripts/midnight_reset.py`).

---

## ✨ Highlights

### Face Recognition

- YOLOv8n for fast, 320×240 downscaled face localisation.
- FaceNet (512‑D vectors) with cosine similarity and margin checks.
- Pinecone-vector lookup for thousands of employees.

### Voice & Captions

- Edge TTS (primary) with gTTS fallback - provider order ensures Edge TTS is always tried first.
- Greeting text broadcasted to SSE caption stream before playback.
- Captions auto-hide after audio duration with intelligent syncing:
  - Minimum 5 seconds display duration (prevents premature clearing).
  - Maximum 30 seconds for very long captions.
  - Real-time audio duration fetched from audio file metadata for precise syncing.
  - Caption duration automatically adjusts based on text length and actual audio playback time.
- Voice response-time card shows optimisation impact (e.g., `3.4s → 1.1s`).

### Smart Greeting Logic

- **Known employees:** One greeting per slot per day (morning, afternoon, evening, night) with daily reset.
- **Unknown visitors:**
  - 4‑second confirmation timer (avoids passers-by).
  - Embedding catalogue + cosine similarity to reuse UUIDs.
  - Single photo capture per UUID & slot, guarded by capture lock.
  - **Per-slot lock** – each unknown is greeted once per time slot per day (morning/afternoon/evening/night).
  - Exponential moving-average embeddings keep the same UUID even when expressions or angles change.
- Greeting lock prevents concurrent audio for the same UUID; frame debounce limits processing flood.

### Automation & Cleanup

- `scripts/midnight_reset.py` resets time-slot history, clears unknown tracking, prunes old voice files (keeps ≤3 days), and snapshots backups.
- Detailed logging with rotating reports in `logs/`.

### Smart Camera Handling

- Prefers external USB camera at index `2`, falls back to built-in `0`.
- Honours `.env` override (`CAMERA_INDEX_OVERRIDE`).
- Platform-aware backend probing (`CAP_V4L2`, `CAP_DSHOW`, etc.).

---

## 🏗️ System Architecture

```
Camera (USB / Laptop)
        │
        ▼
YOLOv8n Face Detection → FaceNet Embeddings → Pinecone Search
        │                             │
        ├── Known Employee ──► VisitorTracker (time-slot)
        │                             │
        └── Unknown Visitor ─► SmartUnknownTracker
                                │  (4s delay + 15m cooldown)
                                └── Greeting Lock & Capture Lock
                                     │
                                     ▼
                          VoiceService + SSE Captions
```

**Tech Stack:** Flask • OpenCV • PyTorch • Ultralytics • facenet-pytorch • Pinecone • Edge TTS • gTTS • SSE/JavaScript UI • YOLOV8N

---

## 📦 Installation

### Requirements

- Python 3.8+
- Ubuntu 20.04+ (tested on Ubuntu 24.04 / ThinkPad T430s)
- USB camera (built-in or external). USB 3.0 port recommended for 1080p.
- Pinecone account + API key.

### 1. Clone & Virtual Environment

```bash
cd ~/Desktop
git clone https://github.com/Shuboy742/EdgeTTSNeerja_FaceYOLO_System.git
cd Simple_Greet_VoiceAgent
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.example .env
nano .env
```

Key entries:

```env
# Pinecone
PINECONE_API_KEY=your_pinecone_key
PINECONE_ENVIRONMENT=us-east-1-aws
PINECONE_INDEX_NAME=face-embeddings

# Camera (override auto-detect when needed)
CAMERA_INDEX_OVERRIDE=2  # 0=laptop cam, 2=external USB

# Voice
VOICE_OUTPUT_DIR=outputs/voice
VOICE_PRIMARY=edge_tts
VOICE_FALLBACK=gtts

# Tracking
SESSION_TIMEOUT_SECONDS=5
UNKNOWN_CONFIRMATION_DELAY=4
```

### 4. Create Folders

```bash
mkdir -p outputs/voice logs backups/midnight_cleanup enrolled_faces data/unknown_faces
```

---

## 📷 Camera Setup

### Step 1 – Inspect Available Devices

```bash
ls /dev/video*
```

Typical result: `/dev/video0  /dev/video1  /dev/video2`

- `video0`: laptop cam
- `video2`: external USB

### Step 2 – Probe Cameras (recommended)

Create `probe_cameras.py` (already included in repo) and run:

```bash
python3 probe_cameras.py
```

You’ll see a table of working indices with resolution/FPS. Pick the preferred index.

### Step 3 – Configure

**Option A:** `.env`

```env
CAMERA_INDEX_OVERRIDE=2
```

**Option B:** inline override when launching

```bash
CAMERA_INDEX_OVERRIDE=0 python3 app.py
```

### How Auto Selection Works

1. If `CAMERA_INDEX_OVERRIDE` is set, that index is used.
2. Otherwise the smart module tests `[2, 1, 3, 4, 5, 0]` and uses the first working camera.
3. Platform-specific backends (V4L2 on Linux, DSHOW/MSMF on Windows, AVFoundation on macOS) are tried automatically.

If you plug the camera into a different USB port and the index changes, rerun `probe_cameras.py`, update `.env`, and restart the app.

---

## 🚀 Usage

### Launch

```bash
source venv/bin/activate
python3 app.py
```

Console banner confirms camera, voice, tracker, and SSE startup.

### Web UI

Open `http://localhost:5000`. Controls include:

- **Start Camera** / **Stop Camera** buttons.
- Live stream with face boxes (green known, red unknown).
- Speech bubble captions in sync with audio.
- Response-time card: e.g. `3.4s → 1.1s`.

### Greeting Behaviour

- Employee “Sam” at 9:00 AM → “Good morning, Sam!”
- Same slot repeat → silent.
- Slot change (after 12:00 PM) → new greeting.
- Unknown visitor must stay 4 seconds; first appearance per slot greets, subsequent appearances in the same slot are skipped (logged as slot lock).

---

## 📁 File Structure

```
EdgeTTSNeerja_FaceYOLO_System/
├── app.py                        # Flask app & orchestration
├── model3.py                     # YOLO + FaceNet pipeline
├── smart_camera_and_unknown_tracker.py  # Camera auto-pick + unknown tracking logic
├── services/
│   ├── face_detection/
│   ├── face_recognition/
│   ├── greeting_logic/           # Slot-aware greeting decisions
│   ├── greeting_slots.py         # Helpers for greeting_tracking.json
│   └── text_to_speech/           # Edge TTS + gTTS providers
├── examples/
│   ├── standalone_detection.py   # YOLO detection quick test
│   ├── standalone_recognition.py # Pinecone recognition test
│   └── standalone_tts.py         # Edge/gTTS synthesis test
├── scripts/
│   └── midnight_reset.py         # Daily maintenance (tracking reset + voice cleanup)
├── data/
│   ├── greeting_tracking.json    # Per-slot greeting history (known + unknown)
│   ├── unknown_tracking.json     # Legacy cache (still read by tracker)
│   └── unknown_faces/            # Stored snapshots & metadata
├── outputs/voice/                # Generated greeting audio
├── enrolled_faces/               # Employee training images + metadata.json
├── requirements.txt
└── README.md
```

Legacy helpers `visitor_tracker.py` and `voice_service.py` remain for reference but are no longer used by the running application.

---

## 🌐 Key API Endpoints

| Method | Endpoint                        | Description                      |
| ------ | ------------------------------- | -------------------------------- |
| POST   | `/api/camera/start`           | Open camera and begin processing |
| POST   | `/api/camera/stop`            | Stop camera, clear sessions      |
| GET    | `/api/camera/stream`          | MJPEG stream                     |
| GET    | `/api/captions/stream`        | SSE stream for captions          |
| GET    | `/api/visitor/info/<id>`      | Time-slot history for a visitor  |
| GET    | `/api/visitor/stats`          | Aggregate visitor stats          |
| GET    | `/api/visitor/current-slot`   | Current slot + date              |
| POST   | `/api/visitor/reset/<id>`     | Clear specific visitor history   |
| POST   | `/api/visitor/reset-all`      | Clear all visitor history        |
| GET    | `/api/voice-greetings/latest` | Legacy stub (always OK)          |

> Unknown face management happens internally through the smart tracker module; no separate public endpoints are required.

---

## 🌙 Midnight Automation

Run the consolidated script manually:

```bash
python3 scripts/midnight_reset.py --dry-run  # preview
python3 scripts/midnight_reset.py            # execute
```

Scheduled task (crontab):

```bash
0 0 * * * cd /home/stark/Desktop/Simple_Greet_VoiceAgent && /usr/bin/python3 scripts/midnight_reset.py >> logs/midnight_cleanup.log 2>&1
```

The script will:

1. Backup `visitor_tracking_timeslot.json` & `data/unknown_tracking.json`.
2. Reset greeting history (employees + unknowns).
3. Remove voice files older than 3 days.
4. Clean stale detection session files.

---

## 🛠 Troubleshooting

### Camera

- **Not detected:** `python3 probe_cameras.py`, verify permissions (`sudo chmod 666 /dev/video2`), add user to `video` group.
- **Laggy feed:** move camera to USB 3.0 port (`lsusb -t` → look for `5000M`), lower resolution via `.env` (`CAMERA_WIDTH=480`, `PROCESS_EVERY_N_FRAMES=5`).

### Unknown faces greeting repeatedly

- Check logs for `⏭️ Unknown visitor ... skipped - slot lock` to confirm per-slot protection is working.
- Verify `data/unknown_faces/metadata.json` is intact; deleting it clears stored embeddings and can re-trigger new UUIDs/photos.

### Voice not playing

- Test Edge TTS directly:
  ```bash
  python3 -m examples.standalone_tts "Hello, welcome to Stark Digital" --voice en-IN-NeerjaNeural --play
  ```
- Ensure `EDGE_TTS_VOICE` is set in the shell before launching `python3 app.py`.
- If Edge fails with 403 / "No audio received":
  1. Upgrade the Edge TTS package in your virtualenv:
     ```bash
     source venv/bin/activate
     pip install --upgrade edge-tts
     ```
  2. Export Neerja as the default voice **in the same shell** (or add it to `.env`):
     ```bash
     export EDGE_TTS_VOICE=en-IN-NeerjaNeural
     ```
     If you use `.env`, load it before starting the app:
     ```bash
     export $(grep -v '^#' .env | xargs)
     ```
  3. Optionally verify with the helper once more:
     ```bash
     python3 -m examples.standalone_tts "Hello, welcome to Stark Digital" --play
     ```
     You should see `Provider     : edge_tts` in the output.
  4. Restart the Flask app from that same shell:
     ```bash
     python3 app.py
     ```
- After these steps, every greeting in the live system will synthesize with Edge TTS (Neerja) unless Microsoft’s service is unreachable (in which case the gTTS fallback kicks in).
- Check `outputs/voice/` for fresh MP3s after each greeting.

### SSE captions not showing

- Browser should keep `/api/captions/stream` open (no ad-block).
- Open developer tools → Console for SSE errors.
- Captions now include `audio_url` in events for automatic duration syncing.
- If captions appear but clear too quickly, check backend logs for duration calculation (should be ≥5 seconds).
- Long captions (>150 chars) automatically get extended display time (up to 20 seconds).

---

## 💡 Development Notes

- Unknown slot gating now lives in `services/greeting_logic/__init__.py` with helpers from `services/greeting_slots.py`; each UUID is greeted once per time slot per day.
- Smart tracker persists daily state in `data/greeting_tracking.json`; `scripts/midnight_reset.py` clears it.
- Capture lock prevents additional photos per UUID/slot; new slots trigger a fresh capture.
- Example helpers live under `examples/` (detection, recognition, TTS) for quick sanity checks.

Testing helpers:

```bash
python3 probe_cameras.py
python3 scripts/test_voice.py
python3 -c "from visitor_tracker import VisitorTracker; print(VisitorTracker().get_current_time_slot())"
```

---

## 📞 Support

1. Review this README and the Troubleshooting section.
2. Tail logs: `tail -f logs/app.log`.
3. Run diagnostics: `python3 probe_cameras.py`.
4. If issues persist, gather logs + steps taken and escalate.

---

**Built with ❤️ at Stark Digital Media Services**
