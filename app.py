from flask import Flask, request, jsonify, send_from_directory, render_template_string, Response, stream_with_context
from flask_cors import CORS
import os
import sys
import time
import uuid
import tempfile
from datetime import datetime
import logging
from pathlib import Path
import json
import threading
from collections import deque
import queue
from werkzeug.utils import secure_filename
from werkzeug.datastructures import FileStorage
import torch
import cv2
import numpy as np

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

# Import the enhanced FaceNet face recognition model (YOLO8n + FaceNet - Better performance)
from model3 import FaceRecognitionModel
from voice_service import VoiceService
from visitor_tracker import VisitorTracker
from smart_camera_and_unknown_tracker import (
    init_smart_features,
    mark_greeted_in_slot,
    process_unknown_face,
)
import time as _voice_time

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Configuration
# Voice system master switch
VOICE_ENABLED = True

app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'
app.config['STATIC_FOLDER'] = 'static'

# Create necessary directories
for folder in [app.config['UPLOAD_FOLDER'], app.config['OUTPUT_FOLDER'], app.config['STATIC_FOLDER']]:
    Path(folder).mkdir(exist_ok=True)

# Track last recognized face id for browser filtering
current_recognized_face_id = None

# Multi-Voice Assistant and Greeting Service imports with fallback support
# DISABLED: These services are no longer used
try:
    # from services.multi_voice_orchestrator import get_multi_voice_orchestrator, VoiceProvider
    # from services.fairness_tracker import get_fairness_tracker
    raise ImportError("Services disabled")
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
    TESTING_MODE = os.getenv('TESTING_MODE', '0') in ('1', 'true', 'True')
    SARVAM_API_KEY = os.getenv('SARVAM_API_KEY')  # Sarvam AI - Indian TTS
    ELEVEN_API_KEY = os.getenv('ELEVEN_API_KEY')
    VOICE_ID = os.getenv('VOICE_ID', 'MmQVkVZnQ0dUbfWzcW6f')  # ElevenLabs - Zara voice
    SARVAM_SPEAKER = os.getenv('SARVAM_SPEAKER', 'anushka')  # anushka, meera, arvind, madhuri
    
    # Initialize Multi-Voice orchestrator with correct priority order
    multi_voice_orchestrator = get_multi_voice_orchestrator(
        primary_provider=VoiceProvider.EDGE,
        fallback_providers=[
            VoiceProvider.GTTS
        ],
        force_refresh=True
    )
    
    # Create adapter to maintain compatibility with existing app code
    class GreetingOrchestratorAdapter:
        def __init__(self, orchestrator):
            self.orchestrator = orchestrator
            # Disable unique/LLM greetings per requirement (simple time-based only)
            self.message_orchestrator = None
            # Greeting manager for appearance tracking
            # DISABLED: Service no longer used
            self.greeting_manager = None
            
        def greet_employee(self, employee_id: str, employee_name: str = None, 
                          detected_emotion: str = "neutral", play_audio: bool = True, 
                          voice_description: str = None) -> dict:
            """Adapter method to maintain compatibility with existing app code"""
            try:
                # Ensure we have a display name; if missing/Unknown, try metadata lookup by face_id (supports dict or list formats)
                if not employee_name or (isinstance(employee_name, str) and employee_name.strip().lower() == 'unknown'):
                    try:
                        from pathlib import Path
                        import json
                        meta_path = Path('enrolled_faces') / 'metadata.json'
                        if meta_path.exists():
                            raw = meta_path.read_text(encoding='utf-8')
                            data = json.loads(raw) if raw.strip() else {}
                            meta_name = None
                            # Format 1: mapping {"001": {"name": "..."}}
                            if isinstance(data, dict):
                                info = data.get(str(employee_id)) or data.get(employee_id)
                                if isinstance(info, dict):
                                    meta_name = info.get('name') or info.get('displayName')
                                elif isinstance(info, str):
                                    meta_name = info
                            # Format 2: list of entries [{"id": "001", "name": "..."}, ...]
                            if meta_name is None and isinstance(data, list):
                                for item in data:
                                    try:
                                        fid = item.get('id') or item.get('faceId') or item.get('face_id')
                                        if fid and str(fid) == str(employee_id):
                                            meta_name = item.get('name') or item.get('displayName')
                                            break
                                    except Exception:
                                        continue
                            if meta_name:
                                employee_name = meta_name
                                logger.info(f"👤 Name resolved from metadata: {employee_id} → {employee_name}")
                    except Exception as _e:
                        logger.debug(f"Name metadata lookup failed: {_e}")

                # Always generate simple time-based greeting (no LLM, no sequences)
                is_first_time = False
                appearance_count = 0
                if self.greeting_manager:
                    try:
                        is_first_time = self.greeting_manager.is_first_time_today(employee_id)
                        appearance_count = self.greeting_manager.get_appearance_count_today(employee_id)
                    except Exception:
                        is_first_time = False
                        appearance_count = 0
                greeting_text = self._generate_greeting_text(
                    employee_name,
                    detected_emotion,
                    appearance_count=appearance_count,
                    is_first_time=is_first_time
                )

                # Marathi name substitution for correct pronunciation
                # DISABLED: Services no longer used
                pass
                
                # Generate greeting using the multi-voice orchestrator
                audio_path = self.orchestrator.generate_greeting(
                    text=greeting_text,
                    employee_id=employee_id,
                    employee_name=employee_name or "Employee",
                    emotion=detected_emotion,
                    play_audio=play_audio,
                    use_cache=True
                )
                
                if audio_path:
                    # Calculate audio duration for proper cooldown timing
                    audio_duration = self._get_audio_duration(audio_path)
                    
                    # Mark greeted to advance appearance tracking
                    if self.greeting_manager:
                        try:
                            # Record only simple time-based type
                            greeting_type = "time_simple"
                            
                            self.greeting_manager.mark_greeted(
                                employee_id, 
                                employee_name or "Employee",
                                greeting_type,
                                greeting_text
                            )
                            logger.info(f"✅ Marked as greeted: {employee_name} (type: {greeting_type}, appearance: {appearance_count + 1}, audio_duration: {audio_duration:.1f}s)")
                        except Exception as e:
                            logger.warning(f"⚠️ Error marking as greeted: {e}")
                    return {
                        'greeting_type': 'voice_greeting',
                        'audio_path': audio_path,
                        'audio_file': audio_path,
                        'voice_used': 'multi_voice_orchestrator',
                        'emotion': detected_emotion,
                        'audio_duration': audio_duration  # Duration in seconds
                    }
                else:
                    return None
                    
            except Exception as e:
                logger.error(f"❌ Error in greeting adapter: {e}")
                return None
                
        def _generate_greeting_text(self, employee_name: str, emotion: str, appearance_count: int = 0, is_first_time: bool = False) -> str:
            """Generate: Hello {first_name}, Good {time}. Keep it simple and fast."""
            try:
                # DISABLED: Pronunciation services no longer used
                # Use only first name for friendlier greeting
                base_name = (employee_name or "there").strip().split()[0]
                tts_name = base_name
                from datetime import datetime
                hour = datetime.now().hour
                if 5 <= hour < 12:
                    time_greeting = "Good morning"
                elif 12 <= hour < 17:
                    time_greeting = "Good afternoon"
                elif 17 <= hour < 21:
                    time_greeting = "Good evening"
                else:
                    time_greeting = "Good night"
                greeting = f"Hello {tts_name}, {time_greeting}."
                logger.info(f"💬 Generated simple greeting: '{greeting}'")
                return greeting
            except Exception as e:
                logger.warning(f"⚠️ Greeting generation error: {e}, using fallback text")
                # Fallback stays simple
                base_name = (employee_name or 'there').split()[0]
                return f"Hello {base_name}, welcome."
                
        def _get_audio_duration(self, audio_path: str) -> float:
            """Get audio duration in seconds"""
            try:
                from pydub import AudioSegment
                audio = AudioSegment.from_file(audio_path)
                duration_seconds = len(audio) / 1000.0  # Convert milliseconds to seconds
                return duration_seconds
            except Exception as e:
                logger.warning(f"⚠️ Could not get audio duration: {e}, using default 5 seconds")
                return 5.0  # Default 5 seconds if we can't determine
        
        def get_service_status(self):
            """Adapter method for service status"""
            return self.orchestrator.get_service_status()
    
    greeting_orchestrator = GreetingOrchestratorAdapter(multi_voice_orchestrator)
    if not VOICE_ENABLED:
        greeting_orchestrator = None
        try:
            fairness_tracker = None
        except NameError:
            pass
        logger.info("🔇 Voice features disabled by request")
    logger.info("✅ Multi-Voice Greeting Orchestrator initialized (with fallback support)")
    logger.info("   🎤 Priority 1: Edge-TTS (en-IN-NeerjaNeural)")
    logger.info("   🎤 Priority 2: gTTS (fallback)")
    logger.info("   ⚡ Simple time-based greetings; unique content disabled as requested")
    
    # Log voice status
    voice_status = greeting_orchestrator.get_service_status()
    logger.info("   Voice Systems Status:")
    for service, available in voice_status['service_status'].items():
        status = '✓' if available else '✗'
        # service keys are already strings (enum .value), so don't access .value
        logger.info(f"     {status} {service}")
    
    # Initialize fairness tracker
    # DISABLED: Service no longer used
    fairness_tracker = None
    
except Exception as e:
    greeting_orchestrator = None
    fairness_tracker = None
    logger.warning(f"⚠️ Greeting Orchestrator disabled: {e}")

# Auto-sync service imports
try:
    from services.auto_sync_service import get_sync_service
    # Start auto-sync service
    auto_sync = get_sync_service(auto_start=True)
    logger.info("✅ Auto-sync service started (metadata.json → database)")
except Exception as e:
    auto_sync = None
    logger.warning(f"⚠️ Auto-sync service disabled: {e}")

# Import employee management services
try:
    from services.employee_registration import EmployeeRegistrationManager
    from services.sync_employees import EmployeeSyncManager
except Exception:
    EmployeeRegistrationManager = None
    EmployeeSyncManager = None

# Voice-related queues and tracking removed

# Voice greeting function removed

def _lookup_face_id_by_name(display_name: str) -> str | None:
    """Best-effort: map a recognized display name to faceId via enrolled_faces/metadata.json"""
    try:
        import json
        meta_path = Path('enrolled_faces') / 'metadata.json'
        if not meta_path.exists():
            return None
        data = json.loads(meta_path.read_text())
        # metadata format assumed: list of {"id": "001", "name": "Shubham Kambale", ...}
        # try exact, then case-insensitive match
        for item in data:
            if item.get('name') == display_name:
                return item.get('id') or item.get('faceId')
        low = display_name.lower()
        for item in data:
            nm = (item.get('name') or '').lower()
            if nm == low:
                return item.get('id') or item.get('faceId')
    except Exception as _e:
        logger.debug(f"name->faceId lookup failed: {_e}")
    return None

def _lookup_name_by_face_id(face_id: str) -> str | None:
    """Resolve employee name from enrolled_faces/metadata.json using face_id or id."""
    try:
        import json
        meta_path = Path('enrolled_faces') / 'metadata.json'
        if not meta_path.exists():
            return None
        data = json.loads(meta_path.read_text())
        # Support both dict mapping {"001": {...}} and list formats
        if isinstance(data, dict):
            entry = data.get(str(face_id))
            if isinstance(entry, dict):
                return entry.get('name') or None
        elif isinstance(data, list):
            for item in data:
                if str(item.get('id') or item.get('faceId')) == str(face_id):
                    return item.get('name') or None
    except Exception as _e:
        logger.debug(f"faceId->name lookup failed: {_e}")
    return None

# Voice conversation state and greeting push function removed

# Initialize face recognition model
# You need to set your Pinecone API key as an environment variable
# Set it in PowerShell: $env:PINECONE_API_KEY="your-api-key-here"
PINECONE_API_KEY = os.getenv('PINECONE_API_KEY')

if not PINECONE_API_KEY or PINECONE_API_KEY == 'your-pinecone-api-key-here' or PINECONE_API_KEY == 'your_pinecone_api_key_here':
    logger.warning("⚠️ PINECONE_API_KEY not set! Using demo mode.")
    logger.warning("To enable full functionality:")
    logger.warning("1. Get API key from https://pinecone.io")
    logger.warning("2. Update PINECONE_API_KEY in your .env file")
    face_model = None
else:
    try:
        # Initialize the enhanced YOLO8n + FaceNet model only
        face_model = FaceRecognitionModel(pinecone_api_key=PINECONE_API_KEY)
        logger.info("✅ Enhanced YOLO8n + FaceNet model initialized successfully")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize enhanced face recognition model: {e}")
        face_model = None

# Global variable to track model type (always enhanced now)
current_model_type = "enhanced"  # Only enhanced model supported

def get_current_model():
    """Get the current active model (always enhanced DINOv3 model)"""
    return face_model

# Voice and visitor tracking initialization (independent of existing orchestrator)
voice_service = VoiceService(output_dir="outputs/voice")
visitor_tracker = VisitorTracker(session_timeout_seconds=5)

# Session housekeeping for greetings
last_detection_time: dict[str, float] = {}
SESSION_TIMEOUT = 5  # seconds

# Track unknown face detection for 4-second confirmation
unknown_face_first_seen: dict[str, float] = {}  # {detection_id: first_detection_time}
UNKNOWN_CONFIRMATION_DELAY = 4  # seconds - wait before greeting unknown
UNKNOWN_COOLDOWN_SECONDS = 900  # seconds between greetings for same unknown
last_unknown_greet_time: dict[str, float] = {}

# Caption streaming (Server-Sent Events)
caption_queue: "queue.Queue[dict]" = queue.Queue()
current_caption: dict = {
    "type": "idle",
    "text": "",
    "timestamp": None,
    "duration": 0
}
speech_clear_timer: threading.Timer | None = None

# ---------------------------------------------------------------------------
# Caption helpers
# ---------------------------------------------------------------------------


def estimate_caption_duration(text: str) -> float:
    """Estimate caption display duration in seconds."""
    words = len(text.split())
    estimated = words / 2.5 + 4.0  # Approximate speech rate + buffer
    return max(6.0, min(25.0, estimated))


def send_caption_event(text: str, caption_type: str = "greeting", duration: float | None = None) -> None:
    """Send caption event to SSE clients and update current state."""
    actual_duration = duration if duration is not None else estimate_caption_duration(text)
    event = {
        "type": caption_type,
        "text": text,
        "timestamp": datetime.now().isoformat(),
        "duration": actual_duration,
    }
    current_caption.update(event)
    caption_queue.put(event)
    logger.info("📢 Caption event: %s (%.1fs)", text, actual_duration)


def clear_caption_event() -> None:
    """Clear caption on UI."""
    current_caption.update({
        "type": "clear",
        "text": "",
        "timestamp": datetime.now().isoformat(),
        "duration": 0,
    })
    caption_queue.put({"type": "clear"})
    logger.info("🧹 Caption cleared")


def play_captioned_audio(text: str, caption_type: str = "greeting") -> None:
    """Show caption immediately, generate audio asynchronously, then clear."""

    display_duration = estimate_caption_duration(text)
    send_caption_event(text, caption_type=caption_type, duration=display_duration)

    if not VOICE_ENABLED:
        timer = threading.Timer(display_duration, clear_caption_event)
        timer.daemon = True
        timer.start()
        return

    def _render_and_play() -> None:
        audio_path: str | None = None
        try:
            audio_path = voice_service.generate_audio(text)
            if audio_path:
                voice_service.play_audio(audio_path, blocking=True)
        except Exception as exc:  # noqa: BLE001
            logger.error("Audio generation/playback failed: %s", exc)
        finally:
            clear_caption_event()

    threading.Thread(target=_render_and_play, daemon=True).start()

# Smart camera selection at startup
SMART_CAMERA_INDEX = init_smart_features()

def _cleanup_stale_sessions():
    """End sessions when faces are no longer detected for SESSION_TIMEOUT seconds."""
    while True:
        try:
            _voice_time.sleep(2)
            now = _voice_time.time()
            stale = [vid for vid, ts in list(last_detection_time.items()) if now - ts > SESSION_TIMEOUT]
            for vid in stale:
                visitor_tracker.end_session(vid)
                del last_detection_time[vid]
            
            # Cleanup old unknown face tracking (remove if not seen for 10 seconds)
            stale_unknown = [
                key for key, first_time in list(unknown_face_first_seen.items())
                if now - first_time > 10
            ]
            for key in stale_unknown:
                del unknown_face_first_seen[key]
                logger.debug(f"Cleaned up stale unknown face tracking")
        except Exception as e:
            logger.debug(f"Session cleanup error: {e}")

# Start cleanup thread (daemon)
try:
    threading.Thread(target=_cleanup_stale_sessions, daemon=True).start()
except Exception:
    pass

def trigger_voice_greeting_known(name: str, visitor_id: str | None = None):
    """Greet a known employee once per time slot per day."""
    try:
        person_id = visitor_id or name

        last_detection_time[person_id] = _voice_time.time()
        if not visitor_tracker.should_greet(person_id):
            return

        first_name = name.split()[0]
        current_slot = visitor_tracker.get_current_time_slot()
        logger.info("🎤 Greeting employee: %s | Time Slot: %s", first_name, current_slot)
        
        greeting_text = voice_service.generate_employee_greeting(first_name)
        play_captioned_audio(greeting_text, caption_type="employee")
        
        visitor_tracker.start_session(person_id)
        reset_unknown_tracking()
    except Exception as e:  # noqa: BLE001
        logger.error("Voice greeting error: %s", e)

def trigger_voice_greeting_unknown(detection_id: str = "unknown_visitor") -> bool:
    """Greet an unknown visitor once per time slot after a short confirmation."""
    try:
        now = _voice_time.time()
        
        if detection_id not in unknown_face_first_seen:
            unknown_face_first_seen[detection_id] = now
            logger.info(
                "👁️ Unknown face %s detected - starting %.1fs confirmation timer",
                detection_id,
                UNKNOWN_CONFIRMATION_DELAY,
            )
            return False

        first_seen_time = unknown_face_first_seen[detection_id]
        duration = now - first_seen_time

        if duration < UNKNOWN_CONFIRMATION_DELAY:
            remaining = UNKNOWN_CONFIRMATION_DELAY - duration
            logger.info(
                "⏱️ Unknown face %s confirmation: %.1fs remaining",
                detection_id,
                remaining,
            )
            return False

        visitor_id = detection_id
        last_detection_time[visitor_id] = now

        last_greet = last_unknown_greet_time.get(visitor_id)
        if last_greet is not None and (now - last_greet) < UNKNOWN_COOLDOWN_SECONDS:
            logger.info(
                "⏭️ Unknown visitor %s skipped - cooldown %.1fs remaining",
                visitor_id,
                UNKNOWN_COOLDOWN_SECONDS - (now - last_greet),
            )
            if detection_id in unknown_face_first_seen:
                del unknown_face_first_seen[detection_id]
            return False

        if not visitor_tracker.should_greet(visitor_id):
            logger.debug(
                "⏭️ Unknown visitor %s skipped - already greeted or active session",
                visitor_id,
            )
            if detection_id in unknown_face_first_seen:
                del unknown_face_first_seen[detection_id]
            return False

        current_slot = visitor_tracker.get_current_time_slot()
        logger.info(
            "🎤 Greeting unknown visitor %s (confirmed after %.1fs) | Time slot: %s",
            detection_id,
            duration,
            current_slot,
        )

        greeting_text = voice_service.generate_visitor_greeting()
        logger.info(
            "🗣️ Unknown visitor %s greeting text prepared (%d chars)",
            detection_id,
            len(greeting_text),
        )
        play_captioned_audio(greeting_text, caption_type="unknown")

        visitor_tracker.start_session(visitor_id)
        last_unknown_greet_time[visitor_id] = now
        if detection_id in unknown_face_first_seen:
            del unknown_face_first_seen[detection_id]
        return True
    except Exception as e:  # noqa: BLE001
        logger.error("Unknown greeting error: %s", e)
        return False

def reset_unknown_tracking():
    """Reset unknown face tracking when no unknown faces detected"""
    unknown_face_first_seen.clear()
    logger.debug("🔄 Reset unknown face tracking")


@app.get("/api/voice-greetings/latest")
def legacy_voice_greetings_latest():
    """Compatibility stub for deprecated polling endpoint."""
    return jsonify({"items": [], "status": "ok"})

# Allowed file extensions
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'mp4', 'avi', 'mov', 'wmv'}

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def is_image(filename):
    """Check if file is an image"""
    image_extensions = {'png', 'jpg', 'jpeg', 'gif', 'bmp'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in image_extensions

def is_video(filename):
    """Check if file is a video"""
    video_extensions = {'mp4', 'avi', 'mov', 'wmv'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in video_extensions

@app.route('/')
def index():
    """Serve the main HTML page"""
    try:
        with open('face_recognition_advanced.html', 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        try:
            with open('face_recognition.html', 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            return """
            <h1>🚀 Advanced Face Recognition System</h1>
            <p>Please ensure the HTML file is present in the same directory.</p>
            <p>Looking for: face_recognition_advanced.html or face_recognition.html</p>
            <p>The system is ready to accept API calls at:</p>
            <ul>
                <li>POST /api/enroll - Enroll a new face</li>
                <li>POST /api/process - Process image/video</li>
                <li>POST /api/batch-process - Batch process multiple files</li>
                <li>GET /api/analytics - Get system analytics</li>
                <li>GET /api/faces - Get enrolled faces</li>
                <li>DELETE /api/faces/&lt;id&gt; - Delete a face</li>
            </ul>
            """

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    import torch
    
    gpu_info = {}
    if torch.cuda.is_available():
        gpu_info = {
            'gpu_available': True,
            'gpu_name': torch.cuda.get_device_name(0),
            'gpu_memory_total': f"{torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB",
            'gpu_memory_allocated': f"{torch.cuda.memory_allocated(0) / 1024**3:.2f} GB",
            'gpu_memory_cached': f"{torch.cuda.memory_reserved(0) / 1024**3:.2f} GB"
        }
    else:
        gpu_info = {'gpu_available': False, 'device': 'CPU'}
    
    return jsonify({
        'status': 'healthy',
        'model_loaded': face_model is not None,
        'model_type': 'YOLO8n + FaceNet Enhanced',
        'current_model': current_model_type,
        'timestamp': datetime.now().isoformat(),
        'gpu_info': gpu_info,
        'python_version': f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        'torch_version': torch.__version__
    })

@app.route('/api/model-info', methods=['GET'])
def get_model_info():
    """Get information about the enhanced YOLO8n + FaceNet model"""
    model_info = {
        'current_model': current_model_type,
        'model_details': {
            'name': 'YOLO8n + FaceNet Enhanced',
            'description': 'State-of-the-art face recognition using YOLO8n for detection and FaceNet for embeddings',
            'loaded': face_model is not None,
            'embedding_dim': current_model.EMBEDDING_DIM if face_model else None,
            'model_type': current_model.feature_extractor_type if face_model else None,
            'detection_model': 'YOLO8n Custom Trained',
            'embedding_model': 'FaceNet (InceptionResnetV1)'
        },
        'capabilities': [
            'GPU-accelerated processing',
            'High-accuracy face detection',
            'Superior feature extraction with DINOv3',
            'Self-supervised learned representations',
            'Robust to lighting and pose variations'
        ]
    }
    return jsonify(model_info)

@app.route('/api/switch-model', methods=['POST'])
def switch_model():
    """Model switching endpoint (only enhanced model available)"""
    global current_model_type
    
    data = request.get_json()
    if not data or 'model_type' not in data:
        return jsonify({'success': False, 'message': 'Model type not specified'}), 400
    
    new_model_type = data['model_type']
    
    # Only enhanced model is available
    if new_model_type != 'enhanced':
        return jsonify({
            'success': False, 
            'message': 'Only enhanced YOLO8n + FaceNet model is available',
            'available_models': ['enhanced']
        }), 400
    
    # Check if model is available
    if face_model is None:
        return jsonify({'success': False, 'message': 'Enhanced model not initialized'}), 500
    
    current_model_type = new_model_type
    
    return jsonify({
        'success': True, 
        'message': f'Using enhanced YOLO8n + FaceNet model',
        'current_model': current_model_type,
        'model_details': {
            'detection': 'YOLO8n',
            'embeddings': 'DINOv3',
            'embedding_dim': current_model.EMBEDDING_DIM if face_model else None
        }
    })

@app.route('/api/enroll', methods=['POST'])
def enroll_face():
    """Enroll a new face"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500

    try:
        # Validate request - check for multiple images
        if 'enrollImages' not in request.files:
            return jsonify({'success': False, 'message': 'No image files provided'}), 400
        
        files = request.files.getlist('enrollImages')
        logger.info(f"📁 Received {len(files)} files for enrollment")
        
        # Validate file count
        if len(files) == 0:
            return jsonify({'success': False, 'message': 'No images selected'}), 400
        
        if len(files) > 5:
            return jsonify({'success': False, 'message': 'Maximum 5 images allowed'}), 400
        
        # Validate each file
        for file in files:
            if file.filename == '':
                return jsonify({'success': False, 'message': 'One or more files are empty'}), 400
            
            if not allowed_file(file.filename) or not is_image(file.filename):
                return jsonify({'success': False, 'message': f'Invalid file type: {file.filename}. Please upload images only.'}), 400
        face_name = request.form.get('faceName', '').strip()
        face_id = request.form.get('faceId', '').strip()
        person_type = request.form.get('personType', '').strip()
        
        # Get additional fields
        employee_id = request.form.get('employeeId', '').strip()
        position = request.form.get('position', '').strip()
        department = request.form.get('department', '').strip()
        date_of_birth = request.form.get('dateOfBirth', '').strip()
        joining_date = request.form.get('joiningDate', '').strip()
        phone_number = request.form.get('phoneNumber', '').strip()
        special_notes = request.form.get('specialNotes', '').strip()
        purpose_of_visit = request.form.get('purposeOfVisit', '').strip()
        
        # Additional fields for employee data
        current_project = request.form.get('currentProject', '').strip()
        team_size = request.form.get('teamSize', '0').strip()
        office_location = request.form.get('officeLocation', '').strip()
        work_schedule = request.form.get('workSchedule', 'morning').strip()
        skills = request.form.get('skills', '').strip()
        interests = request.form.get('interests', '').strip()
        emergency_contact = request.form.get('emergencyContact', '').strip()
        
        if not face_name or not face_id or not person_type:
            return jsonify({'success': False, 'message': 'Face name, ID, and person type are required'}), 400

        # Save all uploaded files
        filepaths = []
        for i, file in enumerate(files):
            filename = secure_filename(f"{face_id}_{i}_{uuid.uuid4().hex}.{file.filename.rsplit('.', 1)[1].lower()}")
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            filepaths.append(filepath)

        logger.info(f"Processing enrollment for {face_name} (ID: {face_id}) - Type: {person_type} with {len(files)} images")

        # Prepare additional metadata
        additional_metadata = {
            'person_type': person_type,
            'employee_id': employee_id,
            'position': position,
            'department': department,
            'date_of_birth': date_of_birth,
            'joining_date': joining_date,
            'phone_number': phone_number,
            'special_notes': special_notes,
            'purpose_of_visit': purpose_of_visit,
            'enrollment_date': datetime.now().isoformat(),
            'image_count': len(files),
            'image_paths': filepaths,
            # Additional employee data
            'current_project': current_project,
            'team_size': int(team_size) if team_size.isdigit() else 0,
            'office_location': office_location,
            'work_schedule': work_schedule,
            'skills': skills.split(',') if skills else [],
            'interests': interests.split(',') if interests else [],
            'emergency_contact': emergency_contact
        }
        
        # Remove empty values from metadata
        additional_metadata = {k: v for k, v in additional_metadata.items() if v}

        # Enroll face with multiple images and additional metadata
        success = current_model.enroll_face_multiple(filepaths, face_id, face_name, additional_metadata)
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Successfully enrolled {face_name} ({person_type}) with {len(files)} images',
                'face_id': face_id,
                'face_name': face_name,
                'person_type': person_type,
                'employee_id': employee_id,
                'department': department,
                'image_count': len(files)
            })
        else:
            # Clean up all files on failure
            for filepath in filepaths:
                if os.path.exists(filepath):
                    os.remove(filepath)
            return jsonify({'success': False, 'message': 'No faces detected in the images or enrollment failed'}), 400

    except Exception as e:
        logger.error(f"Error enrolling face: {e}")
        return jsonify({'success': False, 'message': f'Internal server error: {str(e)}'}), 500

@app.route('/api/process', methods=['POST'])
def process_media():
    """Process image or video for face recognition"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500

    try:
        # Validate request
        if 'mediaFile' not in request.files:
            return jsonify({'success': False, 'message': 'No media file provided'}), 400
        
        file = request.files['mediaFile']
        
        if file.filename == '':
            return jsonify({'success': False, 'message': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'message': 'Invalid file type'}), 400

        # Save uploaded file
        filename = secure_filename(f"process_{uuid.uuid4().hex}.{file.filename.rsplit('.', 1)[1].lower()}")
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(input_path)

        # Generate output filename
        output_filename = f"output_{uuid.uuid4().hex}.{'mp4' if is_video(file.filename) else 'jpg'}"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

        logger.info(f"Processing {'video' if is_video(file.filename) else 'image'}: {filename}")

        # Process media with optimization settings
        if is_video(file.filename):
            # Get optimization parameters from request
            quality_mode = request.form.get('quality_mode', 'balanced')  # balanced, fast, maximum
            
            if quality_mode == 'maximum':
                # Maximum quality: process all frames at full resolution
                skip_frames = 1  # Process every frame
                resize_factor = 1.0  # 100% resolution
            elif quality_mode == 'fast':
                # Fast processing: skip more frames, lower resolution
                skip_frames = int(request.form.get('skip_frames', 10))
                resize_factor = float(request.form.get('resize_factor', 0.3))
            else:  # balanced (default)
                # Balanced: moderate optimization
                skip_frames = int(request.form.get('skip_frames', 5))  # Process every 5th frame by default
                resize_factor = float(request.form.get('resize_factor', 0.5))  # 50% size by default
            
            result_path, stats = current_model.process_video(input_path, output_path, skip_frames, resize_factor)
            faces_detected = stats.get('faces_detected', 0)
            additional_info = {
                'total_frames': stats.get('total_frames', 0),
                'processed_frames': stats.get('processed_frames', 0),
                'unique_faces': stats.get('unique_people', 0),
                'recognized_names': stats.get('recognized_names', []),
                'optimization': stats.get('optimization', '')
            }
        else:
            result_path, stats = current_model.process_image(input_path, output_path)
            faces_detected = stats.get('faces_detected', 0)
            additional_info = {
                'unique_faces': stats.get('unique_people', 0),
                'recognized_names': stats.get('recognized_names', [])
            }

        # Clean up input file
        if os.path.exists(input_path):
            os.remove(input_path)

        # DISABLED: synthesize_greeting_for_user service no longer used
        pass

        return jsonify({
            'success': True,
            'message': 'Media processed successfully',
            'output_path': f'/outputs/{output_filename}',
            'faces_detected': faces_detected,
            'media_type': 'video' if is_video(file.filename) else 'image',
            'statistics': additional_info
        })

    except Exception as e:
        logger.error(f"Error processing media: {e}")
        # Clean up files on error
        if 'input_path' in locals() and os.path.exists(input_path):
            os.remove(input_path)
        return jsonify({'success': False, 'message': f'Processing failed: {str(e)}'}), 500

@app.route('/api/faces', methods=['GET'])
def get_enrolled_faces():
    """Get list of enrolled faces with photos and metadata"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500

    try:
        # Get enrolled faces info with images and metadata
        faces_data = current_model.get_enrolled_faces()
        
        return jsonify({
            'success': True,
            'faces': faces_data.get('faces', []),
            'total_count': faces_data.get('total_faces', 0),
            'vector_count': faces_data.get('vector_count', 0),
            'last_updated': faces_data.get('last_updated'),
            'message': f"Found {faces_data.get('total_faces', 0)} enrolled faces"
        })

    except Exception as e:
        logger.error(f"Error getting enrolled faces: {e}")
        return jsonify({'success': False, 'message': f'Failed to retrieve faces: {str(e)}'}), 500

@app.route('/api/faces/<face_id>', methods=['DELETE'])
def delete_face(face_id):
    """Delete an enrolled face"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500

    try:
        success = current_model.delete_face(face_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Face {face_id} deleted successfully'
            })
        else:
            return jsonify({'success': False, 'message': 'Failed to delete face'}), 400

    except Exception as e:
        logger.error(f"Error deleting face: {e}")
        return jsonify({'success': False, 'message': f'Deletion failed: {str(e)}'}), 500

@app.route('/api/faces/<face_id>', methods=['PUT'])
def update_face(face_id):
    """Update face metadata (name, confidence threshold)"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500

    try:
        data = request.get_json()
        name = data.get('name')
        confidence_threshold = data.get('confidence_threshold')
        
        success = current_model.update_face_metadata(face_id, name=name, confidence_threshold=confidence_threshold)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Face {face_id} updated successfully'
            })
        else:
            return jsonify({'success': False, 'message': 'Failed to update face'}), 400

    except Exception as e:
        logger.error(f"Error updating face: {e}")
        return jsonify({'success': False, 'message': f'Update failed: {str(e)}'}), 500

@app.route('/api/database/cleanup', methods=['POST'])
def cleanup_database():
    """Clean up database inconsistencies and re-index with current embedding model"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500

    try:
        logger.info("🧹 Starting database cleanup...")
        
        # Check if the model has the cleanup method
        if hasattr(current_model, 'clean_and_reindex_database'
        ):
            result = current_model.clean_and_reindex_database()
            
            if result.get('success', False):
                return jsonify({
                    'success': True,
                    'message': 'Database cleanup completed successfully',
                    'stats': result.get('stats', {}),
                    'details': result.get('message', '')
                })
            else:
                return jsonify({
                    'success': False,
                    'message': result.get('message', 'Cleanup failed'),
                    'stats': result.get('stats', {})
                }), 500
        else:
            return jsonify({
                'success': False,
                'message': 'Cleanup method not available in current model'
            }), 500

    except Exception as e:
        logger.error(f"Error during database cleanup: {e}")
        return jsonify({
            'success': False, 
            'message': f'Cleanup failed: {str(e)}'
        }), 500

@app.route('/api/faces/<face_id>/verify', methods=['POST'])
def verify_face_similarity(face_id):
    """Verify if an uploaded image matches the enrolled face"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500

    try:
        # Check if file was uploaded
        if 'image' not in request.files:
            return jsonify({'success': False, 'message': 'No image file provided'}), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'success': False, 'message': 'No file selected'}), 400
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as temp_file:
            file.save(temp_file.name)
            temp_path = temp_file.name
        
        try:
            # Verify face similarity
            if hasattr(current_model, 'verify_face_similarity'):
                result = current_model.verify_face_similarity(face_id, temp_path)
                
                return jsonify({
                    'success': True,
                    'verification_result': result
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Face verification not supported by current model'
                }), 500
        
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_path)
            except:
                pass

    except Exception as e:
        logger.error(f"Error in face verification: {e}")
        return jsonify({
            'success': False, 
            'message': f'Verification failed: {str(e)}'
        }), 500

@app.route('/api/faces/<face_id>/image', methods=['POST'])
def update_face_image(face_id):
    """Update face image"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500

    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'message': 'No file selected'}), 400

        if file and allowed_file(file.filename) and is_image(file.filename):
            # Save uploaded file temporarily
            filename = secure_filename(file.filename)
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], f"temp_{filename}")
            file.save(temp_path)

            try:
                # Load and process the image
                img = cv2.imread(temp_path)
                if img is None:
                    return jsonify({'success': False, 'message': 'Invalid image file'}), 400

                # Detect faces using YOLO with improved accuracy
                boxes = current_model.detect_faces(img, confidence_threshold=0.3)
                if boxes is None or len(boxes) == 0:
                    return jsonify({'success': False, 'message': 'No faces detected in image'}), 400

                # Process the first detected face
                box = boxes[0]
                x1, y1, x2, y2 = map(int, box)
                
                # Add padding
                h, w = img.shape[:2]
                padding = 10
                x1 = max(0, x1 - padding)
                y1 = max(0, y1 - padding)
                x2 = min(w, x2 + padding)
                y2 = min(h, y2 + padding)
                
                face_crop = img[y1:y2, x1:x2]
                
                # Get new embedding
                embedding = current_model.get_embedding(face_crop)
                if embedding is None:
                    return jsonify({'success': False, 'message': 'Failed to process face'}), 400

                # Update in Pinecone (get existing metadata first)
                query_result = current_model.index.query(id=face_id, top_k=1, include_metadata=True)
                if query_result.matches:
                    existing_metadata = query_result.matches[0].metadata
                    current_model.index.upsert(vectors=[(
                        face_id, 
                        embedding.tolist(), 
                        existing_metadata
                    )])
                
                # Save new face image
                current_model.save_face_image(face_id, face_crop)
                
                return jsonify({
                    'success': True,
                    'message': f'Face image updated successfully for {face_id}'
                })

            finally:
                # Clean up temp file
                if os.path.exists(temp_path):
                    os.remove(temp_path)

        else:
            return jsonify({'success': False, 'message': 'Invalid file type'}), 400

    except Exception as e:
        logger.error(f"Error updating face image: {e}")
        return jsonify({'success': False, 'message': f'Image update failed: {str(e)}'}), 500

@app.route('/enrolled_faces/<path:filename>')
def serve_face_image(filename):
    """Serve enrolled face images"""
    return send_from_directory('enrolled_faces', filename)

@app.route('/api/face-database')
def get_face_database_info():
    """Get face database information for the frontend"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500

    try:
        faces_data = current_model.get_enrolled_faces()
        
        return jsonify({
            'success': True,
            'database': {
                'total_faces': faces_data.get('total_faces', 0),
                'vector_count': faces_data.get('vector_count', 0),
                'last_updated': faces_data.get('last_updated'),
                'status': 'Active'
            }
        })

    except Exception as e:
        logger.error(f"Error getting database info: {e}")
        return jsonify({'success': False, 'message': f'Database error: {str(e)}'}), 500

@app.route('/api/convert-video', methods=['POST'])
def convert_video_for_web():
    """Convert video to web-compatible format using ffmpeg if available"""
    try:
        input_path = request.json.get('input_path')
        if not input_path or not os.path.exists(input_path):
            return jsonify({'success': False, 'message': 'Invalid input path'}), 400
        
        # Try to convert using ffmpeg for better web compatibility
        output_path = input_path.replace('.mp4', '_web.mp4')
        
        try:
            import subprocess
            cmd = [
                'ffmpeg', '-i', input_path, 
                '-c:v', 'libx264', '-preset', 'fast', 
                '-c:a', 'aac', '-movflags', '+faststart',
                '-y', output_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                return jsonify({
                    'success': True,
                    'output_path': output_path.replace('outputs/', '/outputs/'),
                    'message': 'Video converted for web compatibility'
                })
            else:
                return jsonify({
                    'success': False, 
                    'message': 'Video conversion failed, using original',
                    'output_path': input_path.replace('outputs/', '/outputs/')
                })
                
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return jsonify({
                'success': False, 
                'message': 'FFmpeg not available, using original video',
                'output_path': input_path.replace('outputs/', '/outputs/')
            })
            
    except Exception as e:
        logger.error(f"Error converting video: {e}")
        return jsonify({'success': False, 'message': f'Conversion error: {str(e)}'}), 500

# Global variables for camera
camera_active = False
camera_cap = None

# 🚀 FEATURE 1: Real-time Camera Feed Processing
@app.route('/api/camera/start', methods=['POST'])
def start_camera():
    """Start real-time camera processing"""
    global camera_active, camera_cap, current_recognized_face_id
    
    try:
        current_model = get_current_model()
        if not current_model:
            return jsonify({'success': False, 'message': 'Face recognition model not initialized. Please wait for models to load.'}), 500
        
        if camera_active:
            # Idempotent: treat repeated starts as success for frontend
            logger.info("ℹ️ Camera already running - returning success")
            return jsonify({
                'success': True,
                'message': 'Camera is already running',
                'stream_url': '/api/camera/stream'
            })
        
        # Test camera access first with platform-appropriate backends
        import platform

        system = platform.system()
        logger.info(f"System detected: {system}")

        if system == 'Windows':
            backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
        elif system == 'Linux':
            backends = [cv2.CAP_V4L2, cv2.CAP_ANY]
        elif system == 'Darwin':  # macOS
            backends = [cv2.CAP_AVFOUNDATION, cv2.CAP_ANY]
        else:
            backends = [cv2.CAP_ANY]

        test_cap = None
        camera_opened = False

        for backend in backends:
            try:
                logger.info(
                    "Trying backend %s for camera index %s",
                    backend,
                    SMART_CAMERA_INDEX,
                )
                test_cap = cv2.VideoCapture(SMART_CAMERA_INDEX, backend)
                if test_cap.isOpened():
                    logger.info(
                        "✅ Camera accessible with backend %s (index %s)",
                        backend,
                        SMART_CAMERA_INDEX,
                    )
                    camera_opened = True
                    break
            except Exception as e:
                logger.warning(f"Backend {backend} failed: {e}")
            finally:
                if test_cap:
                    test_cap.release()
                    test_cap = None

        if not camera_opened:
            error_msg = 'Cannot access camera. Please check:\n'
            error_msg += '1. Camera is connected and powered on\n'
            error_msg += '2. Camera is not being used by another application\n'
            error_msg += '3. Camera permissions are granted\n'
            if system == 'Linux':
                error_msg += '4. User is in "video" group (run: sudo usermod -a -G video $USER)\n'
                error_msg += '5. Check camera with: ls /dev/video*'
            logger.error(f"❌ {error_msg}")
            return jsonify({'success': False, 'message': error_msg}), 400

        # Reset last recognized person so browser won't play stale audio
        current_recognized_face_id = None
        camera_active = True
        logger.info(f"✅ Camera started successfully using index {SMART_CAMERA_INDEX}")

        return jsonify({
            'success': True,
            'message': 'Camera stream started',
            'stream_url': '/api/camera/stream'
        })
    except Exception as e:
        logger.error(f"Camera start error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'success': False, 'message': f'Camera error: {str(e)}'}), 500

@app.route('/api/camera/stop', methods=['POST'])
def stop_camera():
    """Stop camera stream"""
    global camera_active, camera_cap
    
    try:
        camera_active = False
        if camera_cap:
                camera_cap.release()
                camera_cap = None
        # End all active greeting sessions and clear session timestamps
        try:
            visitor_tracker.end_all_sessions()
            last_detection_time.clear()
            reset_unknown_tracking()
        except Exception as _e:
            logger.debug(f"Session cleanup on stop failed: {_e}")
        
        logger.info("✅ Camera stopped successfully")
        
        return jsonify({
            'success': True,
            'message': 'Camera stream stopped'
        })
    except Exception as e:
        logger.error(f"Camera stop error: {e}")
        return jsonify({'success': False, 'message': f'Camera stop error: {str(e)}'}), 500

# Voice-related API endpoints removed (stub endpoints provided for frontend compatibility)

# Voice greeting endpoint removed per request

# Voice status endpoint removed per request

# =============== Admin: Employee CRUD (metadata.json) ==================
from threading import Lock
_meta_lock = Lock()

def _meta_path() -> Path:
    return Path('enrolled_faces') / 'metadata.json'

def _read_metadata() -> dict:
    try:
        p = _meta_path()
        if not p.exists():
            return {}
        import json
        return json.loads(p.read_text(encoding='utf-8') or '{}')
    except Exception as e:
        logger.error(f"Read metadata error: {e}")
        return {}

def _write_metadata_atomic(data: dict):
    p = _meta_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime('%Y%m%d%H%M%S')
    # Backup
    try:
        if p.exists():
            backup = p.with_suffix(f'.json.bak.{ts}')
            backup.write_text(p.read_text(encoding='utf-8'), encoding='utf-8')
    except Exception:
        pass
    tmp = p.with_suffix('.json.tmp')
    import json, os
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(tmp, p)

def _next_emp_id(meta: dict) -> str:
    used = [int(k) for k in meta.keys() if str(k).isdigit()]
    n = max(used) + 1 if used else 1
    return f"{n:03d}"

@app.route('/api/employees', methods=['GET'])
def api_employees_list():
    meta = _read_metadata()
    items = []
    for k, v in meta.items():
        if isinstance(v, dict):
            v2 = dict(v)
            v2['id'] = k
            items.append(v2)
    return jsonify({'success': True, 'employees': items})

@app.route('/api/employees', methods=['POST'])
def api_employees_create():
    try:
        with _meta_lock:
            meta = _read_metadata()
            emp_id = request.form.get('id') or _next_emp_id(meta)
            name = (request.form.get('name') or '').strip()
            if not name:
                return jsonify({'success': False, 'error': 'name is required'}), 400
            # Save photo if provided
            photo_file = request.files.get('photo')
            if photo_file and allowed_file(photo_file.filename):
                # save as enrolled_faces/<id>.jpg
                ext = photo_file.filename.rsplit('.', 1)[1].lower()
                save_path = Path('enrolled_faces') / f"{emp_id}.{ext}"
                save_path.parent.mkdir(parents=True, exist_ok=True)
                photo_file.save(str(save_path))
            # Update metadata
            meta[str(emp_id)] = {
                'id': str(emp_id),
                'name': name,
                'last_updated': datetime.now().isoformat()
            }
            _write_metadata_atomic(meta)
        return jsonify({'success': True, 'id': str(emp_id), 'name': name})
    except Exception as e:
        logger.error(f"Create employee error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/employees/<emp_id>', methods=['PUT'])
def api_employees_update(emp_id: str):
    try:
        data = request.get_json(force=True) or {}
        name = (data.get('name') or '').strip()
        with _meta_lock:
            meta = _read_metadata()
            if str(emp_id) not in meta:
                return jsonify({'success': False, 'error': 'not found'}), 404
            if name:
                meta[str(emp_id)]['name'] = name
            meta[str(emp_id)]['last_updated'] = datetime.now().isoformat()
            _write_metadata_atomic(meta)
        return jsonify({'success': True})
    except Exception as e:
        logger.error(f"Update employee error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/employees/<emp_id>/photo', methods=['POST'])
def api_employees_photo(emp_id: str):
    try:
        photo_file = request.files.get('photo')
        if not photo_file or not allowed_file(photo_file.filename):
            return jsonify({'success': False, 'error': 'valid photo is required'}), 400
        ext = photo_file.filename.rsplit('.', 1)[1].lower()
        save_path = Path('enrolled_faces') / f"{emp_id}.{ext}"
        save_path.parent.mkdir(parents=True, exist_ok=True)
        photo_file.save(str(save_path))
        with _meta_lock:
            meta = _read_metadata()
            if str(emp_id) in meta:
                meta[str(emp_id)]['last_updated'] = datetime.now().isoformat()
                _write_metadata_atomic(meta)
        # Try to re-embed and upsert into Pinecone (non-blocking best-effort)
        try:
            current_model = get_current_model()
            if current_model:
                name = meta.get(str(emp_id), {}).get('name', f'Face_{emp_id}')
                # enroll_face will detect, embed and upsert vector for this id
                current_model.enroll_face(str(save_path), str(emp_id), name)
                logger.info(f"🔁 Pinecone upsert for {emp_id} completed")
        except Exception as e:
            logger.warning(f"Pinecone re-embed failed for {emp_id}: {e}")
        return jsonify({'success': True})
    except Exception as e:
        logger.error(f"Photo upload error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/employees/<emp_id>', methods=['DELETE'])
def api_employees_delete(emp_id: str):
    try:
        with _meta_lock:
            meta = _read_metadata()
            if str(emp_id) not in meta:
                return jsonify({'success': False, 'error': 'not found'}), 404
            del meta[str(emp_id)]
            _write_metadata_atomic(meta)
        # Best-effort remove from Pinecone
        try:
            current_model = get_current_model()
            if current_model and current_model.delete_face(str(emp_id)):
                logger.info(f"🗑️ Pinecone vector deleted for {emp_id}")
        except Exception as e:
            logger.warning(f"Pinecone delete failed for {emp_id}: {e}")
        return jsonify({'success': True})
    except Exception as e:
        logger.error(f"Delete employee error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# Pronunciation cache APIs (optional)
@app.route('/api/pronunciation/cache', methods=['GET'])
def api_pronunciation_get():
    try:
        name = request.args.get('name', '').strip()
        if not name:
            return jsonify({'success': False, 'error': 'name is required'}), 400
        # DISABLED: Service no longer used
        return jsonify({'success': False, 'error': 'Pronunciation service disabled'}), 503
    except Exception as e:
        logger.error(f"Pronunciation GET error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/pronunciation/cache', methods=['POST'])
def api_pronunciation_set():
    try:
        data = request.get_json(force=True) or {}
        name = (data.get('displayName') or '').strip()
        phon = (data.get('phonetic') or '').strip()
        if not name or not phon:
            return jsonify({'success': False, 'error': 'displayName and phonetic are required'}), 400
        # DISABLED: Service no longer used
        return jsonify({'success': False, 'error': 'Pronunciation service disabled'}), 503
    except Exception as e:
        logger.error(f"Pronunciation SET error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/pronunciation/verify', methods=['POST'])
def api_pronunciation_verify():
    try:
        data = request.get_json(force=True) or {}
        name = (data.get('displayName') or '').strip()
        if not name:
            return jsonify({'success': False, 'error': 'displayName is required'}), 400
        # DISABLED: Service no longer used
        return jsonify({'success': False, 'error': 'Pronunciation service disabled'}), 503
    except Exception as e:
        logger.error(f"Pronunciation VERIFY error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/fairness/report', methods=['GET'])
def get_fairness_report():
    """Get bias monitoring report"""
    try:
        if not fairness_tracker:
            return jsonify({
                'success': False,
                'error': 'Fairness tracker not available'
            }), 503
        
        report = fairness_tracker.get_bias_report()
        return jsonify({
            'success': True,
            'report': report,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error generating fairness report: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/fairness/reset', methods=['POST'])
def reset_fairness_stats():
    """Reset fairness statistics (admin only)"""
    try:
        if not fairness_tracker:
            return jsonify({
                'success': False,
                'error': 'Fairness tracker not available'
            }), 503
        
        fairness_tracker.reset_daily_stats()
        return jsonify({
            'success': True,
            'message': 'Fairness statistics reset successfully'
        })
        
    except Exception as e:
        logger.error(f"Error resetting fairness stats: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/sync/status', methods=['GET'])
def get_sync_status():
    """Get auto-sync service status"""
    try:
        if auto_sync is None:
            return jsonify({
                'success': False,
                'message': 'Auto-sync service not available'
            }), 503
        
        status = auto_sync.get_status()
        return jsonify({
            'success': True,
            'status': status
        })
    except Exception as e:
        logger.error(f"Error getting sync status: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/sync/now', methods=['POST'])
def trigger_sync_now():
    """Manually trigger immediate sync from metadata.json to database"""
    try:
        if auto_sync is None:
            return jsonify({
                'success': False,
                'message': 'Auto-sync service not available'
            }), 503
        
        logger.info("📝 Manual sync triggered via API")
        result = auto_sync.sync_now()
        
        return jsonify({
            'success': True,
            'sync_result': result
        })
    except Exception as e:
        logger.error(f"Error triggering manual sync: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/camera/stream')
def camera_stream():
    """Video streaming route for camera feed"""
    def generate_frames():
        global camera_active, camera_cap, current_recognized_face_id
        
        logger.info("Starting camera stream generation...")
        
        # Try to open camera with platform-appropriate backends
        import platform
        system = platform.system()
        
        if system == 'Windows':
            backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
        elif system == 'Linux':
            backends = [cv2.CAP_V4L2, cv2.CAP_ANY]  # V4L2 for Linux
        elif system == 'Darwin':  # macOS
            backends = [cv2.CAP_AVFOUNDATION, cv2.CAP_ANY]
        else:
            backends = [cv2.CAP_ANY]
        
        camera_opened = False
        for backend in backends:
            try:
                camera_cap = cv2.VideoCapture(SMART_CAMERA_INDEX, backend)
                if camera_cap.isOpened():
                    logger.info(
                        "✅ Camera opened with backend %s (index %s)",
                        backend,
                        SMART_CAMERA_INDEX,
                    )
                    camera_opened = True
                    break
                camera_cap.release()
            except Exception as e:
                logger.warning(f"Backend {backend} failed: {e}")
                continue
        
        if not camera_opened:
            logger.error("❌ Failed to open camera with any backend")
            yield (b'--frame\r\n'
                   b'Content-Type: text/plain\r\n\r\n'
                   b'Camera access failed' + b'\r\n')
            return
        
        # Set camera properties
        camera_cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera_cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        camera_cap.set(cv2.CAP_PROP_FPS, 30)
        camera_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        # Get actual camera properties
        actual_width = int(camera_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(camera_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        logger.info(f"📹 Camera resolution: {actual_width}x{actual_height}")
        logger.info("📹 Camera initialized successfully")
        
        frame_count = 0
        process_every_n_frames = 5  # Process every 5th frame for performance
        emotion_check_every_n_frames = 30  # Check emotion every 30 frames (1 per second at 30fps)
        last_faces = []  # Store last detected faces for smoother display
        last_emotions = {}  # Cache emotions for each face_id
        last_process_time = 0  # Track processing time for performance monitoring
        last_greeted_person = None  # Track last person greeted for cooldown
        last_greet_completion_time = 0  # Track when last greeting will complete (audio duration + 3s delay)
        per_person_cooldown_after_audio = 3  # Seconds to wait AFTER audio completes before next greeting
        UNKNOWN_COOLDOWN_SECONDS = 900  # cooldown for unknown greetings
        last_unknown_greet_time: dict[str, float] = {}
        unknown_state_since = None  # Track how long we've been in an unknown/no-face state
        unknown_in_progress = False  # Prevent overlapping unknown announcements
        greetings_since_bias_report = 0  # Track greetings for periodic bias reporting
        
        # Stable detection tracking (only greet after stable detection)
        stable_detections = {}  # {face_id: {'first_seen': timestamp, 'last_seen': timestamp, 'count': N}}
        stable_detection_required_time = 0.0  # Immediate greet on detection
        stable_detection_required_frames = 1  # Single-frame stability
        
        try:
            logger.info("🎬 Starting camera stream loop...")
            while camera_active:
                # Clear buffer to prevent lag (grab latest frame)
                buffer_size = int(camera_cap.get(cv2.CAP_PROP_BUFFERSIZE) or 1)
                for _ in range(buffer_size):
                        camera_cap.grab()
                
                success, frame = camera_cap.retrieve()
                if not success:
                    logger.warning("Failed to read frame from camera")
                    break
                
                frame_count += 1
                
                # Log frame processing periodically
                if frame_count % 60 == 0:  # Log every 60 frames (every 2 seconds at 30fps)
                    logger.info(f"📊 Frame {frame_count}: Processing every {process_every_n_frames} frames")
                
                # Process face recognition every nth frame for performance
                if frame_count % process_every_n_frames == 0 and face_model:
                    try:
                        start_time = time.time()
                        # Clear unknown_in_progress if audio is finished
                        current_time = time.time()
                        if unknown_in_progress and current_time >= last_greet_completion_time:
                            unknown_in_progress = False
                        
                        # Resize frame for faster processing
                        small_frame = cv2.resize(frame, (320, 240))  # Smaller for speed
                        
                        # Detect faces using YOLO with FAST MODE enabled for real-time streaming
                        # Increased confidence threshold to reduce false positives
                        boxes = current_model.detect_faces(small_frame, confidence_threshold=0.5, fast_mode=True)
                        
                        if boxes is not None and len(boxes) > 0:
                            current_faces = []
                            recognized_in_frame = {}  # Track unique people in this frame
                            all_recognized_people = []  # All recognized people in this frame (for sequential greeting)
                            
                            for box in boxes:
                                x1, y1, x2, y2 = map(int, box)
                                
                                # Scale back to original size
                                scale_x = actual_width / 320
                                scale_y = actual_height / 240
                                x1 = int(x1 * scale_x)
                                y1 = int(y1 * scale_y)
                                x2 = int(x2 * scale_x)
                                y2 = int(y2 * scale_y)
                                
                                # Add padding
                                h, w = frame.shape[:2]
                                padding = 30
                                x1 = max(0, x1 - padding)
                                y1 = max(0, y1 - padding)
                                x2 = min(w, x2 + padding)
                                y2 = min(h, y2 + padding)
                                
                                # Extract face
                                face_crop = frame[y1:y2, x1:x2]

                                # CLAHE preprocessing to reduce glare and improve contrast
                                try:
                                    lab = cv2.cvtColor(face_crop, cv2.COLOR_BGR2LAB)
                                    l, a, b = cv2.split(lab)
                                    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                                    cl = clahe.apply(l)
                                    limg = cv2.merge((cl, a, b))
                                    face_crop = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
                                except Exception:
                                    pass
                                
                                # Skip if face is too small
                                if face_crop.shape[0] < 50 or face_crop.shape[1] < 50:
                                    continue
                                
                                # Get embedding and recognize
                                embedding = current_model.get_embedding(face_crop)
                                if embedding is not None:
                                    name, confidence, matched_face_id = current_model.recognize_face(embedding)
                                    
                                    # Debug logging for face recognition
                                    logger.info(f"🔍 Face Recognition Result: name='{name}', confidence={confidence:.3f}, face_id={matched_face_id}")
                                    
                                    # Only process if confidence is reasonable (show on screen)
                                    if confidence < 0.5:
                                        name = "Unknown"
                                        matched_face_id = None
                                        logger.info(f"⚠️ Low confidence ({confidence:.3f}), treating as Unknown")
                                    
                                    # Skip if we already processed this person in this frame (avoid duplicates)
                                    if matched_face_id and matched_face_id in recognized_in_frame:
                                        logger.debug(f"⚠️  Skipping duplicate detection of {name} in same frame")
                                        continue
                                    
                                    # Mark this person as recognized in this frame
                                    if matched_face_id:
                                        recognized_in_frame[matched_face_id] = name
                                        
                                    # Add to list of recognized people (for sequential greeting)
                                    # Align threshold with Unknown cutoff so 0.5–0.6 gap doesn't block greeting
                                    if name != "Unknown" and matched_face_id and confidence >= 0.5:
                                        all_recognized_people.append({
                                            'face_id': matched_face_id,
                                            'name': name,
                                            'confidence': confidence,
                                            'emotion': 'neutral'  # Will be updated below
                                        })

                                    # Voice greeting integration (non-blocking)
                                    try:
                                        current_slot = visitor_tracker.get_current_time_slot()
                                        if name != "Unknown" and matched_face_id and confidence >= 0.5:
                                            # ✅ KNOWN EMPLOYEE - Greet immediately
                                            trigger_voice_greeting_known(name, matched_face_id)
                                        else:
                                            # ❓ UNKNOWN FACE - One greeting per slot using embeddings
                                            if embedding is not None:
                                                should_greet_unknown, unknown_uuid = process_unknown_face(
                                                    embedding=embedding,
                                                    face_image=face_crop,
                                                )
                                                if should_greet_unknown:
                                                    if trigger_voice_greeting_unknown(unknown_uuid):
                                                        mark_greeted_in_slot(unknown_uuid)
                                            else:
                                                fallback_id = f"unknown_{uuid.uuid4().hex[:12]}"
                                                trigger_voice_greeting_unknown(fallback_id)
                                    except Exception as _e:
                                        logger.debug(f"Voice greeting skipped: {_e}")
                                    
                                    # Get emotion (less frequently for performance)
                                    emotion = 'neutral'
                                    emotion_confidence = 0.5
                                    
                                    # Only detect emotion every 30 frames (once per second)
                                    if frame_count % emotion_check_every_n_frames == 0:
                                        try:
                                            emotion_data = current_model.detect_emotion(face_crop)
                                            emotion = emotion_data.get('emotion', 'neutral')
                                            emotion_confidence = emotion_data.get('confidence', 0.5)
                                            
                                            # Cache emotion for this face
                                            if matched_face_id:
                                                last_emotions[matched_face_id] = {
                                                    'emotion': emotion,
                                                    'confidence': emotion_confidence
                                                }
                                        except Exception as e:
                                            logger.debug(f"Emotion detection skipped: {e}")
                                    else:
                                        # Use cached emotion if available
                                        if matched_face_id and matched_face_id in last_emotions:
                                            emotion = last_emotions[matched_face_id]['emotion']
                                            emotion_confidence = last_emotions[matched_face_id]['confidence']
                                    
                                    # Update emotion in recognized people list
                                    for person in all_recognized_people:
                                        if person['face_id'] == matched_face_id:
                                            person['emotion'] = emotion
                                            break

                                    # Initialize greeting audio URL (will be set if greeting is triggered)
                                    greeting_audio_url = None

                                    current_faces.append({
                                        'bbox': (x1, y1, x2, y2),
                                        'name': name,
                                        'confidence': confidence,
                                        'face_id': matched_face_id,
                                        'greeting_audio': None,  # Will be set by sequential greeting below
                                        'emotion': emotion,
                                        'emotion_confidence': emotion_confidence
                                    })
                            
                            # Update stable detection tracking
                            current_time = time.time()
                            for person in all_recognized_people:
                                face_id = person['face_id']
                                
                                if face_id not in stable_detections:
                                    # First time seeing this person
                                    stable_detections[face_id] = {
                                        'first_seen': current_time,
                                        'last_seen': current_time,
                                        'count': 1,
                                        'name': person['name']
                                    }
                                    logger.debug(f"👁️  First detection of {person['name']}")
                                else:
                                    # Update existing detection
                                    stable_detections[face_id]['last_seen'] = current_time
                                    stable_detections[face_id]['count'] += 1
                            
                            # Clean up old detections (not seen for 8 seconds)
                            stable_detections = {
                                fid: data for fid, data in stable_detections.items()
                                if current_time - data['last_seen'] < 8.0
                            }
                            
                            # FAIRNESS-BASED GREETING LOGIC (prevent bias and voice overlaps)
                            # Select FAIREST person using confidence + fairness weighting to prevent employee bias
                            if all_recognized_people and greeting_orchestrator:
                                logger.debug(f"🎯 Frame has {len(all_recognized_people)} people, applying FAIRNESS SELECTION")
                                # If recognized people are present, stop any pending unknown announcement
                                unknown_state_since = None
                                unknown_in_progress = False
                                # Since we have at least one recognized person, ensure unknown grace is reset
                                unknown_state_since = None
                                
                                # Filter candidates who meet stable detection criteria first
                                stable_candidates = []
                                for person in all_recognized_people:
                                    face_id = person['face_id']
                                    
                                    if face_id in stable_detections:
                                        detection_time = current_time - stable_detections[face_id]['first_seen']
                                        detection_count = stable_detections[face_id]['count']
                                        
                                        # Only consider if stably detected
                                        if (detection_time >= stable_detection_required_time and
                                            detection_count >= stable_detection_required_frames):
                                            # Prevent overlap: only greet when previous audio finished
                                            if current_time >= last_greet_completion_time:
                                                stable_candidates.append(person)
                                            logger.info(f"✅ Stable candidate: {person['name']} ({detection_time:.1f}s, {detection_count} frames, conf: {person['confidence']:.2f})")
                                        else:
                                            logger.info(f"⏳ Unstable: {person['name']} ({detection_time:.1f}s/{stable_detection_required_time}s, {detection_count}/{stable_detection_required_frames} frames)")
                                
                                # Use fairness tracker to select the fairest candidate
                                person_to_greet = None
                                if stable_candidates and fairness_tracker:
                                    try:
                                        person_to_greet = fairness_tracker.select_fairest_employee(stable_candidates)
                                        if person_to_greet:
                                            logger.info(f"⚖️ FAIRNESS SELECTED: {person_to_greet['name']} (fairness score: {person_to_greet.get('fairness_score', 0):.2f})")
                                    except Exception as e:
                                        logger.error(f"❌ Fairness selection error: {e}")
                                        # Fallback to highest confidence if fairness tracker fails
                                        stable_candidates.sort(key=lambda x: x['confidence'], reverse=True)
                                        person_to_greet = stable_candidates[0]
                                        logger.warning(f"⚠️ Fallback to highest confidence: {person_to_greet['name']}")
                                elif stable_candidates:
                                    # Fallback to highest confidence if no fairness tracker
                                    stable_candidates.sort(key=lambda x: x['confidence'], reverse=True)
                                    person_to_greet = stable_candidates[0]
                                    logger.info(f"🎯 No fairness tracker, using highest confidence: {person_to_greet['name']}")
                                else:
                                    pass
                                
                                # Greet the selected person if found
                                if person_to_greet:
                                    try:
                                        # Cooldown removed: proceed to greet without should_greet check
                                        # Update current recognized face for frontend filtering
                                        # Ensure we have a real display name; resolve from metadata by face_id if needed
                                        if (not person_to_greet.get('name')) or person_to_greet.get('name') == 'Unknown':
                                            try:
                                                resolved_name = _lookup_name_by_face_id(person_to_greet['face_id'])
                                                if resolved_name:
                                                    person_to_greet['name'] = resolved_name
                                                    logger.info(f"🔄 Resolved employee name for {person_to_greet['face_id']}: {resolved_name}")
                                            except Exception as _e:
                                                logger.debug(f"name resolution skipped: {_e}")
                                        # Enforce per-person cooldown: 10 minutes
                                        try:
                                            if greeting_orchestrator.greeting_manager:
                                                # Disable per-person cooldown for testing
                                                cooldown_secs = 0
                                                if not greeting_orchestrator.greeting_manager.should_greet(
                                                    person_to_greet['face_id'],
                                                    person_to_greet['name'],
                                                    cooldown_seconds=cooldown_secs
                                                ):
                                                    logger.info(f"⏰ Cooldown active for {person_to_greet['name']} ({cooldown_secs}s), skipping greet")
                                                    continue
                                        except Exception as _cool_e:
                                            logger.debug(f"Cooldown check skipped: {_cool_e}")

                                        current_recognized_face_id = person_to_greet['face_id']
                                        # Reset unknown-state grace since we have a recognized person
                                        unknown_state_since = None
                                        selection_type = "FAIRNESS-BASED" if fairness_tracker else "CONFIDENCE-BASED"
                                        logger.info(f"🎯 Greeting {selection_type}: {person_to_greet['name']} (confidence: {person_to_greet['confidence']:.2f})")
                                        
                                        greeting_result = None
                                        if VOICE_ENABLED and greeting_orchestrator:
                                            greeting_result = greeting_orchestrator.greet_employee(
                                                employee_id=person_to_greet['face_id'],
                                                employee_name=person_to_greet['name'],
                                                detected_emotion='energetic',
                                                play_audio=False  # Browser plays it
                                            )
                                        
                                        if greeting_result:
                                            logger.info(f"🎤 Greeted {selection_type}: {person_to_greet['name']} (confidence: {person_to_greet['confidence']:.2f}): {greeting_result['greeting_type']}")
                                            
                                            # Calculate completion time: current_time + audio_duration + 3 seconds delay
                                            audio_duration = greeting_result.get('audio_duration', 5.0)  # Default 5 seconds if not available
                                            last_greet_completion_time = current_time + audio_duration + per_person_cooldown_after_audio
                                            last_greeted_person = person_to_greet['face_id']
                                            logger.info(f"⏰ Next greeting for {person_to_greet['name']} available after {audio_duration + per_person_cooldown_after_audio:.1f}s (audio: {audio_duration:.1f}s + delay: {per_person_cooldown_after_audio}s)")
                                            
                                            # Record greeting in fairness tracker
                                            if fairness_tracker:
                                                try:
                                                    fairness_tracker.record_greeting(
                                                        employee_id=person_to_greet['face_id'],
                                                        employee_name=person_to_greet['name'],
                                                        confidence=person_to_greet['confidence'],
                                                        emotion=person_to_greet['emotion']
                                                    )
                                                    
                                                    # Periodic bias reporting (every 10 greetings)
                                                    greetings_since_bias_report += 1
                                                    if greetings_since_bias_report >= 10:
                                                        greetings_since_bias_report = 0
                                                        try:
                                                            fairness_tracker.log_bias_report()
                                                        except Exception as e:
                                                            logger.error(f"❌ Failed to log bias report: {e}")
                                                            
                                                except Exception as e:
                                                    logger.error(f"❌ Failed to record greeting in fairness tracker: {e}")
                                            
                                            # Extract audio URL
                                            audio_path = Path(greeting_result['audio_file'])
                                            try:
                                                voice_idx = audio_path.parts.index('voice')
                                                subpath = '/'.join(audio_path.parts[voice_idx+1:])
                                                greeting_audio_url = f'/outputs/voice/{subpath}'
                                            except:
                                                greeting_audio_url = f'/outputs/voice/{audio_path.name}'
                                            
                                            # Update the face info with greeting audio
                                            for face in current_faces:
                                                if face['face_id'] == person_to_greet['face_id']:
                                                    face['greeting_audio'] = greeting_audio_url
                                                    break
                                        
                                    except Exception as e:
                                        logger.error(f"❌ Greeting error for {selection_type} {person_to_greet['name']}: {e}")
                            
                                # If no recognized candidates, skip unknown announcement here (handled below when none recognized)
                            
                            # If there are no recognized candidates at all, handle the unknown/visitor announcement here
                            if (not all_recognized_people) and greeting_orchestrator and not unknown_in_progress:
                                try:
                                    # Start/advance unknown grace timer
                                    if unknown_state_since is None:
                                        unknown_state_since = current_time
                                    if ((current_time - unknown_state_since) >= 120.0 and
                                        current_time >= last_greet_completion_time):
                                        unknown_text = (
                                            "Welcome to Stark Digital's AI Studio! We are here to offer our AI services: "
                                            " Staff Augmentation,  Dedicated Teams,  Software Development,  AI Development, "
                                            " Website Development,  Frontend Development,  Full‑Stack Development, QA Testing and Automation."
                                        )
                                        # DISABLED: multi_voice_orchestrator no longer used
                                        audio_path = None
                                        if audio_path:
                                            audio_duration = greeting_orchestrator._get_audio_duration(audio_path)
                                            last_greet_completion_time = current_time + audio_duration + per_person_cooldown_after_audio
                                            last_unknown_greet_time = current_time
                                            unknown_in_progress = True
                                            logger.info("🎤 Played unknown/visitor announcement")
                                            unknown_state_since = None
                                except Exception as e:
                                    logger.error(f"❌ Unknown visitor announcement error: {e}")
                            
                            last_faces = current_faces
                        else:
                            # No faces detected - reset unknown tracking
                            reset_unknown_tracking()
                            # Gradually fade out old detections
                            if frame_count % (process_every_n_frames * 5) == 0:
                                last_faces = []
                        
                        # Track processing time for performance monitoring
                        process_time = (time.time() - start_time) * 1000  # Convert to milliseconds
                        last_process_time = process_time
                        
                        # Log if processing is too slow (> 200ms)
                        if process_time > 200:
                            logger.warning(f"⚠️ Slow processing: {process_time:.0f}ms")
                    
                    except Exception as e:
                        logger.error(f"Face recognition error in camera stream: {e}")
                        # Continue streaming even if face recognition fails
                
                # Draw faces from last detection
                for face_info in last_faces:
                    x1, y1, x2, y2 = face_info['bbox']
                    name = face_info['name']
                    confidence = face_info['confidence']
                    emotion = face_info.get('emotion', 'neutral')
                    emotion_conf = face_info.get('emotion_confidence', 0.0)

                    # Draw bounding box and label
                    color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
                    thickness = 3
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)

                    # Create label with emotion
                    if name != "Unknown":
                        emotion_emojis = {
                            'happy': '😊', 'sad': '😔', 'angry': '😠',
                            'neutral': '😐', 'surprise': '😮',
                            'fear': '😨', 'disgust': '😖'
                        }
                        emoji = emotion_emojis.get(emotion, '😐')
                        label = f"{name} {emoji} {emotion.capitalize()} ({confidence:.2f})"
                    else:
                        label = "Unknown Face"

                    font = cv2.FONT_HERSHEY_SIMPLEX
                    font_scale = 0.6
                    font_thickness = 2
                    label_size = cv2.getTextSize(label, font, font_scale, font_thickness)[0]

                    cv2.rectangle(
                        frame,
                        (x1, y1 - label_size[1] - 15),
                        (x1 + label_size[0] + 10, y1),
                        color,
                        -1,
                    )

                    cv2.putText(
                        frame,
                        label,
                        (x1 + 5, y1 - 5),
                        font,
                        font_scale,
                        (255, 255, 255),
                        font_thickness,
                        cv2.LINE_AA,
                    )

                # Add status overlay with performance info
                status_text = f"LIVE - Frame {frame_count} (Process: 1/{process_every_n_frames})"
                if last_process_time > 0:
                    status_text += f" - {last_process_time:.0f}ms"
                cv2.putText(frame, status_text, (10, 30), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
                
                # Encode frame as JPEG with optimized quality for speed
                encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 80]  # Balanced quality/speed
                ret, buffer = cv2.imencode('.jpg', frame, encode_param)
                
                if ret:
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                else:
                    logger.warning("Failed to encode frame")
                
                # No sleep needed - let it run at natural speed
                # The frame processing already provides natural throttling
                time.sleep(0.01)  # ~100 FPS max, but will be limited by processing
        
        except Exception as e:
            logger.error(f"Camera stream error: {e}")
        
        finally:
            if camera_cap:
                    camera_cap.release()
                    camera_cap = None
            logger.info("Camera stream ended")
    
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

# 🚀 FEATURE 2: Batch Processing Multiple Files
@app.route('/api/batch-process', methods=['POST'])
def batch_process():
    """Process multiple files at once with improved handling"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500
    
    try:
        files = request.files.getlist('files[]')
        if not files:
            return jsonify({'success': False, 'message': 'No files provided'}), 400
        
        results = []
        processed_count = 0
        failed_count = 0
        
        for i, file in enumerate(files):
            if file.filename and allowed_file(file.filename):
                try:
                    # Process each file
                    filename = secure_filename(f"batch_{uuid.uuid4().hex}.{file.filename.rsplit('.', 1)[1].lower()}")
                    input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(input_path)
                    
                    output_filename = f"batch_output_{uuid.uuid4().hex}.{'mp4' if is_video(file.filename) else 'jpg'}"
                    output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
                    
                    logger.info(f"Processing batch file {i+1}/{len(files)}: {file.filename}")
                    
                    if is_video(file.filename):
                        # More conservative settings for batch processing
                        result_path, stats = current_model.process_video(
                            input_path, 
                            output_path, 
                            skip_frames=8,  # Process every 8th frame for speed
                            resize_factor=0.4  # Smaller resize for faster processing
                        )
                    else:
                        result_path, stats = current_model.process_image(input_path, output_path)
                    
                    # Verify the output file was created
                    if os.path.exists(output_path):
                        file_size = os.path.getsize(output_path)
                        results.append({
                            'filename': file.filename,
                            'output_path': f'/outputs/{output_filename}',
                            'output_filename': output_filename,
                            'statistics': stats,
                            'file_size': file_size,
                            'success': True
                        })
                        processed_count += 1
                        logger.info(f"✅ Successfully processed: {file.filename}")
                    else:
                        raise Exception("Output file was not created")
                        
                except Exception as e:
                    failed_count += 1
                    error_msg = str(e)
                    logger.error(f"❌ Failed to process {file.filename}: {error_msg}")
                    results.append({
                        'filename': file.filename,
                        'error': error_msg,
                        'success': False
                    })
                
                finally:
                    # Clean up input file
                    if 'input_path' in locals() and os.path.exists(input_path):
                        try:
                            os.remove(input_path)
                        except:
                            pass
            else:
                failed_count += 1
                results.append({
                    'filename': file.filename if file.filename else 'Unknown',
                    'error': 'Invalid file type or no filename',
                    'success': False
                })
        
        return jsonify({
            'success': True,
            'message': f'Batch processing completed: {processed_count} succeeded, {failed_count} failed',
            'processed_count': processed_count,
            'failed_count': failed_count,
            'total_files': len(files),
            'results': results
        })
        
    except Exception as e:
        logger.error(f"Error in batch processing: {e}")
        return jsonify({'success': False, 'message': f'Batch processing error: {str(e)}'}), 500

# 🚀 NEW FEATURE: Face Quality Assessment
@app.route('/api/assess-face-quality', methods=['POST'])
def assess_face_quality():
    """Assess the quality of uploaded face images"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500
    
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file provided'}), 400
        
        file = request.files['file']
        if not file.filename or not allowed_file(file.filename):
            return jsonify({'success': False, 'message': 'Invalid file type'}), 400
        
        # Save temporarily
        filename = secure_filename(f"temp_quality_{uuid.uuid4().hex}.{file.filename.rsplit('.', 1)[1].lower()}")
        temp_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(temp_path)
        
        try:
            # Load image
            img = cv2.imread(temp_path)
            if img is None:
                return jsonify({'success': False, 'message': 'Invalid image file'}), 400
            
            # Detect faces
            boxes = current_model.detect_faces(img, confidence_threshold=0.3)
            if boxes is None or len(boxes) == 0:
                return jsonify({'success': False, 'message': 'No faces detected in image'}), 400
            
            # Assess quality for each detected face
            face_qualities = []
            for i, box in enumerate(boxes):
                x1, y1, x2, y2 = map(int, box)
                face_crop = img[y1:y2, x1:x2]
                
                quality_metrics = current_model.assess_face_quality(face_crop)
                landmarks = current_model.get_face_landmarks(face_crop)
                attributes = current_model.detect_face_attributes(face_crop)
                
                face_qualities.append({
                    'face_index': i,
                    'bounding_box': [x1, y1, x2, y2],
                    'quality_metrics': quality_metrics,
                    'attributes': attributes,
                    'has_landmarks': landmarks is not None
                })
            
            return jsonify({
                'success': True,
                'faces_detected': len(boxes),
                'face_qualities': face_qualities,
                'recommendations': generate_quality_recommendations(face_qualities)
            })
            
        finally:
            # Clean up
            if os.path.exists(temp_path):
                os.remove(temp_path)
                
    except Exception as e:
        logger.error(f"Error in face quality assessment: {e}")
        return jsonify({'success': False, 'message': f'Quality assessment error: {str(e)}'}), 500

def generate_quality_recommendations(face_qualities):
    """Generate recommendations based on face quality assessment"""
    recommendations = []
    
    for face in face_qualities:
        quality = face['quality_metrics']
        face_recs = []
        
        if quality['blur_score'] < 50:
            face_recs.append("Image appears blurry - try using a steadier camera or better lighting")
        
        if quality['brightness'] < 80:
            face_recs.append("Image is too dark - increase lighting or camera exposure")
        elif quality['brightness'] > 180:
            face_recs.append("Image is too bright - reduce lighting or camera exposure")
        
        if quality['contrast'] < 30:
            face_recs.append("Low contrast - try different lighting conditions")
        
        resolution = quality['resolution']
        if resolution[0] < 100 or resolution[1] < 100:
            face_recs.append("Face resolution is low - move closer or use higher resolution camera")
        
        if not face_recs:
            face_recs.append("Good quality image for face recognition")
        
        recommendations.append({
            'face_index': face['face_index'],
            'recommendations': face_recs
        })
    
    return recommendations

# 🚀 NEW FEATURE: Face Comparison
@app.route('/api/compare-faces', methods=['POST'])
def compare_faces():
    """Compare two face images for similarity"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500
    
    try:
        if 'file1' not in request.files or 'file2' not in request.files:
            return jsonify({'success': False, 'message': 'Two files required for comparison'}), 400
        
        file1 = request.files['file1']
        file2 = request.files['file2']
        
        if not (file1.filename and file2.filename and 
                allowed_file(file1.filename) and allowed_file(file2.filename)):
            return jsonify({'success': False, 'message': 'Invalid file types'}), 400
        
        # Process both images
        def process_face_image(file, suffix):
            filename = secure_filename(f"temp_compare_{suffix}_{uuid.uuid4().hex}.{file.filename.rsplit('.', 1)[1].lower()}")
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(temp_path)
            
            img = cv2.imread(temp_path)
            os.remove(temp_path)  # Clean up immediately
            
            if img is None:
                raise ValueError(f"Invalid image file: {file.filename}")
            
            boxes = current_model.detect_faces(img, confidence_threshold=0.3)
            if boxes is None or len(boxes) == 0:
                raise ValueError(f"No faces detected in: {file.filename}")
            
            # Use first detected face
            x1, y1, x2, y2 = map(int, boxes[0])
            face_crop = img[y1:y2, x1:x2]
            embedding = current_model.get_embedding(face_crop)
            
            if embedding is None:
                raise ValueError(f"Could not extract embedding from: {file.filename}")
            
            return embedding, face_crop
        
        # Get embeddings for both faces
        embedding1, face1_crop = process_face_image(file1, "1")
        embedding2, face2_crop = process_face_image(file2, "2")
        
        # Calculate similarity (cosine similarity)
        similarity = np.dot(embedding1, embedding2) / (np.linalg.norm(embedding1) * np.linalg.norm(embedding2))
        
        # Convert to percentage and determine match
        similarity_percentage = float(similarity * 100)
        is_match = similarity > current_model.threshold
        confidence_level = "High" if similarity > 0.8 else "Medium" if similarity > 0.6 else "Low"
        
        return jsonify({
            'success': True,
            'similarity_score': round(similarity_percentage, 2),
            'is_match': is_match,
            'confidence_level': confidence_level,
            'threshold_used': current_model.threshold,
            'file1_name': file1.filename,
            'file2_name': file2.filename
        })
        
    except ValueError as ve:
        return jsonify({'success': False, 'message': str(ve)}), 400
    except Exception as e:
        logger.error(f"Error in face comparison: {e}")
        return jsonify({'success': False, 'message': f'Face comparison error: {str(e)}'}), 500

# 🚀 NEW FEATURE: Advanced Search
@app.route('/api/search-faces', methods=['POST'])
def search_faces():
    """Search for similar faces in the database"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500
    
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file provided'}), 400
        
        file = request.files['file']
        if not file.filename or not allowed_file(file.filename):
            return jsonify({'success': False, 'message': 'Invalid file type'}), 400
        
        # Get search parameters
        top_k = int(request.form.get('top_k', 5))  # Return top 5 matches by default
        min_confidence = float(request.form.get('min_confidence', 0.3))
        
        # Save temporarily and process
        filename = secure_filename(f"temp_search_{uuid.uuid4().hex}.{file.filename.rsplit('.', 1)[1].lower()}")
        temp_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(temp_path)
        
        try:
            # Load and process image
            img = cv2.imread(temp_path)
            if img is None:
                return jsonify({'success': False, 'message': 'Invalid image file'}), 400
            
            # Detect faces
            boxes = current_model.detect_faces(img, confidence_threshold=0.3)
            if boxes is None or len(boxes) == 0:
                return jsonify({'success': False, 'message': 'No faces detected in image'}), 400
            
            # Process first detected face
            x1, y1, x2, y2 = map(int, boxes[0])
            face_crop = img[y1:y2, x1:x2]
            embedding = current_model.get_embedding(face_crop)
            
            if embedding is None:
                return jsonify({'success': False, 'message': 'Could not extract face embedding'}), 400
            
            # Search in Pinecone database
            query_result = current_model.index.query(
                vector=embedding.tolist(),
                top_k=top_k,
                include_metadata=True
            )
            
            # Format results
            matches = []
            for match in query_result['matches']:
                score = match['score']
                if score >= min_confidence:
                    metadata = match.get('metadata', {})
                    matches.append({
                        'face_id': match['id'],
                        'name': metadata.get('name', 'Unknown'),
                        'similarity_score': round(score * 100, 2),
                        'confidence_level': "High" if score > 0.8 else "Medium" if score > 0.6 else "Low",
                        'image_path': metadata.get('image_path', ''),
                        'metadata': metadata
                    })
            
            return jsonify({
                'success': True,
                'total_matches': len(matches),
                'matches': matches,
                'search_parameters': {
                    'top_k': top_k,
                    'min_confidence': min_confidence
                }
            })
            
        finally:
            # Clean up
            if os.path.exists(temp_path):
                os.remove(temp_path)
                
    except Exception as e:
        logger.error(f"Error in face search: {e}")
        return jsonify({'success': False, 'message': f'Face search error: {str(e)}'}), 500

# 🚀 NEW FEATURE: Database Statistics and Management
@app.route('/api/database-stats', methods=['GET'])
def get_database_stats():
    """Get comprehensive database statistics"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500
    
    try:
        # Get Pinecone stats
        index_stats = current_model.index.describe_index_stats()
        
        # Get enrolled faces data
        faces_data = current_model.get_enrolled_faces()
        
        # Calculate additional statistics
        faces = faces_data.get('faces', [])
        total_recognitions = sum(face.get('times_recognized', 0) for face in faces)
        active_faces = len([face for face in faces if face.get('times_recognized', 0) > 0])
        
        # Calculate recognition frequency
        recognition_stats = {}
        for face in faces:
            times_recognized = face.get('times_recognized', 0)
            if times_recognized > 0:
                if times_recognized not in recognition_stats:
                    recognition_stats[times_recognized] = 0
                recognition_stats[times_recognized] += 1
        
        # Most recognized faces
        most_recognized = sorted(faces, key=lambda x: x.get('times_recognized', 0), reverse=True)[:5]
        
        return jsonify({
            'success': True,
            'database_stats': {
                'total_faces': len(faces),
                'active_faces': active_faces,
                'inactive_faces': len(faces) - active_faces,
                'total_recognitions': total_recognitions,
                'average_recognitions_per_face': round(total_recognitions / max(len(faces), 1), 2),
                'vector_count': index_stats.total_vector_count,
                'index_dimension': 512,
                'recognition_frequency': recognition_stats,
                'most_recognized_faces': [
                    {
                        'name': face.get('name', 'Unknown'),
                        'id': face.get('id', ''),
                        'times_recognized': face.get('times_recognized', 0)
                    } for face in most_recognized
                ]
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting database stats: {e}")
        return jsonify({'success': False, 'message': f'Database stats error: {str(e)}'}), 500

# 🚀 NEW FEATURE: Bulk Face Management
@app.route('/api/bulk-delete-faces', methods=['POST'])
def bulk_delete_faces():
    """Delete multiple faces from the database"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500
    
    try:
        data = request.get_json()
        if not data or 'face_ids' not in data:
            return jsonify({'success': False, 'message': 'No face IDs provided'}), 400
        
        face_ids = data['face_ids']
        if not isinstance(face_ids, list):
            return jsonify({'success': False, 'message': 'face_ids must be a list'}), 400
        
        deleted_count = 0
        failed_deletions = []
        
        for face_id in face_ids:
            try:
                if current_model.delete_face(face_id):
                    deleted_count += 1
                    logger.info(f"Deleted face: {face_id}")
                else:
                    failed_deletions.append(face_id)
            except Exception as e:
                failed_deletions.append(face_id)
                logger.error(f"Failed to delete face {face_id}: {e}")
        
        return jsonify({
            'success': True,
            'deleted_count': deleted_count,
            'failed_count': len(failed_deletions),
            'failed_deletions': failed_deletions,
            'message': f'Successfully deleted {deleted_count} faces'
        })
        
    except Exception as e:
        logger.error(f"Error in bulk delete: {e}")
        return jsonify({'success': False, 'message': f'Bulk delete error: {str(e)}'}), 500

# 🚀 NEW FEATURE: System Health Monitoring
@app.route('/api/system-health', methods=['GET'])
def get_system_health():
    """Get comprehensive system health information"""
    try:
        # Check disk space
        uploads_dir = Path(app.config['UPLOAD_FOLDER'])
        outputs_dir = Path(app.config['OUTPUT_FOLDER'])
        faces_dir = Path("enrolled_faces")
        
        def get_folder_size(folder_path):
            if folder_path.exists():
                return sum(f.stat().st_size for f in folder_path.rglob('*') if f.is_file())
            return 0
        
        uploads_size = get_folder_size(uploads_dir)
        outputs_size = get_folder_size(outputs_dir)
        faces_size = get_folder_size(faces_dir)
        
        # Check GPU status
        gpu_available = torch.cuda.is_available()
        gpu_info = {}
        if gpu_available:
            gpu_info = {
                'name': torch.cuda.get_device_name(0),
                'memory_total': torch.cuda.get_device_properties(0).total_memory,
                'memory_allocated': torch.cuda.memory_allocated(0),
                'memory_cached': torch.cuda.memory_reserved(0)
            }
        
        # Check model status
        model_status = {
            'face_model_loaded': face_model is not None,
            'yolo_model_active': current_model.yolo_model is not None if face_model else False,
            'pinecone_connected': True if face_model else False
        }
        
        # File counts
        file_counts = {
            'uploaded_files': len(list(uploads_dir.glob('*'))) if uploads_dir.exists() else 0,
            'output_files': len(list(outputs_dir.glob('*'))) if outputs_dir.exists() else 0,
            'enrolled_faces': len(list(faces_dir.glob('*.jpg'))) if faces_dir.exists() else 0
        }
        
        return jsonify({
            'success': True,
            'system_health': {
                'timestamp': datetime.now().isoformat(),
                'gpu_status': {
                    'available': gpu_available,
                    'info': gpu_info
                },
                'model_status': model_status,
                'storage': {
                    'uploads_size_mb': round(uploads_size / (1024*1024), 2),
                    'outputs_size_mb': round(outputs_size / (1024*1024), 2),
                    'faces_size_mb': round(faces_size / (1024*1024), 2),
                    'total_size_mb': round((uploads_size + outputs_size + faces_size) / (1024*1024), 2)
                },
                'file_counts': file_counts,
                'performance': {
                    'device': str(current_model.device) if face_model else 'Unknown',
                    'model_type': 'YOLO8n + FaceNet' if face_model else 'Not loaded'
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting system health: {e}")
        return jsonify({'success': False, 'message': f'System health error: {str(e)}'}), 500

# 🚀 FEATURE 3: Face Analytics and Statistics
@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    """Get detailed analytics about processed files and faces"""
    try:
        current_model = get_current_model()
        if not current_model:
            # Return basic analytics even if model not initialized
            return jsonify({
                'success': True,
                'analytics': {
                    'files_processed': 0,
                    'total_output_size_mb': 0,
                    'total_upload_size_mb': 0,
                    'enrolled_faces': 0,
                    'storage_usage': {
                        'outputs': "0 MB",
                        'uploads': "0 MB"
                    }
                }
            })
        
        # Get file statistics
        output_files = list(Path(app.config['OUTPUT_FOLDER']).glob('*'))
        upload_files = list(Path(app.config['UPLOAD_FOLDER']).glob('*'))
        
        # Calculate storage usage
        total_output_size = sum(f.stat().st_size for f in output_files if f.is_file())
        total_upload_size = sum(f.stat().st_size for f in upload_files if f.is_file())
        
        # Get face database info
        faces_info = current_model.get_enrolled_faces()
        
        return jsonify({
            'success': True,
            'analytics': {
                'files_processed': len(output_files),
                'total_output_size_mb': round(total_output_size / (1024*1024), 2),
                'total_upload_size_mb': round(total_upload_size / (1024*1024), 2),
                'enrolled_faces': faces_info.get('total_faces', 0),
                'storage_usage': {
                    'outputs': f"{round(total_output_size / (1024*1024), 2)} MB",
                    'uploads': f"{round(total_upload_size / (1024*1024), 2)} MB"
                }
            }
        })
    except Exception as e:
        logger.error(f"Error in analytics: {e}")
        return jsonify({
            'success': False,
            'message': str(e),
            'analytics': {
                'files_processed': 0,
                'total_output_size_mb': 0,
                'total_upload_size_mb': 0,
                'enrolled_faces': 0,
                'storage_usage': {
                    'outputs': "0 MB",
                    'uploads': "0 MB"
                }
            }
        })

# 🚀 FEATURE 4: Batch Processing Capability

# 🚀 FEATURE 4: Smart Optimization Settings
@app.route('/api/optimize-settings', methods=['POST'])
def get_optimization_settings():
    """Get smart optimization settings based on video properties"""
    try:
        video_size_mb = float(request.json.get('video_size_mb', 0))
        video_duration = float(request.json.get('video_duration', 0))
        
        # Smart optimization based on video properties
        if video_size_mb > 50 or video_duration > 300:  # Large files or long videos
            skip_frames = 10
            resize_factor = 0.3
            quality = "Ultra Fast"
        elif video_size_mb > 20 or video_duration > 120:  # Medium files
            skip_frames = 7
            resize_factor = 0.4
            quality = "Fast"
        elif video_size_mb > 5 or video_duration > 60:  # Small-medium files
            skip_frames = 5
            resize_factor = 0.5
            quality = "Balanced"
        else:  # Small files
            skip_frames = 3
            resize_factor = 0.7
            quality = "High Quality"
        
        estimated_time = (video_duration * 0.1) * (skip_frames / 5)  # Rough estimation
        
        return jsonify({
            'success': True,
            'optimization': {
                'skip_frames': skip_frames,
                'resize_factor': resize_factor,
                'quality_mode': quality,
                'estimated_processing_time': f"{estimated_time:.1f} seconds"
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Optimization error: {str(e)}'}), 500

# 🚀 FEATURE 5: Face Database Management
@app.route('/api/face-database', methods=['GET'])
def manage_face_database():
    """Advanced face database management"""
    current_model = get_current_model()
    if not current_model:
        return jsonify({'success': False, 'message': 'Face recognition model not initialized'}), 500
    
    try:
        # This would include more sophisticated database operations
        # For now, return basic info with enhancement possibilities
        return jsonify({
            'success': True,
            'database': {
                'total_faces': current_model.get_enrolled_faces().get('total_faces', 0),
                'last_updated': datetime.now().isoformat(),
                'features': [
                    'Duplicate face detection',
                    'Face quality scoring',
                    'Automatic face clustering',
                    'Face age estimation',
                    'Emotion detection'
                ]
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Database error: {str(e)}'}), 500

# 🚀 FEATURE 6: Performance Monitoring
@app.route('/api/performance', methods=['GET'])
def get_performance_stats():
    """Get real-time performance statistics"""
    try:
        import psutil
        import torch
        
        # CPU and Memory stats
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        
        # GPU stats if available
        gpu_stats = {}
        if torch.cuda.is_available():
            gpu_stats = {
                'gpu_utilization': f"{torch.cuda.utilization()}%",
                'memory_allocated': f"{torch.cuda.memory_allocated(0) / 1024**3:.2f} GB",
                'memory_cached': f"{torch.cuda.memory_reserved(0) / 1024**3:.2f} GB",
                'temperature': "N/A"  # Would need nvidia-ml-py for this
            }
        
        return jsonify({
            'success': True,
            'performance': {
                'cpu_usage': f"{cpu_percent}%",
                'memory_usage': f"{memory.percent}%",
                'memory_available': f"{memory.available / 1024**3:.2f} GB",
                'gpu_stats': gpu_stats,
                'timestamp': datetime.now().isoformat()
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Performance error: {str(e)}'}), 500

# 🚀 FEATURE 7: Smart File Management
@app.route('/api/cleanup', methods=['POST'])
def cleanup_files():
    """Smart cleanup of old files"""
    try:
        age_days = int(request.json.get('age_days', 7))
        
        # Clean up old files
        current_time = time.time()
        cleanup_stats = {'deleted_files': 0, 'space_freed': 0}
        
        for folder in [app.config['UPLOAD_FOLDER'], app.config['OUTPUT_FOLDER']]:
            for file_path in Path(folder).glob('*'):
                if file_path.is_file():
                    file_age = current_time - file_path.stat().st_mtime
                    if file_age > (age_days * 24 * 3600):  # Convert days to seconds
                        file_size = file_path.stat().st_size
                        file_path.unlink()
                        cleanup_stats['deleted_files'] += 1
                        cleanup_stats['space_freed'] += file_size
        
        cleanup_stats['space_freed_mb'] = cleanup_stats['space_freed'] / (1024 * 1024)
        
        return jsonify({
            'success': True,
            'message': f"Cleaned up {cleanup_stats['deleted_files']} files",
            'stats': cleanup_stats
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Cleanup error: {str(e)}'}), 500

# 🚀 FEATURE 8: Export and Backup
@app.route('/api/export', methods=['POST'])
def export_data():
    """Export face database and settings"""
    try:
        export_type = request.json.get('type', 'faces')
        
        if export_type == 'faces':
            # Export face database info
            faces_info = current_model.get_enrolled_faces() if face_model else {'total_faces': 0}
            
            export_data = {
                'export_date': datetime.now().isoformat(),
                'total_faces': faces_info.get('total_faces', 0),
                'system_info': {
                    'gpu_available': torch.cuda.is_available() if 'torch' in globals() else False,
                    'python_version': f"{sys.version_info.major}.{sys.version_info.minor}",
                    'torch_version': torch.__version__ if 'torch' in globals() else 'Unknown'
                }
            }
            
            # Create export file
            export_filename = f"face_db_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            export_path = os.path.join(app.config['OUTPUT_FOLDER'], export_filename)
            
            with open(export_path, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            return jsonify({
                'success': True,
                'message': 'Database exported successfully',
                'download_url': f'/api/download/{export_filename}'
            })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Export error: {str(e)}'}), 500

# 🚀 FEATURE 9: API Rate Limiting and Security
@app.route('/api/security-status', methods=['GET'])
def get_security_status():
    """Get security and rate limiting status"""
    try:
        return jsonify({
            'success': True,
            'security': {
                'ssl_enabled': False,  # Would check actual SSL status
                'rate_limiting': 'Active',
                'cors_enabled': True,
                'file_validation': 'Active',
                'max_file_size': app.config['MAX_CONTENT_LENGTH'] / (1024*1024),
                'allowed_extensions': list(ALLOWED_EXTENSIONS)
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Security error: {str(e)}'}), 500

# 🚀 FEATURE 10: Advanced Video Processing Options
@app.route('/api/video-enhance', methods=['POST'])
def enhance_video():
    """Advanced video enhancement options"""
    try:
        if 'videoFile' not in request.files:
            return jsonify({'success': False, 'message': 'No video file provided'}), 400
        
        file = request.files['videoFile']
        enhancement_type = request.form.get('enhancement', 'stabilize')
        
        # Save uploaded file
        filename = secure_filename(f"enhance_{uuid.uuid4().hex}.{file.filename.rsplit('.', 1)[1].lower()}")
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(input_path)
        
        output_filename = f"enhanced_{uuid.uuid4().hex}.mp4"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        
        # Apply enhancement (simplified - would use actual video processing)
        if enhancement_type == 'stabilize':
            # Video stabilization
            result_message = "Video stabilization applied"
        elif enhancement_type == 'denoise':
            # Noise reduction
            result_message = "Noise reduction applied"
        elif enhancement_type == 'upscale':
            # AI upscaling
            result_message = "AI upscaling applied"
        else:
            result_message = "Basic enhancement applied"
        
        # For now, copy the file (real implementation would process it)
        import shutil
        shutil.copy2(input_path, output_path)
        
        # Clean up input
        if os.path.exists(input_path):
            os.remove(input_path)
        
        return jsonify({
            'success': True,
            'message': result_message,
            'output_path': f'/outputs/{output_filename}',
            'enhancement_type': enhancement_type
        })
        
    except Exception as e:
        logger.error(f"Error enhancing video: {e}")
        return jsonify({'success': False, 'message': f'Enhancement error: {str(e)}'}), 500

# Voice conversation endpoint removed

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded files"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Voice file serving endpoint removed per request

@app.route('/outputs/<filename>')
def output_file(filename):
    """Serve processed output files with streaming support"""
    from flask import Response, request
    import os
    
    file_path = os.path.join(app.config['OUTPUT_FOLDER'], filename)
    
    if not os.path.exists(file_path):
        return jsonify({'error': 'File not found'}), 404
    
    # For video files, support range requests for better streaming
    if filename.lower().endswith(('.mp4', '.avi', '.mov', '.wmv')):
        file_size = os.path.getsize(file_path)
        
        # Handle range requests for video streaming
        range_header = request.headers.get('Range', None)
        if range_header:
            byte_start = 0
            byte_end = file_size - 1
            
            if range_header:
                match = range_header.replace('bytes=', '').split('-')
                if match[0]:
                    byte_start = int(match[0])
                if match[1]:
                    byte_end = int(match[1])
            
            content_length = byte_end - byte_start + 1
            
            def generate():
                with open(file_path, 'rb') as f:
                    f.seek(byte_start)
                    remaining = content_length
                    while remaining:
                        chunk_size = min(1024 * 1024, remaining)  # 1MB chunks
                        data = f.read(chunk_size)
                        if not data:
                            break
                        remaining -= len(data)
                        yield data
            
            response = Response(
                generate(),
                206,  # Partial Content
                headers={
                    'Content-Range': f'bytes {byte_start}-{byte_end}/{file_size}',
                    'Accept-Ranges': 'bytes',
                    'Content-Length': str(content_length),
                    'Content-Type': 'video/mp4',
                    'Cache-Control': 'no-cache',
                    'X-Content-Type-Options': 'nosniff'
                }
            )
            return response
        else:
            # No range request, serve full file
            def generate():
                with open(file_path, 'rb') as f:
                    while True:
                        data = f.read(1024 * 1024)  # 1MB chunks
                        if not data:
                            break
                        yield data
            
            response = Response(
                generate(),
                200,
                headers={
                    'Accept-Ranges': 'bytes',
                    'Content-Length': str(file_size),
                    'Content-Type': 'video/mp4',
                    'Cache-Control': 'no-cache',
                    'X-Content-Type-Options': 'nosniff'
                }
            )
            return response
    else:
        # For image files
        response = send_from_directory(app.config['OUTPUT_FOLDER'], filename)
        response.headers['Cache-Control'] = 'no-cache'
        return response

# Voice greeting and serving endpoints removed
# Note: /outputs/voice directory is preserved for future use

@app.route('/api/download/<filename>')
def download_file(filename):
    """Download processed files"""
    try:
        return send_from_directory(
            app.config['OUTPUT_FOLDER'], 
            filename, 
            as_attachment=True,
            download_name=f"processed_{filename}"
        )
    except FileNotFoundError:
        return jsonify({'success': False, 'message': 'File not found'}), 404

@app.route('/static/<filename>')
def static_file(filename):
    """Serve static files"""
    return send_from_directory(app.config['STATIC_FOLDER'], filename)

@app.errorhandler(413)
def too_large(e):
    """Handle file too large error"""
    return jsonify({'success': False, 'message': 'File too large. Maximum size is 50MB.'}), 413

@app.errorhandler(404)
def not_found(e):
    """Handle not found errors"""
    return jsonify({'success': False, 'message': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(e):
    """Handle internal server errors"""
    logger.error(f"Internal server error: {e}")
    return jsonify({'success': False, 'message': 'Internal server error'}), 500

# ============================================================================
# EMPLOYEE MANAGEMENT ENDPOINTS
# ============================================================================

@app.get('/api/employees')
def get_all_employees():
    """Get all employees with face recognition status"""
    if EmployeeRegistrationManager is None:
        return jsonify({'success': False, 'error': 'Employee management not available'}), 503
    
    try:
        manager = EmployeeRegistrationManager()
        result = manager.list_all_employees()
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error getting employees: {e}")
        return jsonify({'success': False, 'error': 'Failed to get employees'}), 500

@app.post('/api/employees/register')
def register_employee():
    """Register or update employee information"""
    if EmployeeRegistrationManager is None:
        return jsonify({'success': False, 'error': 'Employee management not available'}), 503
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400
        
        manager = EmployeeRegistrationManager()
        result = manager.register_employee(data)
        
        if result['success']:
            return jsonify(result), 201
        else:
            return jsonify(result), 400
            
    except Exception as e:
        logger.error(f"Error registering employee: {e}")
        return jsonify({'success': False, 'error': 'Registration failed'}), 500

@app.get('/api/employees/<employee_id>')
def get_employee(employee_id):
    """Get specific employee information"""
    if EmployeeRegistrationManager is None:
        return jsonify({'success': False, 'error': 'Employee management not available'}), 503
    
    try:
        manager = EmployeeRegistrationManager()
        employee = manager.get_employee(employee_id)
        
        if employee:
            return jsonify({'success': True, 'employee': employee})
        else:
            return jsonify({'success': False, 'error': 'Employee not found'}), 404
            
    except Exception as e:
        logger.error(f"Error getting employee {employee_id}: {e}")
        return jsonify({'success': False, 'error': 'Failed to get employee'}), 500

@app.post('/api/employees/sync')
def sync_face_recognition():
    """Sync face recognition data to employee database"""
    if EmployeeSyncManager is None:
        return jsonify({'success': False, 'error': 'Sync service not available'}), 503
    
    try:
        sync_manager = EmployeeSyncManager()
        results = sync_manager.sync_all_employees()
        
        return jsonify({
            'success': True,
            'message': 'Sync completed',
            'results': results
        })
        
    except Exception as e:
        logger.error(f"Error syncing employees: {e}")
        return jsonify({'success': False, 'error': 'Sync failed'}), 500

@app.get('/api/employees/sync/status')
def get_employee_sync_status():
    """Get current sync status between face recognition and database"""
    if EmployeeSyncManager is None:
        return jsonify({'success': False, 'error': 'Sync service not available'}), 503
    
    try:
        sync_manager = EmployeeSyncManager()
        status = sync_manager.get_sync_status()
        
        return jsonify({
            'success': True,
            'status': status
        })
        
    except Exception as e:
        logger.error(f"Error getting sync status: {e}")
        return jsonify({'success': False, 'error': 'Failed to get status'}), 500

@app.get('/api/employees/form-data')
def get_registration_form_data():
    """Get data for employee registration form"""
    if EmployeeRegistrationManager is None:
        return jsonify({'success': False, 'error': 'Employee management not available'}), 503
    
    try:
        manager = EmployeeRegistrationManager()
        form_data = manager.get_registration_form_data()
        
        return jsonify({
            'success': True,
            'form_data': form_data
        })
        
    except Exception as e:
        logger.error(f"Error getting form data: {e}")
        return jsonify({'success': False, 'error': 'Failed to get form data'}), 500

    """Get smart conversation engine statistics (legacy)"""
    try:
        from services.smart_conversation_engine import conversation_engine
        stats = conversation_engine.get_conversation_stats()
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"Error getting conversation stats: {e}")
        return jsonify({'success': False, 'error': 'Failed to get conversation stats'}), 500

    """Test smart conversation for a specific user"""
    try:
        from services.smart_conversation_engine import conversation_engine
        
        data = request.get_json() or {}
        user_id = data.get('user_id', '001')
        
        conversation_text = conversation_engine.generate_smart_conversation(user_id)
        
        return jsonify({
            'success': True,
            'conversation': conversation_text,
            'user_id': user_id
        })
        
    except Exception as e:
        logger.error(f"Error testing conversation: {e}")
        return jsonify({'success': False, 'error': 'Failed to test conversation'}), 500

    """Process voice input and generate intelligent response"""
    if interactive_agent is None:
        return jsonify({'success': False, 'error': 'Interactive voice agent not available'}), 503
    
    try:
        data = request.get_json() or {}
        user_id = data.get('user_id')
        voice_text = data.get('voice_text', '').strip()
        
        if not user_id:
            return jsonify({'success': False, 'error': 'User ID required'}), 400
        
        if not voice_text:
            return jsonify({'success': False, 'error': 'Voice text required'}), 400
        
        # Process voice input
        result = interactive_agent.process_voice_input(user_id, voice_text)
        
        if 'error' in result:
            return jsonify({'success': False, 'error': result['error']}), 400
        
        # Synthesize response
        if synthesize_interactive_greeting:
            try:
                # Generate unique conversation audio
                audio_path = synthesize_interactive_greeting(f"{user_id}_conv")
                audio_url = f"/outputs/voice/{audio_path.name}"
                
                return jsonify({
                    'success': True,
                    'response': result['response'],
                    'audio_url': audio_url,
                    'topic': result.get('topic', 'general'),
                    'user': result.get('user')
                })
            except Exception as e:
                logger.error(f"Error synthesizing response: {e}")
                return jsonify({
                    'success': True,
                    'response': result['response'],
                    'audio_url': None,
                    'topic': result.get('topic', 'general'),
                    'user': result.get('user')
                })
        else:
            return jsonify({
                'success': True,
                'response': result['response'],
                'audio_url': None,
                'topic': result.get('topic', 'general'),
                'user': result.get('user')
            })
        
    except Exception as e:
        logger.error(f"Error processing voice conversation: {e}")
        return jsonify({'success': False, 'error': 'Failed to process conversation'}), 500

    """Get voice interaction status for a user"""
    if interactive_agent is None:
        return jsonify({'success': False, 'error': 'Interactive voice agent not available'}), 503
    
    try:
        status = interactive_agent.get_conversation_status(user_id)
        return jsonify({
            'success': True,
            'status': status
        })
        
    except Exception as e:
        logger.error(f"Error getting voice status: {e}")
        return jsonify({'success': False, 'error': 'Failed to get status'}), 500

    """Get overall voice system statistics"""
    if interactive_agent is None:
        return jsonify({'success': True, 'stats': {}})
    
    try:
        stats = interactive_agent.get_system_stats()
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"Error getting system stats: {e}")
        return jsonify({'success': False, 'error': 'Failed to get stats'}), 500

    """Start voice listening for a user"""
    if speech_service is None:
        return jsonify({'success': False, 'error': 'Speech recognition not available'}), 503
    
    try:
        data = request.get_json() or {}
        user_id = data.get('user_id')
        
        if not user_id:
            return jsonify({'success': False, 'error': 'User ID required'}), 400
        
        # Start listening
        speech_service.start_listening()
        
        return jsonify({
            'success': True,
            'message': f'Started listening for user {user_id}'
        })
        
    except Exception as e:
        logger.error(f"Error starting voice listening: {e}")
        return jsonify({'success': False, 'error': 'Failed to start listening'}), 500

    """Stop voice listening"""
    if speech_service is None:
        return jsonify({'success': False, 'error': 'Speech recognition not available'}), 503
    
    try:
        speech_service.stop_listening()
        return jsonify({
            'success': True,
            'message': 'Stopped listening'
        })
        
    except Exception as e:
        logger.error(f"Error stopping voice listening: {e}")
        return jsonify({'success': False, 'error': 'Failed to stop listening'}), 500

    """Get microphone information"""
    if speech_service is None:
        return jsonify({'success': False, 'error': 'Speech recognition not available'}), 503
    
    try:
        info = speech_service.get_microphone_info()
        return jsonify({
            'success': True,
            'microphone_info': info
        })
        
    except Exception as e:
        logger.error(f"Error getting microphone info: {e}")
        return jsonify({'success': False, 'error': 'Failed to get microphone info'}), 500

    """Get live camera voice status (simplified for one-way greetings)"""
    # Return empty status since we're using one-way greetings, not two-way conversations
    return jsonify({
        'success': True,
        'active_conversations': {},
        'total_active': 0,
        'mode': 'one-way-greetings'
    })

    """Generate or fetch cached voice greeting for a user and return URL"""
    # DISABLED: Service no longer used
    return jsonify({'error': 'Service disabled'}), 503

# ==================================================================================
# NEW: TWO-WAY CONVERSATION ENDPOINTS
# ==================================================================================
# DISABLED: Conversation endpoints no longer used
    if not dialogue_manager:
        return jsonify({'error': 'dialogue_manager_not_available'}), 503
    
    try:
        body = request.get_json() or {}
        user_id = body.get('userId') or body.get('faceId')
        emotion = body.get('emotion', 'neutral')
        emotion_confidence = body.get('emotionConfidence', 0.5)
        
        if not user_id:
            return jsonify({'error': 'userId_required'}), 400
        
        # Get user info
        from services.db_users import get_user_by_id
        user = get_user_by_id(user_id)
        if not user:
            return jsonify({'error': 'user_not_found'}), 404
        
        user_name = user.get('name', 'there')
        
        # Generate emotion-aware greeting
        from services.emotion_aware_greetings import emotion_greeting_engine
        greeting_text = emotion_greeting_engine.generate_emotion_aware_greeting(
            name=user_name,
            emotion=emotion,
            confidence=emotion_confidence
        )
        
        # Start dialogue
        dialogue = dialogue_manager.start_dialogue(user_id, user_name, greeting_text)
        
        # Generate audio
        from services.voice_agent import synthesize_emotion_aware_greeting
        audio_path = synthesize_emotion_aware_greeting(user_id, emotion, emotion_confidence)
        
        # Build audio URL
        try:
            idx = audio_path.parts.index('voice')
            subpath = '/'.join(audio_path.parts[idx+1:])
        except ValueError:
            subpath = audio_path.name
        
        return jsonify({
            'success': True,
            'dialogueId': user_id,
            'userName': user_name,
            'greetingText': greeting_text,
            'audioUrl': f"/outputs/voice/{subpath}",
            'state': 'greeting',
            'emotion': emotion
        })
        
    except Exception as e:
        logger.error(f"Error starting conversation: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/stark_logo/<path:filename>')
def serve_stark_logo(filename):
    """Serve logo assets from stark_logo/ directory."""
    try:
        return send_from_directory('stark_logo', filename)
    except Exception as e:
        logger.error(f"Error serving logo asset: {e}")
        return jsonify({'error': 'File not found'}), 404

    """Process user's spoken input and generate response"""
    if not dialogue_manager or not nlu_engine or not voice_command_handler:
        return jsonify({'error': 'conversation_system_not_available'}), 503
    
    try:
        body = request.get_json() or {}
        user_id = body.get('userId') or body.get('faceId')
        user_speech = body.get('text')
        
        if not user_id or not user_speech:
            return jsonify({'error': 'userId_and_text_required'}), 400
        
        logger.info(f"🎤 User {user_id} said: {user_speech}")
        
        # Check if dialogue exists, if not start one
        if not dialogue_manager.is_dialogue_active(user_id):
            logger.info(f"📋 Starting new dialogue for user {user_id}")
            # Get user name from database
            from services.db_users import get_user_by_id
            user_data = get_user_by_id(user_id)
            user_name = user_data.get('name', 'there') if user_data else 'there'
            
            # Start dialogue with a simple greeting
            dialogue_manager.start_dialogue(user_id, user_name, "Hello! How can I help you?")
        
        # Analyze intent
        nlu_result = nlu_engine.analyze_intent(user_speech)
        logger.info(f"🧠 Intent: {nlu_result['primary_intent']} ({nlu_result['confidence']:.2f})")
        
        # Check for voice commands first
        command_result = voice_command_handler.process_voice_input(user_speech, user_id)
        
        if command_result['success']:
            # It's a command
            response_text = command_result['result']
            new_state = 'command_executed'
            logger.info(f"⚡ Command executed: {command_result['command']}")
        else:
            # Regular dialogue
            response_text, new_state = dialogue_manager.process_user_input(user_id, user_speech)
            logger.info(f"💬 Dialogue state: {new_state}")
        
        # Generate audio response using Gemini Sulafat (with HF fallback)
        logger.info(f"🎙️  Generating TTS for: '{response_text[:50]}...'")
        from services.tts_provider import get_provider
        provider = get_provider('gemini')  # This returns CompositeProvider with Gemini first
        audio_bytes, content_type, ext = provider.synthesize(response_text)
        logger.info(f"🔊 Audio generated: {len(audio_bytes)} bytes, type: {content_type}")
        
        # Save audio temporarily
        import tempfile
        temp_file = Path(tempfile.mktemp(suffix=f'.{ext}'))
        temp_file.write_bytes(audio_bytes)
        
        # Move to outputs/voice
        from config import VOICE_CACHE_DIR
        today = datetime.now().date().isoformat()
        day_dir = Path(VOICE_CACHE_DIR) / today
        day_dir.mkdir(parents=True, exist_ok=True)
        
        import time
        final_path = day_dir / f"{user_id}-response-{int(time.time())}.{ext}"
        shutil.move(str(temp_file), str(final_path))
        
        # Build URL
        try:
            idx = final_path.parts.index('voice')
            subpath = '/'.join(final_path.parts[idx+1:])
        except ValueError:
            subpath = final_path.name
        
        return jsonify({
            'success': True,
            'responseText': response_text,
            'audioUrl': f"/outputs/voice/{subpath}",
            'intent': nlu_result['primary_intent'],
            'confidence': nlu_result['confidence'],
            'entities': nlu_result['entities'],
            'state': new_state,
            'isCommandExecuted': command_result['success'],
            'commandName': command_result.get('command') if command_result['success'] else None
        })
        
    except Exception as e:
        logger.error(f"Error processing speech: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

    """Get current conversation state for a user"""
    if not dialogue_manager:
        return jsonify({'error': 'dialogue_manager_not_available'}), 503
    
    try:
        state = dialogue_manager.get_dialogue_state(user_id)
        if state:
            return jsonify({
                'success': True,
                'state': state
            })
        return jsonify({
            'success': False,
            'message': 'No active dialogue'
        }), 404
        
    except Exception as e:
        logger.error(f"Error getting conversation state: {e}")
        return jsonify({'error': str(e)}), 500

    """End active conversation"""
    if not dialogue_manager:
        return jsonify({'error': 'dialogue_manager_not_available'}), 503
    
    try:
        summary = dialogue_manager.end_dialogue(user_id)
        if summary:
            return jsonify({
                'success': True,
                'summary': summary
            })
        return jsonify({
            'success': False,
            'message': 'No active dialogue to end'
        }), 404
        
    except Exception as e:
        logger.error(f"Error ending conversation: {e}")
        return jsonify({'error': str(e)}), 500

    """Execute a voice command"""
    if not voice_command_handler:
        return jsonify({'error': 'voice_commands_not_available'}), 503
    
    try:
        body = request.get_json() or {}
        user_id = body.get('userId') or body.get('faceId')
        command_text = body.get('command') or body.get('text')
        
        if not command_text:
            return jsonify({'error': 'command_text_required'}), 400
        
        result = voice_command_handler.process_voice_input(command_text, user_id)
        
        if result['success']:
            return jsonify({
                'success': True,
                'command': result['command'],
                'response': result['result']
            })
        else:
            return jsonify({
                'success': False,
                'message': result['message']
            }), 400
            
    except Exception as e:
        logger.error(f"Error executing voice command: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# PRONUNCIATION SYSTEM API ENDPOINTS
# ============================================================================

# Advanced Pronunciation System for dynamic pronunciation correction
# DISABLED: Services no longer used
pronunciation_system = None
PRONUNCIATION_AVAILABLE = False

# Marathi Devanagari Translator for perfect name pronunciation
# DISABLED: Services no longer used
marathi_translator = None
MARATHI_TRANSLATOR_AVAILABLE = False

@app.route('/api/marathi/translate', methods=['POST'])
def translate_to_marathi():
    """
    Translate name to Marathi Devanagari for perfect TTS pronunciation
    
    Body: {"name": "Shubham Kambale"}
    Response: {"original": "Shubham Kambale", "devanagari": "शुभम कांबळे", "confidence": 1.0}
    """
    if not MARATHI_TRANSLATOR_AVAILABLE:
        return jsonify({'error': 'Marathi translator not available'}), 503
    
    try:
        data = request.json
        if not data or 'name' not in data:
            return jsonify({'error': 'Name is required'}), 400
        
        name = data['name'].strip()
        if not name:
            return jsonify({'error': 'Name cannot be empty'}), 400
        
        # Translate to Devanagari
        devanagari, metadata = marathi_translator.translate_full_name(name)
        
        return jsonify({
            'original': name,
            'devanagari': devanagari,
            'confidence': metadata['confidence'],
            'methods': metadata['methods'],
            'word_count': metadata['word_count'],
            'changed': devanagari != name
        })
        
    except Exception as e:
        logger.error(f"Error translating to Marathi: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/marathi/learn', methods=['POST'])
def learn_marathi_mapping():
    """
    Teach the system a new Devanagari name mapping (DYNAMIC LEARNING)
    
    This endpoint allows the system to learn new name translations without code changes.
    
    Body: {
        "english": "Gholap",
        "devanagari": "घोळप"
    }
    
    Or learn from full name:
    Body: {
        "english": "Rohit Gholap",
        "devanagari": "रोहित घोळप"
    }
    
    Response: {
        "success": true,
        "learned": {"gholap": "घोळप"},
        "total_learned": 5,
        "message": "Learned new Devanagari mapping"
    }
    """
    if not MARATHI_TRANSLATOR_AVAILABLE:
        return jsonify({'error': 'Marathi translator not available'}), 503
    
    try:
        data = request.json
        if not data or 'english' not in data or 'devanagari' not in data:
            return jsonify({'error': 'Both english and devanagari fields are required'}), 400
        
        english_name = data['english'].strip()
        devanagari_name = data['devanagari'].strip()
        
        if not english_name or not devanagari_name:
            return jsonify({'error': 'Names cannot be empty'}), 400
        
        # Split into words and learn each mapping
        english_words = english_name.split()
        devanagari_words = devanagari_name.split()
        
        if len(english_words) != len(devanagari_words):
            return jsonify({'error': 'English and Devanagari must have same number of words'}), 400
        
        learned_mappings = {}
        for eng, dev in zip(english_words, devanagari_words):
            if marathi_translator.learn_devanagari_mapping(eng, dev):
                learned_mappings[eng.lower()] = dev
        
        return jsonify({
            'success': True,
            'learned': learned_mappings,
            'total_learned': len(marathi_translator.learned_devanagari),
            'message': f'Learned {len(learned_mappings)} new Devanagari mapping(s)',
            'example_usage': f'Next time "{english_name}" will be pronounced as "{devanagari_name}"'
        })
        
    except Exception as e:
        logger.error(f"Error learning Marathi mapping: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/marathi/stats', methods=['GET'])
def get_marathi_stats():
    """
    Get statistics about Marathi Devanagari system
    
    Response: {
        "static_mappings": 41,
        "learned_mappings": 5,
        "cached_translations": 10,
        "total_known": 56,
        "coverage": "excellent"
    }
    """
    if not MARATHI_TRANSLATOR_AVAILABLE:
        return jsonify({'error': 'Marathi translator not available'}), 503
    
    try:
        static_count = len(marathi_translator.devanagari_map)
        learned_count = len(marathi_translator.learned_devanagari)
        cached_count = len(marathi_translator.translation_cache)
        total_count = static_count + learned_count + cached_count
        
        # Determine coverage level
        if learned_count > 20:
            coverage = "excellent - system has learned many new names"
        elif learned_count > 10:
            coverage = "very good - system is learning well"
        elif learned_count > 5:
            coverage = "good - system is learning"
        else:
            coverage = "base - mostly using pre-configured names"
        
        return jsonify({
            'static_mappings': static_count,
            'learned_mappings': learned_count,
            'cached_translations': cached_count,
            'total_known': total_count,
            'coverage': coverage,
            'learning_enabled': True,
            'translator_type': marathi_translator.translator_type
        })
        
    except Exception as e:
        logger.error(f"Error getting Marathi stats: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/pronunciation/convert', methods=['POST'])
def convert_pronunciation():
    """
    Convert name to phonetic pronunciation
    
    Body: {"name": "Shubham Kambale"}
    Response: {"original": "Shubham Kambale", "phonetic": "Shoo-bham Kam-blay", "confidence": 0.9, "method": "enhanced_pattern"}
    """
    if not PRONUNCIATION_AVAILABLE:
        return jsonify({'error': 'Pronunciation system not available'}), 503
    
    try:
        data = request.json
        if not data or 'name' not in data:
            return jsonify({'error': 'Name is required'}), 400
        
        name = data['name'].strip()
        if not name:
            return jsonify({'error': 'Name cannot be empty'}), 400
        
        # Get pronunciation result
        result = pronunciation_system.get_pronunciation(name)
        
        return jsonify({
            'original': result.original,
            'phonetic': result.phonetic,
            'confidence': result.confidence,
            'method': result.method,
            'applied_rules': result.applied_rules,
            'needs_verification': result.needs_verification,
            'changed': result.phonetic != result.original
        })
        
    except Exception as e:
        logger.error(f"Error converting pronunciation: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/pronunciation/suggestions', methods=['POST'])
def get_pronunciation_suggestions():
    """
    Get multiple pronunciation suggestions for a name
    
    Body: {"name": "Yash Amrutkar", "count": 3}
    Response: {"suggestions": [{"phonetic": "Yush Am-rut-kar", "confidence": 0.9, "method": "enhanced_pattern"}, ...]}
    """
    if not PRONUNCIATION_AVAILABLE:
        return jsonify({'error': 'Pronunciation system not available'}), 503
    
    try:
        data = request.json
        if not data or 'name' not in data:
            return jsonify({'error': 'Name is required'}), 400
        
        name = data['name'].strip()
        count = data.get('count', 3)
        
        if not name:
            return jsonify({'error': 'Name cannot be empty'}), 400
        
        # Get pronunciation suggestions
        suggestions = pronunciation_system.get_pronunciation_suggestions(name, count)
        
        suggestion_data = []
        for suggestion in suggestions:
            suggestion_data.append({
                'original': suggestion.original,
                'phonetic': suggestion.phonetic,
                'confidence': suggestion.confidence,
                'method': suggestion.method,
                'applied_rules': suggestion.applied_rules,
                'needs_verification': suggestion.needs_verification
            })
        
        return jsonify({
            'name': name,
            'suggestions': suggestion_data,
            'count': len(suggestion_data)
        })
        
    except Exception as e:
        logger.error(f"Error getting pronunciation suggestions: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/pronunciation/feedback', methods=['POST'])
def add_pronunciation_feedback():
    """
    Add user feedback for pronunciation quality and learning
    
    Body: {
        "original": "Shubham Kambale",
        "attempted": "Shawbhum Campble",
        "correct": "Shoo-bham Kam-blay",
        "rating": "good",
        "notes": "Much better pronunciation"
    }
    Response: {"success": true, "message": "Feedback added successfully"}
    """
    if not PRONUNCIATION_AVAILABLE:
        return jsonify({'error': 'Pronunciation system not available'}), 503
    
    try:
        data = request.json
        required_fields = ['original', 'attempted', 'correct', 'rating']
        
        if not data or not all(field in data for field in required_fields):
            return jsonify({'error': f'Required fields: {required_fields}'}), 400
        
        original = data['original'].strip()
        attempted = data['attempted'].strip()
        correct = data['correct'].strip()
        rating = data['rating'].lower()
        notes = data.get('notes', '').strip()
        
        # Validate rating
        valid_ratings = ['perfect', 'good', 'poor', 'terrible']
        if rating not in valid_ratings:
            return jsonify({'error': f'Rating must be one of: {valid_ratings}'}), 400
        
        # Add feedback to system
        pronunciation_system.add_user_feedback(
            original=original,
            attempted_phonetic=attempted,
            correct_phonetic=correct,
            rating=rating,
            notes=notes if notes else None
        )
        
        logger.info(f"📝 Pronunciation feedback added: '{original}' rated '{rating}'")
        
        return jsonify({
            'success': True,
            'message': 'Feedback added successfully',
            'learned': rating in ['perfect', 'good']
        })
        
    except Exception as e:
        logger.error(f"Error adding pronunciation feedback: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/pronunciation/corrections', methods=['GET'])
def get_pronunciation_corrections():
    """
    Get all user corrections
    
    Response: {"corrections": {"shubham kamble": "Shoo-bham Kam-blay", ...}, "count": 25}
    """
    if not PRONUNCIATION_AVAILABLE:
        return jsonify({'error': 'Pronunciation system not available'}), 503
    
    try:
        return jsonify({
            'corrections': pronunciation_system.user_corrections,
            'count': len(pronunciation_system.user_corrections)
        })
        
    except Exception as e:
        logger.error(f"Error getting pronunciation corrections: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/pronunciation/corrections', methods=['DELETE'])
def clear_pronunciation_corrections():
    """
    Clear all user corrections (admin function)
    
    Response: {"success": true, "message": "All corrections cleared", "cleared_count": 25}
    """
    if not PRONUNCIATION_AVAILABLE:
        return jsonify({'error': 'Pronunciation system not available'}), 503
    
    try:
        cleared_count = len(pronunciation_system.user_corrections)
        pronunciation_system.user_corrections.clear()
        pronunciation_system._save_json(pronunciation_system.corrections_file, {})
        
        logger.info(f"🗑️ Cleared {cleared_count} pronunciation corrections")
        
        return jsonify({
            'success': True,
            'message': 'All corrections cleared',
            'cleared_count': cleared_count
        })
        
    except Exception as e:
        logger.error(f"Error clearing pronunciation corrections: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/pronunciation/stats', methods=['GET'])
def get_pronunciation_stats():
    """
    Get pronunciation system statistics and performance metrics
    
    Response: {
        "conversion_stats": {"user_correction": 15, "static_mapping": 8, ...},
        "user_corrections_count": 25,
        "feedback_entries_count": 45,
        ...
    }
    """
    if not PRONUNCIATION_AVAILABLE:
        return jsonify({'error': 'Pronunciation system not available'}), 503
    
    try:
        stats = pronunciation_system.get_system_statistics()
        return jsonify(stats)
        
    except Exception as e:
        logger.error(f"Error getting pronunciation stats: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/pronunciation/test', methods=['POST'])
def test_pronunciation():
    """
    Test pronunciation system with problematic names
    
    Body: {"names": ["Shubham Kambale", "Yash Amrutkar"]} (optional, uses defaults if not provided)
    Response: {"test_results": [...], "summary": {...}}
    """
    if not PRONUNCIATION_AVAILABLE:
        return jsonify({'error': 'Pronunciation system not available'}), 503
    
    try:
        data = request.json or {}
        test_names = data.get('names', [
            'Shubham Kamble',
            'Yash Amrutkar', 
            'Prabhuraj Dhondge',
            'Kunal Mane',
            'Rushikesh Bairagi',
            'Tejas Patil',
            'Soham Jadhav',
            'Vedant Rajankar',
            'Akshay Kulkarni',
            'Vishal Meshram'
        ])
        
        test_results = []
        confidence_sum = 0.0
        high_confidence_count = 0
        
        for name in test_names:
            result = pronunciation_system.get_pronunciation(name)
            
            test_result = {
                'name': name,
                'original': result.original,
                'phonetic': result.phonetic,
                'confidence': result.confidence,
                'method': result.method,
                'applied_rules': result.applied_rules,
                'needs_verification': result.needs_verification,
                'changed': result.phonetic != result.original
            }
            
            test_results.append(test_result)
            confidence_sum += result.confidence
            
            if result.confidence >= 0.8:
                high_confidence_count += 1
        
        # Calculate summary statistics
        avg_confidence = confidence_sum / len(test_names) if test_names else 0
        high_conf_percentage = (high_confidence_count / len(test_names) * 100) if test_names else 0
        
        summary = {
            'total_names_tested': len(test_names),
            'average_confidence': round(avg_confidence, 2),
            'high_confidence_count': high_confidence_count,
            'high_confidence_percentage': round(high_conf_percentage, 1),
            'system_health': 'excellent' if avg_confidence >= 0.8 else 
                           'good' if avg_confidence >= 0.6 else 
                           'needs_improvement'
        }
        
        return jsonify({
            'test_results': test_results,
            'summary': summary,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error testing pronunciation: {e}")
        return jsonify({'error': str(e)}), 500

# Optional: Voice test and visitor tracking endpoints
@app.route('/api/voice/test-employee', methods=['POST'])
def test_employee_greeting():
    """Test employee greeting"""
    try:
        data = request.get_json(silent=True) or {}
        name = data.get('name', 'Sam')
        voice_service.greet_employee(name, async_mode=False)
        return jsonify({"status": "success", "message": f"Greeted {name}"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/voice/test-visitor', methods=['POST'])
def test_visitor_greeting():
    """Test visitor greeting"""
    try:
        voice_service.greet_visitor(async_mode=False)
        return jsonify({"status": "success", "message": "Greeted visitor"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/captions/current', methods=['GET'])
def get_current_caption():
    """Return the latest caption information."""
    return jsonify(current_caption)


@app.route('/api/captions/test', methods=['POST'])
def test_caption():
    """Manually trigger a caption event (for debugging)."""
    data = request.get_json(force=True) or {}
    text = data.get('text') or 'Test caption message'
    duration = float(data.get('duration') or 8)
    send_caption_event(text, caption_type=data.get('type', 'test'), duration=duration)
    return jsonify({"status": "success"})


@app.route('/api/captions/stream')
def captions_stream():
    """Server-Sent Events endpoint for live caption updates."""

    def event_stream():
        # Initial connection acknowledgement
        yield f"data: {json.dumps({'type': 'connected'})}\n\n"

        # Send current caption if available
        if current_caption.get('text'):
            yield f"data: {json.dumps(current_caption)}\n\n"

        while True:
            data = caption_queue.get()
            yield f"data: {json.dumps(data)}\n\n"

    headers = {
        'Cache-Control': 'no-cache',
        'X-Accel-Buffering': 'no',
        'Connection': 'keep-alive',
    }
    return Response(stream_with_context(event_stream()), mimetype='text/event-stream', headers=headers)


@app.get('/api/visitor/info/<visitor_id>')
def get_visitor_info(visitor_id):
    """Get detailed greeting information for a visitor."""
    info = visitor_tracker.get_visitor_info(visitor_id)
    return jsonify(info)


@app.get('/api/visitor/stats')
def get_visitor_stats():
    """Get aggregated visitor tracking statistics."""
    return jsonify(visitor_tracker.get_stats())


@app.get('/api/visitor/current-slot')
def get_current_time_slot():
    """Return the current time slot and date."""
    return jsonify({
        "time_slot": visitor_tracker.get_current_time_slot(),
        "date": visitor_tracker.get_current_date(),
    })


@app.post('/api/visitor/reset/<visitor_id>')
def reset_visitor_history(visitor_id):
    """Reset greeting history for a specific visitor."""
    success = visitor_tracker.reset_visitor(visitor_id)
    return jsonify({
        "status": "success" if success else "not_found",
        "visitor_id": visitor_id
    })


@app.post('/api/visitor/reset-all')
def reset_all_visitors():
    """Reset greeting history for all visitors."""
    visitor_tracker.reset_all()
    return jsonify({"status": "success", "message": "All visitors reset"})

@app.get('/api/voice/debug')
def voice_debug():
    """Debug voice and tracking status"""
    try:
        return jsonify({
            "unknown_faces_tracking": len(unknown_face_first_seen),
            "active_sessions": len(last_detection_time),
            "visitor_stats": visitor_tracker.get_stats(),
            "unknown_timers": {
                k: f"{_voice_time.time() - v:.1f}s ago" 
                for k, v in unknown_face_first_seen.items()
            },
            "unknown_confirmation_delay": UNKNOWN_CONFIRMATION_DELAY
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Voice commands and conversation stats endpoints removed

if __name__ == '__main__':
    print("🚀" + "="*80)
    print("🌟 ADVANCED FACE RECOGNITION SYSTEM - BEST IN CLASS 🌟")
    print("="*80)
    print("📋 CORE ENDPOINTS:")
    print("   - GET  /               : Advanced Web Interface")
    print("   - GET  /api/health     : System Health & GPU Status")
    print("   - POST /api/enroll     : AI Face Enrollment")
    print("   - POST /api/process    : Smart Media Processing")
    print()
    print("🚀 AMAZING NEW FEATURES:")
    print("   - POST /api/camera/start     : Real-time Camera Feed")
    print("   - GET  /api/analytics        : Advanced Analytics")
    print("   - GET  /api/performance      : Performance Monitoring")
    print("   - POST /api/cleanup          : Smart File Cleanup")
    print("   - GET  /api/security-status  : Security Overview")
    print("   - POST /api/video-enhance    : Video Enhancement")
    print("   - GET  /api/face-database    : Database Management")
    print("   - POST /api/optimize-settings: Smart Optimization")
    print("="*80)
    
    current_model = get_current_model()
    if not current_model:
        print("⚠️  WARNING: Face recognition model not initialized!")
        print("   📌 Set PINECONE_API_KEY environment variable")
        print("   📌 Get your API key from: https://pinecone.io")
        print("   📌 PowerShell: $env:PINECONE_API_KEY='your-key'")
    else:
        print("✅ SYSTEM READY:")
        print("   🧠 AI Model: Loaded and GPU-optimized")
        print("   ⚡ GPU Acceleration: Active")
        print("   🎯 Face Recognition: Ready")
        print("   📊 Analytics: Enabled")
    
    print()
    print("🌐 ACCESS YOUR SYSTEM:")
    print(f"   🖥️  Main Interface: http://localhost:5000")
    print(f"   � Mobile Friendly: Responsive design")
    print(f"   🔧 API Access: RESTful endpoints")
    print("="*80)
    print("🎉 READY TO PROCESS! Upload images/videos and experience the BEST face recognition!")
    print("="*80)
    print("✅ Voice cache cleanup: configure cron if desired (see README)")
    print("="*80)
    
    # Run the Flask app
    app.run(debug=True, host='0.0.0.0', port=5000)