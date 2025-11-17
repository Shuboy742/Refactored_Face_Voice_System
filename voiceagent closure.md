# Voice Agent System - Project Documentation

**Project Name:** AI-Powered Face Recognition & Voice Greeting System
**Repository:** https://github.com/Shuboy742/Refactored_Face_Voice_System
**Document Version:** 1.0
**Date:** November 14, 2025
**Status:** Fully Refactored - Modular Architecture Complete
**Demo Video:** https://drive.google.com/file/d/1FRf_mkeruNz-oEl-wLqRiPapQHdUBSFz/view?usp=sharing

---

## 📋 Project Overview

An intelligent visitor experience platform that combines real-time face recognition, smart voice greetings, responsive UI captions, and daily automation. The system uses YOLOv8 for face detection, FaceNet for embeddings, Pinecone for vector search, and Edge TTS for voice synthesis.

**System Type:** **One-Way Greeting System** - The system detects faces, recognizes them, and greets users with personalized voice messages and captions. The system does **not** accept user voice input or support two-way conversation. All communication is one-way: system → user.

**Core Approach:** Modular Service Architecture with Orchestrator Pattern

The system is built on a plug-and-play service architecture where each component (detection, recognition, greeting, TTS) operates independently and communicates through a central orchestrator. This design enables easy maintenance, testing, and future enhancements.

---

## 1. ✅ Complete Refactoring Status

### **Status: FULLY REFACTORED**

The voice agent system has been **completely refactored** into a modular, service-based architecture. Evidence from the codebase:

#### ✅ **Modular Services Created:**

- `services/face_detection/` - Standalone face detection service
- `services/face_recognition/` - Standalone face recognition service
- `services/greeting_logic/` - Standalone greeting decision service
- `services/text_to_speech/` - Standalone TTS service with provider abstraction
- `orchestrator/pipeline.py` - Central orchestrator coordinating all services

#### ✅ **Legacy Code Wrapped:**

- `model3.py` - Acts as compatibility layer, wrapping new services for existing Flask app
- `smart_camera_and_unknown_tracker.py` - Enhanced with slot-based tracking

#### ✅ **Service Independence:**

- Each service has its own `__init__.py` for clean imports
- Services can be tested independently (see `examples/standalone_*.py`)
- Services communicate through well-defined interfaces (TypedDict, dataclasses)
- No tight coupling between services

#### ✅ **Orchestrator Pattern Implemented:**

- `GreetingSystemOrchestrator` coordinates all services
- Services are injected via constructor (dependency injection)
- Graceful degradation if services fail to initialize

**Conclusion:** The system is **fully refactored** with a clean separation of concerns, modular architecture, and plug-and-play capability.

---

## 2. 📦 Full Explanation of Every Service / Component

### **2.1 Face Detection Service** (`services/face_detection/`)

**What it does:**

- Detects faces in images/video frames using YOLOv8n model
- Returns structured bounding boxes with confidence scores
- Supports fast mode (320×240) and accuracy mode (640×480)

**Why it was created:**

- To separate face detection logic from recognition logic
- Enable independent testing and optimization
- Allow swapping detection models without affecting other components

**Responsibilities:**

- Load and manage YOLOv8n model
- Process images and extract face bounding boxes
- Handle GPU/CPU device selection
- Provide confidence threshold filtering

**Interactions:**

- Used by `GreetingSystemOrchestrator` for frame processing
- Outputs `DetectedFace` objects consumed by `FaceRecognitionService`
- Wrapped by `model3.py` for legacy compatibility

**Plug-and-Play:**
✅ **Yes** - Can be replaced with any detection service implementing the same interface

---

### **2.2 Face Recognition Service** (`services/face_recognition/`)

**What it does:**

- Generates 512-dimensional face embeddings using FaceNet
- Queries Pinecone vector database for similarity matching
- Returns recognition results with name, confidence, and face_id

**Why it was created:**

- Separate recognition logic from detection
- Enable independent vector database management
- Allow embedding model upgrades without breaking detection

**Responsibilities:**

- Generate face embeddings from cropped face images
- Query Pinecone with cosine similarity search
- Manage vector database connections (Pinecone)
- Handle confidence threshold evaluation
- Store and retrieve face metadata

**Interactions:**

- Receives `DetectedFace` from `FaceDetectionService`
- Queries `VectorDatabase` (Pinecone wrapper) for matches
- Outputs `RecognitionResult` to `GreetingService`
- Used by `GreetingSystemOrchestrator`

**Plug-and-Play:**
✅ **Yes** - Vector database can be swapped (Pinecone → Qdrant/Weaviate) via `database.py`

---

### **2.3 Greeting Logic Service** (`services/greeting_logic/`)

**What it does:**

- Decides whether to greet a person based on time slots and history
- Manages greeting text generation (known vs unknown)
- Tracks greeting history per time slot per day

**Why it was created:**

- Centralize greeting decision logic
- Implement time-slot based greeting rules
- Separate business logic from orchestration

**Responsibilities:**

- Determine if person should be greeted (slot-based logic)
- Generate appropriate greeting text based on time of day
- Track greeting history in `data/greeting_tracking.json`
- Manage session timeouts and cleanup
- Handle known employees vs unknown visitors differently

**Interactions:**

- Receives `RecognitionResult` from `FaceRecognitionService`
- Uses `services/greeting_slots.py` helpers for slot management
- Outputs `GreetingDecision` to orchestrator
- Consumed by `GreetingSystemOrchestrator`

**Plug-and-Play:**
✅ **Yes** - Greeting rules can be modified without touching detection/recognition

---

### **2.4 Text-to-Speech Service** (`services/text_to_speech/`)

**What it does:**

- Synthesizes text to speech audio using multiple providers
- Primary: Edge TTS (Microsoft), Fallback: gTTS (Google)
- Manages audio file generation and duration calculation

**Why it was created:**

- Abstract TTS provider implementation
- Enable easy provider switching (Edge TTS ↔ gTTS)
- Centralize audio file management

**Responsibilities:**

- Register and manage TTS providers (Edge TTS, gTTS)
- Synthesize text to audio files (MP3)
- Calculate audio duration for caption syncing
- Handle provider fallback (Edge TTS → gTTS if Edge fails)
- Manage output directory structure (`outputs/voice/YYYY-MM-DD/`)

**Interactions:**

- Receives greeting text from `GreetingService`
- Generates audio files via provider adapters
- Returns `SynthesizedAudio` with file path and duration
- Used by `GreetingSystemOrchestrator` for voice playback

**Plug-and-Play:**
✅ **Yes** - New TTS providers can be added by implementing provider interface in `providers/`

---

### **2.5 Greeting Slots Helper** (`services/greeting_slots.py`)

**What it does:**

- Manages time-slot based greeting tracking
- Persists greeting history to `data/greeting_tracking.json`
- Provides slot checking functions (morning/afternoon/evening/night)

**Why it was created:**

- Separate slot management from greeting service
- Enable reusable slot checking across components
- Simplify greeting tracking persistence

**Responsibilities:**

- Determine current time slot (morning/afternoon/evening/night)
- Check if person should be greeted in current slot
- Mark persons as greeted after successful greeting
- Clean up old tracking data (>7 days)

**Interactions:**

- Used by `GreetingService` for slot-based decisions
- Used by `app.py` camera stream for slot checking
- Persists to JSON file for daily reset

**Plug-and-Play:**
✅ **Yes** - Slot definitions can be modified without affecting other services

---

### **2.6 Smart Camera & Unknown Tracker** (`smart_camera_and_unknown_tracker.py`)

**What it does:**

- Auto-detects and selects camera (USB preferred, fallback to built-in)
- Tracks unknown faces with UUID + embedding similarity
- Manages unknown face photo capture (one per UUID per slot)

**Why it was created:**

- Handle camera initialization complexity
- Implement persistent unknown face tracking
- Prevent duplicate photos for same unknown person

**Responsibilities:**

- Probe and select available camera (respects `.env` override)
- Generate UUIDs for unknown faces
- Compare embeddings using cosine similarity (threshold: 0.85)
- Capture and store unknown face photos
- Manage capture locks (prevent duplicate photos)

**Interactions:**

- Used by `app.py` for camera initialization
- Called during camera stream processing for unknown faces
- Stores photos in `data/unknown_faces/`
- Uses `services/greeting_slots.py` for slot-based capture locks

**Plug-and-Play:**
⚠️ **Partially** - Camera selection is modular, but unknown tracking is tightly integrated with app.py

---

### **2.7 Auto Sync Service** (`services/auto_sync_service.py`)

**What it does:**

- Automatically syncs `enrolled_faces/metadata.json` to Pinecone database
- Runs in background thread, syncs every 30 seconds
- Ensures local metadata and vector database stay in sync

**Why it was created:**

- Prevent metadata drift between local files and Pinecone
- Automate synchronization without manual intervention
- Handle enrollment updates automatically

**Responsibilities:**

- Monitor `metadata.json` for changes
- Upsert face embeddings to Pinecone when metadata changes
- Handle sync errors gracefully
- Log sync operations

**Interactions:**

- Reads from `enrolled_faces/metadata.json`
- Writes to Pinecone via `FaceRecognitionService.database`
- Runs as background daemon thread

**Plug-and-Play:**
✅ **Yes** - Can be enabled/disabled without affecting core functionality

---

### **2.8 Employee Registration Service** (`services/employee_registration.py`)

**What it does:**

- Manages employee registration and metadata
- Provides API for employee CRUD operations
- Handles employee photo uploads

**Why it was created:**

- Separate employee management from face recognition
- Provide structured employee data management
- Enable employee profile management

**Responsibilities:**

- Register new employees with metadata
- Update employee information
- List all employees
- Handle employee photos

**Interactions:**

- Used by Flask API endpoints (`/api/employees/*`)
- Stores data in `enrolled_faces/metadata.json`
- Integrates with face enrollment system

**Plug-and-Play:**
✅ **Yes** - Can be replaced with database-backed employee management

---

### **2.9 Model3 Compatibility Layer** (`model3.py`)

**What it does:**

- Wraps new modular services for legacy Flask app compatibility
- Provides `FaceRecognitionModel` class expected by existing code
- Maintains backward compatibility during refactoring

**Why it was created:**

- Allow gradual migration from monolithic to modular architecture
- Preserve existing Flask app functionality
- Enable testing of new services without breaking old code

**Responsibilities:**

- Wrap `FaceDetectionService` and `FaceRecognitionService`
- Provide `detect_faces()`, `recognize_face()`, `enroll_face()` methods
- Handle batch processing (`process_video()`, `process_image()`)
- Maintain compatibility with existing API endpoints

**Interactions:**

- Used by `app.py` for face recognition operations
- Internally uses `FaceDetectionService` and `FaceRecognitionService`
- Bridges old and new architectures

**Plug-and-Play:**
⚠️ **Temporary** - This is a compatibility layer that can be removed once full migration is complete

---

### **2.10 Flask Application** (`app.py`)

**What it does:**

- Main Flask web server and API endpoints
- Handles camera streaming, face enrollment, media processing
- Manages caption streaming via Server-Sent Events (SSE)
- Coordinates voice greetings through orchestrator

**Why it was created:**

- Provide web interface and REST API
- Handle HTTP requests and responses
- Stream camera feed and captions to frontend

**Responsibilities:**

- Initialize and coordinate all services via orchestrator
- Handle camera start/stop and MJPEG streaming
- Process face enrollment requests
- Stream captions via SSE (`/api/captions/stream`)
- Serve static files and audio files
- Manage caption events and audio playback

**Interactions:**

- Uses `GreetingSystemOrchestrator` for greeting pipeline
- Uses `model3.py` for face recognition operations
- Uses `smart_camera_and_unknown_tracker.py` for camera and unknown tracking
- Sends caption events to frontend via SSE

**Plug-and-Play:**
⚠️ **Partially** - Core Flask functionality is modular, but camera stream logic is tightly integrated

---

## 3. 🎯 Orchestrator Explanation

### **What is the Orchestrator?**

The `GreetingSystemOrchestrator` (located in `orchestrator/pipeline.py`) is a **central coordinator** that composes and coordinates all modular services (detection, recognition, greeting, TTS) into a unified pipeline.

### **Why was it Introduced?**

**Before Refactoring:**

- Monolithic code with tight coupling
- Services directly called each other
- Difficult to test individual components
- Hard to swap implementations

**After Refactoring:**

- Services are independent and testable
- Orchestrator manages service interactions
- Single point of coordination
- Easy to add/remove services

### **How it Coordinates Services**

The orchestrator acts as a **central command center** that manages the entire greeting pipeline. It uses **dependency injection** to receive service instances (or creates them automatically if not provided), ensuring flexibility and testability.

#### **Service Responsibilities:**

1. **Face Detection Service (YOLOv8n)**

   - Scans video frames to locate faces
   - Returns bounding boxes with confidence scores
   - Uses GPU acceleration when available
   - **Tech:** Ultralytics YOLOv8n, OpenCV, PyTorch
2. **Face Recognition Service (FaceNet + Pinecone)**

   - Generates 512-dimensional face embeddings
   - Queries vector database for similarity matching
   - Returns person identity or "Unknown"
   - **Tech:** FaceNet (facenet-pytorch), Pinecone Vector DB, NumPy
3. **Greeting Logic Service**

   - Implements time-slot based greeting rules
   - Tracks greeting history per person per slot
   - Generates appropriate greeting text
   - **Tech:** Python datetime, JSON persistence
4. **Text-to-Speech Service (Edge TTS / gTTS)**

   - Converts greeting text to spoken audio
   - Manages provider fallback (Edge TTS → gTTS)
   - Calculates audio duration for caption syncing
   - **Tech:** Edge TTS (Microsoft), gTTS (Google), mutagen/pydub

#### **Orchestration Workflow:**

```
┌─────────────────────────────────────────────────────────────┐
│           GreetingSystemOrchestrator                        │
│  (Central Coordinator - No Business Logic)                  │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  1. Receive Video Frame            │
        └───────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  2. Face Detection Service        │
        │     • YOLOv8n Model               │
        │     • Returns: Bounding Boxes      │
        │     Tech: Ultralytics, OpenCV      │
        └───────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  3. Face Recognition Service       │
        │     • FaceNet Embeddings          │
        │     • Pinecone Vector Search       │
        │     • Returns: Name + Confidence  │
        │     Tech: FaceNet, Pinecone        │
        └───────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  4. Greeting Logic Service        │
        │     • Check Time Slot             │
        │     • Verify Greeting History     │
        │     • Generate Greeting Text      │
        │     Tech: Python, JSON            │
        └───────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  5. Text-to-Speech Service        │
        │     • Edge TTS (Primary)          │
        │     • gTTS (Fallback)             │
        │     • Generate MP3 Audio          │
        │     Tech: Edge TTS, gTTS          │
        └───────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  6. Return Complete Result        │
        │     • Detection Data              │
        │     • Recognition Data            │
        │     • Greeting Decision           │
        │     • Audio File Path             │
        └───────────────────────────────────┘
```

#### **Key Coordination Principles:**

- **Sequential Pipeline:** Services execute in order (detection → recognition → greeting → TTS)
- **Error Isolation:** If one service fails, others continue working
- **Data Flow:** Each service receives output from previous service as input
- **No Direct Communication:** Services never call each other directly; all communication goes through orchestrator
- **Graceful Degradation:** System continues operating even if optional services (like TTS) fail

### **How it Reduces Complexity**

1. **Single Entry Point:** All services accessed through orchestrator
2. **Error Isolation:** If one service fails, others continue working
3. **Consistent Interface:** All services follow same pattern
4. **Dependency Management:** Orchestrator handles service initialization

### **How Services Communicate Through It**

**Direct Communication (Before):**

```
FaceDetection → FaceRecognition → GreetingService → TTSService
```

**Orchestrated Communication (After):**

```
Orchestrator → FaceDetection
Orchestrator → FaceRecognition (uses detection result)
Orchestrator → GreetingService (uses recognition result)
Orchestrator → TTSService (uses greeting decision)
```

**Benefits:**

- Services don't know about each other
- Easy to add logging/monitoring at orchestrator level
- Can implement caching, retry logic, etc. in orchestrator

### **How it Improves Maintainability**

1. **Single Responsibility:** Each service does one thing well
2. **Easy Testing:** Test services independently, mock in orchestrator
3. **Clear Dependencies:** See all service dependencies in one place
4. **Graceful Degradation:** If TTS fails, detection/recognition still work

### **How it Improves Scalability**

1. **Horizontal Scaling:** Can run services on different machines
2. **Service Replacement:** Swap TTS provider without touching other services
3. **Feature Addition:** Add new service (e.g., emotion detection) without modifying existing ones
4. **Performance Optimization:** Optimize individual services independently

---

## 4. 📁 __init__.py Explanation

### **Why the Project Uses __init__.py Files**

The project uses `__init__.py` files to create **Python packages** and provide clean, organized import structures.

### **Package Structure Example:**

```
services/
├── __init__.py          # Makes 'services' a package
├── face_detection/
│   ├── __init__.py      # Exports FaceDetectionService
│   ├── config.py
│   └── models/
├── face_recognition/
│   ├── __init__.py      # Exports FaceRecognitionService, VectorDatabase
│   ├── config.py
│   ├── database.py
│   └── recognizer.py
└── text_to_speech/
    ├── __init__.py      # Exports TTSService, SynthesizedAudio
    └── providers/
        ├── __init__.py
        ├── edge_tts_provider.py
        └── gtts_provider.py
```

### **How They Help with Package Initialization**

The `__init__.py` files act as **package entry points** that define what other modules can import. For example, in `services/face_recognition/__init__.py`, the file imports key classes from internal modules (like `FaceRecognitionService` from `recognizer.py`, `VectorDatabase` from `database.py`) and explicitly lists them in `__all__` to control the public API.

**Benefits:**

- **Clean Imports:** Instead of navigating deep module paths, developers can simply write `from services.face_recognition import FaceRecognitionService`
- **Hide Implementation Details:** Internal modules like `recognizer.py` and `database.py` remain private; only the main service class is exposed
- **Controlled Exports:** The `__all__` list explicitly defines what's part of the public API, preventing accidental exposure of internal classes

### **How They Help with Import Structure**

**Without `__init__.py`:** Developers must know the exact internal file structure and import directly from submodules, creating long import paths like `from services.face_recognition.recognizer import FaceRecognitionService`. This tightly couples code to the internal organization.

**With `__init__.py`:** Developers import from the package root using shorter, cleaner paths like `from services.face_recognition import FaceRecognitionService`. The package structure becomes an implementation detail that can change without breaking external code.

**Benefits:**

- **Shorter, Cleaner Imports:** Reduces import verbosity and improves code readability
- **Refactoring Safety:** Internal file reorganization (e.g., moving `recognizer.py` to `core/recognizer.py`) doesn't break external code as long as `__init__.py` is updated
- **Clear Public API:** The import structure itself documents what's intended for external use versus internal implementation

### **How They Help with Code Organization**

1. **Logical Grouping:** Related code grouped in packages
2. **Namespace Management:** Prevents naming conflicts
3. **Module Discovery:** Python automatically finds packages
4. **Documentation:** `__init__.py` can contain package-level docstrings

### **How They Keep Services Modular and Plug-and-Play**

The `__init__.py` files enable a **provider pattern** where new implementations can be added without modifying existing code. For example, in the TTS service, the `providers/__init__.py` file exports all available TTS providers (EdgeTTSProvider, GTTSProvider). When a new provider is needed (e.g., Azure TTS), a developer simply:

1. Creates a new file `azure_tts_provider.py` in the `providers/` directory
2. Implements the provider interface (synthesize method)
3. Adds it to the `__init__.py` exports
4. Registers it in `TTSService` initialization

**Benefits:**

- **Zero Breaking Changes:** Existing providers continue working unchanged
- **Automatic Discovery:** The service can enumerate available providers by importing from `providers/`
- **Independent Testing:** Each provider can be unit tested in isolation
- **Easy Replacement:** Providers can be swapped or removed by modifying `__init__.py` without touching service logic
- **Clear Extension Points:** The `providers/` directory structure makes it obvious where to add new implementations

---

## 5. 🛠 Technology / Stack Used

### **Backend Framework**

- **Python 3.8+** - Core programming language
- **Flask** - Web framework for REST API and web interface
- **Flask-CORS** - Cross-origin resource sharing support

### **Computer Vision & Face Recognition**

- **OpenCV (cv2)** - Image processing, camera handling, video I/O
- **YOLOv8n (Ultralytics)** - Face detection model (lightweight, fast)
- **FaceNet (facenet-pytorch)** - Face embedding generation (512-dimensional vectors)
- **PyTorch** - Deep learning framework for models
- **NumPy** - Numerical operations on embeddings and images

### **Vector Database**

- **Pinecone** - Vector database for face embedding storage and similarity search
- **Cosine Similarity** - Matching algorithm for face recognition

### **Text-to-Speech**

- **Edge TTS** - Primary TTS provider (Microsoft Edge TTS API)
  - Voice: `en-IN-NeerjaNeural` (Indian English, female)
- **gTTS (Google Text-to-Speech)** - Fallback TTS provider
- **pygame** - Optional audio playback library (used when available for backend audio playback)
- **mutagen** - Optional audio metadata library for duration calculation (fallback to pydub if unavailable)
- **pydub** - Optional audio processing library for duration calculation (fallback to word-count estimation if unavailable)

### **Data Persistence**

- **JSON Files** - Configuration and tracking data
  - `data/greeting_tracking.json` - Time-slot greeting history
  - `data/unknown_tracking.json` - Unknown face tracking
  - `enrolled_faces/metadata.json` - Employee face metadata
- **File System** - Audio files, face photos, uploaded media

### **Real-Time Communication**

- **Server-Sent Events (SSE)** - Streaming captions to frontend
- **MJPEG Streaming** - Camera feed streaming to browser

### **Architecture Patterns**

- **Orchestrator Pattern** - Central coordinator for services
- **Dependency Injection** - Services injected into orchestrator
- **Provider Pattern** - TTS providers as pluggable components
- **Service Layer Pattern** - Business logic in service classes

### **Development Tools**

- **python-dotenv** - Environment variable management
- **logging** - Structured logging throughout system
- **threading** - Background tasks (audio playback, cleanup)

### **Frontend Technologies** (Referenced in HTML)

- **HTML5 / CSS3 / JavaScript** - Web interface
- **EventSource API** - SSE client for caption streaming
- **MJPEG Streaming** - Camera feed displayed via `<img>` tag with MJPEG stream URL

---

## 6. 🔄 Complete Workflow Explanation

### **Step-by-Step System Workflow**

#### **Phase 1: System Initialization**

1. **Flask App Starts** (`app.py`)

   - Loads environment variables from `.env`
   - Initializes logging
   - Creates necessary directories (`uploads/`, `outputs/`, `data/`)
2. **Service Initialization**

   - `TTSService()` - Registers Edge TTS and gTTS providers
   - `GreetingService()` - Loads greeting tracking history
   - `FaceRecognitionModel()` (via `model3.py`) - Loads YOLOv8n and FaceNet models
   - `GreetingSystemOrchestrator()` - Composes all services
3. **Camera Detection** (`smart_camera_and_unknown_tracker.py`)

   - Probes available cameras (checks `CAMERA_INDEX_OVERRIDE` from `.env`)
   - Tests camera indices: `[2, 1, 3, 4, 5, 0]` (USB preferred, built-in fallback)
   - Selects first working camera
   - Logs camera resolution and FPS
4. **Vector Database Connection**

   - Connects to Pinecone using `PINECONE_API_KEY`
   - Verifies index exists (`face-embeddings`)
   - Loads existing face metadata from `enrolled_faces/metadata.json`

#### **Phase 2: Camera Stream Processing**

5. **User Starts Camera** (via `/api/camera/start`)

   - Opens camera using selected index
   - Sets camera properties (640×480, 30 FPS)
   - Begins MJPEG stream at `/api/camera/stream`
6. **Frame Capture Loop** (every 3 frames for performance)

   - Captures frame from camera
   - Resizes to 320×240 for faster processing (fast mode)
   - Passes frame to orchestrator

#### **Phase 3: Face Detection**

7. **YOLOv8n Detection** (`FaceDetectionService`)
   - Runs YOLOv8n model on frame
   - Detects face bounding boxes with confidence scores
   - Filters by confidence threshold (default: 0.3)
   - Returns structured detection results containing bounding box coordinates (x1, y1, x2, y2), confidence score, and cropped face image array

#### **Phase 4: Face Recognition**

8. **Face Embedding Generation** (`FaceRecognitionService`)

   - Crops face region from frame using bounding box
   - Preprocesses face image (resize, normalize)
   - Passes through FaceNet model
   - Generates 512-dimensional embedding vector
9. **Vector Database Query** (`VectorDatabase` → Pinecone)

   - Queries Pinecone with embedding vector
   - Searches top 5 matches (cosine similarity)
   - Retrieves metadata (name, face_id, confidence_threshold)
10. **Match Evaluation** (`FaceRecognitionService`)

    - Compares query similarity score with per-person confidence threshold
    - If similarity ≥ threshold: **Known Employee** - Returns recognition result with person's name (e.g., "Shubham"), confidence score (e.g., 0.92), and face_id (e.g., "001")
    - If similarity < threshold: **Unknown Visitor** - Returns recognition result with name set to "Unknown", confidence 0.0, and face_id as None

#### **Phase 5: Unknown Face Tracking** (if unknown)

11. **Unknown Face Processing** (`smart_camera_and_unknown_tracker.py`)
    - Generates embedding for unknown face
    - Compares with stored unknown embeddings (cosine similarity ≥ 0.85)
    - If match found: Reuses existing UUID
    - If no match: Generates new UUID (e.g., `unknown_abc123`)
    - Checks capture lock (prevents duplicate photos per slot)
    - If first detection in slot: Captures photo → `data/unknown_faces/{uuid}.jpg`
    - Updates unknown tracking metadata

#### **Phase 6: Greeting Decision**

12. **Slot-Based Greeting Check** (`GreetingService` + `greeting_slots.py`)

    - Determines current time slot:
      - Morning: 06:00 - 12:00
      - Afternoon: 12:00 - 16:00
      - Evening: 16:00 - 20:00
      - Night: 20:00 - 00:00 (midnight)
    - Loads `data/greeting_tracking.json`
    - Checks if person (known face_id or unknown UUID) already greeted in current slot today
    - **Known Employee:**
      - If not greeted: `should_greet = True`
      - If already greeted: `should_greet = False` (skip)
    - **Unknown Visitor:**
      - 4-second confirmation delay (prevents passers-by)
      - If confirmed + not greeted in slot: `should_greet = True`
      - If already greeted: `should_greet = False` (skip)
13. **Greeting Text Generation** (`GreetingService`)

    - **Known Employee:** Generates personalized greeting based on time slot (e.g., "Good morning, Shubham!" for morning slot, "Good afternoon, Shubham!" for afternoon slot)
    - **Unknown Visitor:** Generates welcome message with company information and services offered, also time-slot aware (e.g., "Good afternoon! Welcome to Stark Digital's AI Studio. We offer AI Development, Staff Augmentation, Dedicated Teams, Software Development, Website Development, Frontend Development, Full Stack Development, and QA Automation services, Lets build something amazing together!")

#### **Phase 7: Text-to-Speech Synthesis**

14. **TTS Provider Selection** (`TTSService`)

    - Tries **Edge TTS** first (primary)
      - Uses voice: `en-IN-NeerjaNeural` (from `EDGE_TTS_VOICE` env var)
      - Synthesizes text to MP3
    - If Edge TTS fails: Falls back to **gTTS**
      - Uses language: `en` (English)
      - Synthesizes text to MP3
15. **Audio File Generation**

    - Creates output path in date-organized directory: `outputs/voice/YYYY-MM-DD/tts_TIMESTAMP_UUID.mp3`
    - Saves synthesized audio file to disk
    - Calculates audio duration using optional metadata libraries (`mutagen` or `pydub` if available, otherwise estimates from word count)
    - Returns structured audio result containing success status, provider name (e.g., "edge_tts"), full file path, and duration in seconds (e.g., 5.2 seconds)

#### **Phase 8: Caption Streaming**

16. **Caption Event Generation** (`app.py` → `send_caption_event()`)

    - Creates caption event containing greeting text, event type (either "employee" for known faces or "unknown" for visitors), display duration (enforced minimum 5 seconds, maximum 30 seconds for very long text), and audio file URL path
    - Queues event to internal caption queue for streaming
    - Server-Sent Events stream at `/api/captions/stream` sends event to frontend in real-time
17. **Frontend Caption Display** (`face_recognition_advanced.html`)

    - Receives SSE event via `EventSource`
    - Displays text in speech bubble
    - Loads audio file to get real duration from metadata
    - Updates caption display timeout to match audio duration
    - Auto-hides caption after audio finishes

#### **Phase 9: Audio Playback**

18. **Audio Playback** (if `play_audio=True`)
    - Uses `pygame` library if available (optional dependency) for backend audio playback
    - Plays MP3 file
    - Blocks until playback completes (for synchronous playback)
    - Note: Frontend also plays audio via HTML5 Audio API for caption synchronization

#### **Phase 10: Visual Feedback**

19. **Bounding Box Drawing** (`app.py` → `generate_frames()`)

    - Draws bounding box on frame:
      - **Green** for known faces (confidence ≥ 0.5)
      - **Red** for unknown faces
    - Draws label: `"Name (92%)"` or `"Unknown"`
    - Encodes frame as JPEG
    - Streams to browser via MJPEG
20. **UI Updates**

    - Camera feed updates in real-time
    - Speech bubble shows/hides with captions
    - Response time card shows optimization metrics

#### **Phase 11: Persistence & Cleanup**

21. **Greeting History Update**

    - Marks person as greeted in `data/greeting_tracking.json` with date-based structure: each date contains time slots (morning, afternoon, evening, night), and each slot tracks lists of known face_ids and unknown UUIDs that have been greeted
    - Example structure: Date "2025-11-14" → Slot "afternoon" → Known faces ["001", "005"] and Unknown faces ["unknown_abc123"]
    - This tracking ensures one greeting per person per slot per day
22. **Session Cleanup** (background thread)

    - Runs every 30 seconds
    - Cleans up stale sessions (no detection for 30s)
    - Removes old unknown tracking entries
23. **Midnight Reset** (`scripts/midnight_reset.py` - scheduled via cron at 00:00)

    - Runs automatically at 12:00 AM (midnight) via cron job
    - Resets `data/greeting_tracking.json` (clears all tracking for new day)
    - Clears `data/unknown_tracking.json`
    - Deletes audio files older than 3 days
    - Prunes old `data/unknown_faces/` folders
    - Ensures fresh greeting tracking starts at the beginning of each new day

---

## 7. 📊 Complete System Architecture Flowchart

### **End-to-End System Workflow: Registration to Audio Generation**

This comprehensive flowchart shows the complete system architecture from employee registration through real-time greeting and audio generation.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    PHASE 1: EMPLOYEE REGISTRATION                        │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  User Uploads Employee Photos│
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Validate Image Files          │
                    │  • Check file format          │
                    │  • Verify image quality        │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Face Detection (YOLOv8n)     │
                    │  • Detect faces in photos     │
                    │  • Extract bounding boxes     │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  FaceNet: Generate Embeddings  │
                    │  • 512-dimensional vectors     │
                    │  • One embedding per face      │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Store in Pinecone Database   │
                    │  • Upload embeddings          │
                    │  • Store metadata (name, ID)  │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Save to metadata.json         │
                    │  • Local backup                │
                    │  • Registration complete      │
                    └───────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│              PHASE 2: CAMERA STREAM INITIALIZATION                       │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  User Starts Camera            │
                    │  (via /api/camera/start)       │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Probe Available Cameras       │
                    │  • Test camera indices         │
                    │  • Select working camera       │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Load AI Models                │
                    │  • YOLOv8n (Face Detection)    │
                    │  • FaceNet (Face Recognition)  │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Connect to Pinecone DB        │
                    │  • Verify index exists         │
                    │  • Load face metadata          │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Camera Stream Ready           │
                    │  • MJPEG stream active         │
                    │  • Processing loop starts       │
                    └───────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│           PHASE 3: REAL-TIME FACE PROCESSING (Per Frame)                 │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Capture Video Frame           │
                    │  • Read from camera            │
                    │  • Resize to 320x240 (fast)    │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Face Detection Service       │
                    │  • YOLOv8n Model              │
                    │  • Returns: Bounding Boxes     │
                    │  • Tech: Ultralytics, OpenCV   │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────┐
                    │  Has Faces?   │
                    └───────────────┘
                    │         │
            ┌───────┘         └───────┐
            │                          │
            NO                        YES
            │                          │
            │                          ▼
            │              ┌───────────────────────────────┐
            │              │  Crop Face Region              │
            │              │  • Extract face from frame     │
            │              │  • Add padding                 │
            │              └───────────────────────────────┘
            │                          │
            │                          ▼
            │              ┌───────────────────────────────┐
            │              │  Face Recognition Service     │
            │              │  • FaceNet: Generate Embedding│
            │              │  • Query Pinecone (Top 5)      │
            │              │  • Cosine Similarity       │
            │              │  • Tech: FaceNet, Pinecone    │
            │              └───────────────────────────────┘
            │                          │
            │                          ▼
            │              ┌───────────────────────────────┐
            │              │  Match Evaluation              │
            │              │  • Compare similarity score   │
            │              │  • Check per-person threshold │
            │              └───────────────────────────────┘
            │                          │
            │                          ▼
            │              ┌───────────────────────────────┐
            │              │  Match Found?                  │
            │              └───────────────────────────────┘
            │                          │
            │              ┌───────────┴───────────┐
            │              │                       │
            │              YES                     NO
            │              │                       │
            │              ▼                       ▼
            │  ┌───────────────────┐   ┌───────────────────────────────┐
            │  │ Known Employee   │   │ Unknown Visitor               │
            │  │ • Name: "Shubham"│   │ • Name: "Unknown"             │
            │  │ • Confidence: 0.92│   │ • Compare with stored unknowns│
            │  │ • Face ID: "001"  │   │ • Generate/Reuse UUID        │
            │  └───────────────────┘   │ • Capture photo (if new)      │
            │              │           └───────────────────────────────┘
            │              │                       │
            │              │                       │
            └──────────────┴───────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    PHASE 4: GREETING DECISION                            │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Get Current Time Slot         │
                    │  • Morning: 06:00-12:00        │
                    │  • Afternoon: 12:00-16:00      │
                    │  • Evening: 16:00-20:00        │
                    │  • Night: 20:00-00:00          │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Check Greeting History         │
                    │  • Load greeting_tracking.json │
                    │  • Check if greeted in slot     │
                    │  • Today's date + time slot    │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Already Greeted in Slot?      │
                    └───────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                    YES                             NO
                    │                               │
                    ▼                               ▼
        ┌───────────────────┐       ┌───────────────────────────────┐
        │ Skip Greeting      │       │ Generate Greeting Text        │
        │ • Log skip reason  │       │ • Known: "Good morning, Name!"│
        │ • Continue display │       │ • Unknown: Welcome message     │
        │ • No audio         │       │ • Time-slot aware              │
        └───────────────────┘       └───────────────────────────────┘
                    │                               │
                    │                               ▼
                    │               ┌───────────────────────────────┐
                    │               │ Mark as Greeted in Slot        │
                    │               │ • Update greeting_tracking.json│
                    │               │ • Save to persistent storage   │
                    │               └───────────────────────────────┘
                    │                               │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│              PHASE 5: TEXT-TO-SPEECH SYNTHESIS                            │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Select TTS Provider           │
                    │  • Try Edge TTS first          │
                    │  • Fallback to gTTS if fails   │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Try Edge TTS                  │
                    │  • Voice: en-IN-NeerjaNeural   │
                    │  • Synthesize text to audio    │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Edge TTS Success?             │
                    └───────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                    YES                             NO
                    │                               │
                    ▼                               ▼
        ┌───────────────────┐       ┌───────────────────────────────┐
        │ Save MP3 Audio    │       │ Try gTTS Fallback            │
        │ • outputs/voice/  │       │ • Language: English          │
        │ • YYYY-MM-DD/     │       │ • Synthesize text            │
        │ • tts_*.mp3       │       └───────────────────────────────┘
        └───────────────────┘                       │
                    │                               │
                    │                               ▼
                    │               ┌───────────────────────────────┐
                    │               │ Save MP3 Audio                │
                    │               │ • outputs/voice/YYYY-MM-DD/  │
                    │               │ • tts_*.mp3                   │
                    │               └───────────────────────────────┘
                    │                               │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Calculate Audio Duration      │
                    │  • Use mutagen or pydub        │
                    │  • Fallback: word-count estimate│
                    └───────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│              PHASE 6: CAPTION STREAMING & AUDIO PLAYBACK                  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Send Caption Event (SSE)       │
                    │  • Text: Greeting message       │
                    │  • Duration: Audio length       │
                    │  • Audio URL: File path         │
                    │  • Type: employee/unknown       │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Frontend: Receive via SSE      │
                    │  • EventSource connection      │
                    │  • Display speech bubble        │
                    │  • Load audio for duration     │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Play Audio File               │
                    │  • HTML5 Audio API (frontend)  │
                    │  • pygame (backend, optional)  │
                    │  • Sync with caption display   │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Update Visual Feedback        │
                    │  • Draw bounding box (green/red)│
                    │  • Draw name/confidence label   │
                    │  • Encode frame as JPEG        │
                    │  • Stream MJPEG to browser     │
                    └───────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Continue to Next Frame        │
                    │  • Loop back to capture        │
                    │  • Process every 3rd frame     │
                    └───────────────────────────────┘
                                    │
                                    └───────────────┐
                                                    │
                                    ┌───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  Midnight Reset (00:00)        │
                    │  • Clear greeting_tracking.json│
                    │  • Clear unknown_tracking.json │
                    │  • Delete old audio files      │
                    │  • Prune old face folders      │
                    └───────────────────────────────┘
```

### **Complete System Workflow Explanation**

#### **Phase 1: Employee Registration (One-Time Setup)**

1. **Photo Upload**: User uploads employee photos through the web interface
2. **Face Detection**: YOLOv8n detects faces in uploaded images
3. **Embedding Generation**: FaceNet creates 512-dimensional face embeddings
4. **Database Storage**: Embeddings stored in Pinecone vector database with metadata
5. **Local Backup**: Metadata saved to `enrolled_faces/metadata.json` for redundancy

**Result**: Employee face is registered and can be recognized in real-time

#### **Phase 2: Camera Stream Initialization (System Startup)**

1. **Camera Selection**: System probes available cameras and selects working one
2. **Model Loading**: YOLOv8n and FaceNet models loaded into memory
3. **Database Connection**: Connects to Pinecone and loads existing face metadata
4. **Stream Activation**: MJPEG stream starts at `/api/camera/stream`

**Result**: System ready to process video frames in real-time

#### **Phase 3: Real-Time Face Processing (Continuous Loop)**

1. **Frame Capture**: Camera captures video frame, resized to 320×240 for speed
2. **Face Detection**: YOLOv8n detects faces and returns bounding boxes
3. **Face Cropping**: Face region extracted from frame with padding
4. **Embedding Generation**: FaceNet generates 512D embedding from cropped face
5. **Vector Search**: Pinecone queried with embedding (top 5 matches, cosine similarity)
6. **Match Evaluation**: Similarity score compared with per-person confidence threshold
7. **Classification**: Face classified as "Known Employee" or "Unknown Visitor"

**Result**: Person identified (or marked as unknown) with confidence score

#### **Phase 4: Greeting Decision (Slot-Based Logic)**

1. **Time Slot Determination**: Current time checked against slot definitions
2. **History Check**: `greeting_tracking.json` loaded to check if person already greeted
3. **Slot Verification**: Checks if person greeted in current slot today
4. **Decision Making**:
   - **If already greeted**: Skip greeting, log reason, continue visual display
   - **If not greeted**: Generate greeting text based on time slot and person type
5. **Tracking Update**: Person marked as greeted in current slot for today

**Result**: Greeting decision made (greet or skip) with appropriate text

#### **Phase 5: Text-to-Speech Synthesis (Audio Generation)**

1. **Provider Selection**: Tries Edge TTS first (primary), falls back to gTTS if needed
2. **Audio Synthesis**: Text converted to speech using selected provider
3. **File Storage**: MP3 saved to `outputs/voice/YYYY-MM-DD/tts_TIMESTAMP_UUID.mp3`
4. **Duration Calculation**: Audio duration extracted using metadata libraries or estimated

**Result**: Audio file generated and ready for playback

#### **Phase 6: Caption Streaming & Audio Playback (User Feedback)**

1. **Caption Event**: Server-Sent Event (SSE) sent to frontend with greeting text and duration
2. **Frontend Display**: Speech bubble appears on UI with greeting text
3. **Audio Playback**: Audio file played via HTML5 Audio API (frontend) or pygame (backend)
4. **Visual Feedback**: Bounding box drawn on video frame (green for known, red for unknown)
5. **Frame Streaming**: Updated frame encoded as JPEG and streamed to browser via MJPEG

**Result**: User sees greeting text and hears audio, with visual face recognition feedback

#### **Continuous Loop & Maintenance**

- **Frame Processing**: System continues processing frames (every 3rd frame for performance)
- **Midnight Reset**: Cron job runs at 00:00 to clear tracking data and old files
- **Session Cleanup**: Background thread cleans stale sessions every 30 seconds

### **Key Architecture Principles**

1. **Sequential Pipeline**: Services execute in strict order (detection → recognition → greeting → TTS)
2. **Service Independence**: Each service is independent and can be tested/replaced separately
3. **Error Isolation**: If one service fails, others continue working
4. **Data Flow**: Each service receives output from previous service as input
5. **Orchestrator Coordination**: All services coordinated through `GreetingSystemOrchestrator`
6. **Graceful Degradation**: System continues operating even if optional services (like TTS) fail

---

## 8. ✅ Summary

### **What's Complete:**

✅ **Fully Refactored Architecture:**

- Modular services (detection, recognition, greeting, TTS)
- Orchestrator pattern for service coordination
- Plug-and-play provider system
- Clean separation of concerns

✅ **Core Features:**

- Real-time face detection (YOLOv8n)
- Face recognition (FaceNet + Pinecone)
- Time-slot based greeting system
- Edge TTS with gTTS fallback
- SSE caption streaming
- Unknown face tracking with UUID persistence

✅ **Service Independence:**

- Each service can be tested independently
- Services communicate through well-defined interfaces
- Easy to swap implementations (TTS providers, vector DB)

✅ **Documentation:**

- Comprehensive service documentation
- Workflow explanation
- Architecture diagrams
- Technology stack documentation

### **Key Achievements:**

1. **Modularity:** System is fully modular with plug-and-play services
2. **Maintainability:** Clear separation of concerns, easy to modify
3. **Scalability:** Services can be optimized/replaced independently
4. **Testability:** Each service can be unit tested in isolation
5. **Extensibility:** New features can be added as new services

---

**Document Prepared By:** Shubham Kamble 
**Last Updated:** November 14, 2025
**Version:** 1.0
**Repository:** https://github.com/Shuboy742/Refactored_Face_Voice_System
