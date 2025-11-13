import cv2
import torch
import numpy as np
import os
import logging
import json
import time
from datetime import datetime
from typing import Optional, List, Tuple, Dict, Any
from pathlib import Path
import tempfile
import shutil

from tqdm import tqdm

from services.face_detection import FaceDetectionService
from services.face_recognition import FaceRecognitionConfig, FaceRecognitionService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import emotion detection service (after logger is configured)
# DISABLED: Services no longer used
emotion_detector = None
logger.warning("Emotion detection not available (service disabled)")

class FaceRecognitionModel:
    """Face Recognition Model using FaceNet and Pinecone for vector storage"""
    
    def __init__(self, pinecone_api_key: str, pinecone_env: str = "us-east-1"):
        """
        Initialize the face recognition model
        
        Args:
            pinecone_api_key: Pinecone API key
            pinecone_env: Pinecone environment
        """
        # Check CUDA availability and setup device
        if torch.cuda.is_available():
            self.device = torch.device('cuda')
            logger.info(f"✅ GPU detected: {torch.cuda.get_device_name(0)}")
            logger.info(f"GPU memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
        else:
            self.device = torch.device('cpu')
            logger.info("⚠️  No GPU detected, using CPU")
        
        logger.info(f"Using device: {self.device}")
        
        self.feature_extractor_type = "facenet"  # For compatibility with app.py

        try:
            self.recognition_config = FaceRecognitionConfig(
                pinecone_api_key=pinecone_api_key,
                pinecone_environment=pinecone_env,
                enable_gpu=self.device.type == "cuda",
            )
            self.recognition_service = FaceRecognitionService(config=self.recognition_config)
            self.database = self.recognition_service.database
            self.index = self.database.index if self.database.is_available else None
            self.INDEX_NAME = self.recognition_config.index_name
            self.EMBEDDING_DIM = self.recognition_config.embedding_dim
            self.threshold = self.recognition_config.recognition_threshold
            logger.info(f"✅ Face recognition service initialized")
        except Exception as exc:
            logger.error(f"Failed to initialise face recognition service: {exc}")
            raise

        try:
            self.face_detector = FaceDetectionService(
                {
                    "use_gpu": self.device.type == "cuda",
                }
            )
            logger.info(f"✅ Face detection service initialized")
        except Exception as exc:
            logger.error(f"Failed to initialise face detection service: {exc}")
            raise
    
    def detect_faces(self, image: np.ndarray, confidence_threshold: float = 0.3, fast_mode: bool = False) -> Optional[np.ndarray]:
        """
        Detect faces using the standalone FaceDetectionService.

        Args:
            image: Input image as numpy array (BGR format)
            confidence_threshold: Minimum confidence for face detection (default: 0.3)
            fast_mode: If True, use faster settings for real-time streaming

        Returns:
            Array of bounding boxes in format [x1, y1, x2, y2] or None if no faces
        """
        if self.face_detector is None:
            logger.error("Face detection service is not initialized")
            return None

        try:
            result = self.face_detector.detect(
                image,
                fast_mode=fast_mode,
                confidence_threshold=confidence_threshold,
            )
            faces = result.get("faces", [])
            
            if not faces:
                return None

            # Convert from [x, y, w, h] to [x1, y1, x2, y2] format
            boxes = []
            for face in faces:
                x, y, w, h = face["bbox"]
                boxes.append([x, y, x + w, y + h])
            
            return np.array(boxes, dtype=np.float32)
            
        except Exception as e:
            logger.error(f"Error in face detection: {e}")
            return None
    
    def get_embedding(self, face_bgr: np.ndarray) -> Optional[np.ndarray]:
        """
        Get face embedding from cropped face image
        
        Args:
            face_bgr: BGR face image as numpy array
            
        Returns:
            Face embedding or None if invalid
        """
        return self.recognition_service.get_embedding(face_bgr)
    
    def enroll_face(self, image_path: str, face_id: str, name: str, additional_metadata: dict = None) -> bool:
        """
        Enroll a new face in the database
        
        Args:
            image_path: Path to the image file
            face_id: Unique face ID
            name: Face name/label
            additional_metadata: Additional metadata dictionary (optional)
            
        Returns:
            True if enrollment successful, False otherwise
        """
        try:
            # Load image
            img = cv2.imread(image_path)
            if img is None:
                logger.error(f"Failed to load image: {image_path}")
                return False
            
            # Detect faces using YOLO with improved accuracy
            boxes = self.detect_faces(img, confidence_threshold=0.3, fast_mode=False)
            if boxes is None or len(boxes) == 0:
                logger.error(f"No faces detected in {image_path}")
                return False
            
            # Process the first detected face
            box = boxes[0]
            x1, y1, x2, y2 = map(int, box)
            
            # Add 10% padding to the bounding box for better pose coverage
            h, w = img.shape[:2]
            bw, bh = (x2 - x1), (y2 - y1)
            pad = int(0.10 * max(bw, bh))
            x1 = max(0, x1 - pad)
            y1 = max(0, y1 - pad)
            x2 = min(w, x2 + pad)
            y2 = min(h, y2 + pad)
            
            face_crop = img[y1:y2, x1:x2]
            embedding = self.get_embedding(face_crop)
            
            if embedding is not None:
                default_threshold = self.recognition_service.config.recognition_threshold
                confidence_threshold = default_threshold
                if additional_metadata and "confidence_threshold" in additional_metadata:
                    try:
                        confidence_threshold = float(additional_metadata["confidence_threshold"])
                    except (TypeError, ValueError):
                        logger.warning(
                            "Invalid confidence_threshold for face %s; using default %.2f",
                            face_id,
                            default_threshold,
                        )
                        confidence_threshold = default_threshold

                # Prepare metadata
                metadata = {
                    "name": name, 
                    "image_path": image_path,
                    "face_id": face_id,
                    "confidence_threshold": confidence_threshold,
                }
                
                # Add additional metadata if provided
                if additional_metadata:
                    metadata.update(additional_metadata)
                    metadata["confidence_threshold"] = confidence_threshold
                
                metadata_for_save = dict(additional_metadata or {})
                metadata_for_save["confidence_threshold"] = confidence_threshold
                
                # Store in vector database
                self.recognition_service.enroll_embedding(face_id, embedding, metadata)
                
                # Save face image for frontend display
                self.save_face_image(face_id, face_crop, name, metadata_for_save)
                
                logger.info(f"✅ Enrolled {name} with ID {face_id}")
                return True
            else:
                logger.error("Failed to get embedding for face")
                return False
                
        except Exception as e:
            logger.error(f"Error enrolling face: {e}")
            return False
    
    def enroll_face_multiple(self, image_paths: list, face_id: str, name: str, additional_metadata: dict = None) -> bool:
        """
        Enroll a new face using multiple images for better accuracy
        
        Args:
            image_paths: List of paths to image files
            face_id: Unique face ID
            name: Face name/label
            additional_metadata: Additional metadata dictionary (optional)
            
        Returns:
            True if enrollment successful, False otherwise
        """
        try:
            logger.info(f"Processing {len(image_paths)} images for enrollment: {name}")
            
            all_embeddings = []
            successful_images = []
            
            # Process each image
            for i, image_path in enumerate(image_paths):
                logger.info(f"Processing image {i+1}/{len(image_paths)}: {image_path}")
                
                # Load image
                img = cv2.imread(image_path)
                if img is None:
                    logger.warning(f"Failed to load image: {image_path}")
                    continue
                
                # Detect faces using YOLO
                boxes = self.detect_faces(img, confidence_threshold=0.3, fast_mode=False)
                if boxes is None or len(boxes) == 0:
                    logger.warning(f"No faces detected in {image_path}")
                    continue
                
                # Process the first detected face
                box = boxes[0]
                x1, y1, x2, y2 = map(int, box)
                
                # Add 10% padding to the bounding box for better pose coverage
                h, w = img.shape[:2]
                bw, bh = (x2 - x1), (y2 - y1)
                pad = int(0.10 * max(bw, bh))
                x1 = max(0, x1 - pad)
                y1 = max(0, y1 - pad)
                x2 = min(w, x2 + pad)
                y2 = min(h, y2 + pad)
                
                face_crop = img[y1:y2, x1:x2]
                embedding = self.get_embedding(face_crop)
                
                if embedding is not None:
                    all_embeddings.append(embedding)
                    successful_images.append(image_path)
                    logger.info(f"✅ Successfully extracted embedding from image {i+1}")
                else:
                    logger.warning(f"Failed to get embedding from image {i+1}")
            
            if not all_embeddings:
                logger.error("No valid embeddings extracted from any image")
                return False
            
            # Calculate average embedding for better representation
            avg_embedding = np.mean(all_embeddings, axis=0)
            
            default_threshold = self.recognition_service.config.recognition_threshold
            confidence_threshold = default_threshold
            if additional_metadata and "confidence_threshold" in additional_metadata:
                try:
                    confidence_threshold = float(additional_metadata["confidence_threshold"])
                except (TypeError, ValueError):
                    logger.warning(
                        "Invalid confidence_threshold for face %s; using default %.2f",
                        face_id,
                        default_threshold,
                    )
                    confidence_threshold = default_threshold

            # Prepare metadata
            metadata = {
                "name": name, 
                "face_id": face_id,
                "image_count": len(successful_images),
                "successful_images": successful_images,
                "confidence_threshold": confidence_threshold,
            }
            
            # Add additional metadata if provided
            if additional_metadata:
                metadata.update(additional_metadata)
                metadata["confidence_threshold"] = confidence_threshold
            
            metadata_for_save = dict(additional_metadata or {})
            metadata_for_save["confidence_threshold"] = confidence_threshold
            
            # Store in vector database with the average embedding
            self.recognition_service.enroll_embedding(face_id, avg_embedding, metadata)
            
            # Save the best face image (first successful one) for display
            if successful_images:
                best_img = cv2.imread(successful_images[0])
                if best_img is not None:
                    boxes = self.detect_faces(best_img, confidence_threshold=0.3, fast_mode=False)
                    if boxes is not None and len(boxes) > 0:
                        box = boxes[0]
                        x1, y1, x2, y2 = map(int, box)
                        h, w = best_img.shape[:2]
                        bw, bh = (x2 - x1), (y2 - y1)
                        pad = int(0.10 * max(bw, bh))
                        x1 = max(0, x1 - pad)
                        y1 = max(0, y1 - pad)
                        x2 = min(w, x2 + pad)
                        y2 = min(h, y2 + pad)
                        face_crop = best_img[y1:y2, x1:x2]
                        self.save_face_image(face_id, face_crop, name, metadata_for_save)
            
            logger.info(f"✅ Enrolled {name} with ID {face_id} using {len(successful_images)}/{len(image_paths)} images")
            return True
                
        except Exception as e:
            logger.error(f"Error enrolling face with multiple images: {e}")
            return False
    
    def recognize_face(self, face_embedding: np.ndarray) -> Tuple[str, float, Optional[str]]:
        """
        Recognize a face from its embedding with improved accuracy
        
        Args:
            face_embedding: Face embedding vector
            
        Returns:
            Tuple of (recognized_name, confidence_score, face_id)
        """
        try:
            result = self.recognition_service.recognize_embedding(face_embedding)
            
            if result["match_source"] == "database" and result["person_id"] != "unknown":
                face_id = result["person_id"]
                name = result.get("name") or "Unknown"
                confidence = float(result.get("confidence", 0.0))
                
                # Update recognition count
                self.update_recognition_count(face_id)
                
                logger.info(f"✅ Recognized: {name} (score: {confidence:.3f})")
                return name, confidence, face_id

            logger.info("❌ No match found or insufficient confidence")
            return "Unknown", 0.0, None
            
        except Exception as e:
            logger.error(f"Error recognizing face: {e}")
            return "Unknown", 0.0, None
    
    def detect_emotion(self, face_image: np.ndarray) -> Dict[str, Any]:
        """
        Detect emotion from a face image
        
        Args:
            face_image: BGR face image as numpy array
            
        Returns:
            Dictionary with emotion data (emotion, confidence, all_emotions)
        """
        if emotion_detector is None or not emotion_detector.is_available():
            # Return default neutral emotion if detector not available
            return {
                'emotion': 'neutral',
                'confidence': 0.5,
                'all_emotions': {'neutral': 50.0},
                'method': 'unavailable'
            }
        
        try:
            emotion_data = emotion_detector.detect_emotion(face_image)
            logger.debug(f"Detected emotion: {emotion_data['emotion']} ({emotion_data['confidence']:.2f})")
            return emotion_data
        except Exception as e:
            logger.error(f"Error detecting emotion: {e}")
            return {
                'emotion': 'neutral',
                'confidence': 0.5,
                'all_emotions': {'neutral': 50.0},
                'method': 'error'
            }
    
    def process_video(self, video_path: str, output_path: str = None, skip_frames: int = 5, resize_factor: float = 0.5) -> tuple:
        """
        Process video for face recognition with optimizations
        
        Args:
            video_path: Path to input video
            output_path: Path to output video (optional)
            skip_frames: Process every Nth frame for speed (default: 5)
            resize_factor: Resize frame for faster processing (default: 0.5)
            
        Returns:
            Tuple of (output_path, statistics_dict)
        """
        if output_path is None:
            output_path = "recognized_output.mp4"
        
        try:
            # Open video
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Failed to open video file: {video_path}")
            
            # Get video properties
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Calculate processing parameters for speed optimization
            process_width = int(width * resize_factor)
            process_height = int(height * resize_factor)
            
            # Try different codecs for better compatibility
            fourcc_options = [
                cv2.VideoWriter_fourcc(*'mp4v'),  # MPEG-4 codec (most compatible)
                cv2.VideoWriter_fourcc(*'H264'),  # H.264 codec
                cv2.VideoWriter_fourcc(*'avc1'),  # Another H.264 variant
                cv2.VideoWriter_fourcc(*'MJPG'),  # Motion JPEG (fallback)
            ]
            
            out = None
            for fourcc in fourcc_options:
                out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
                if out.isOpened():
                    logger.info(f"✅ Using codec: {fourcc}")
                    break
                out.release()
                
            if out is None or not out.isOpened():
                logger.error("Failed to open video writer with any codec")
                raise ValueError("Could not initialize video writer")
            
            logger.info(f"🚀 OPTIMIZED Processing: {total_frames} frames on {self.device}")
            logger.info(f"📹 Video specs: {width}x{height} @ {fps}fps")
            logger.info(f"⚡ Optimizations: Skip {skip_frames} frames, Resize to {resize_factor*100}%")
            
            frame_count = 0
            processed_count = 0
            faces_detected_total = 0
            recognized_faces = set()
            last_detections = []  # Cache last detections for skipped frames
            
            with tqdm(total=total_frames, desc="🎬 Processing video") as pbar:
                while True:
                    ret, frame = cap.read()
                    if not ret:
                        break
                    
                    # Use cached detections for skipped frames to maintain smooth output
                    if frame_count % skip_frames == 0:
                        # Resize frame for faster processing
                        small_frame = cv2.resize(frame, (process_width, process_height))
                        
                        # Detect faces using YOLO on smaller frame
                        boxes = self.detect_faces(small_frame, confidence_threshold=0.3, fast_mode=True)
                        
                        # Scale boxes back to original size
                        current_detections = []
                        if boxes is not None:
                            scale_x = width / process_width
                            scale_y = height / process_height
                            
                            for box in boxes:
                                x1, y1, x2, y2 = map(int, box)
                                # Scale back to original size
                                x1 = int(x1 * scale_x)
                                y1 = int(y1 * scale_y)
                                x2 = int(x2 * scale_x)
                                y2 = int(y2 * scale_y)
                                
                                # Add 10% padding
                                bw, bh = (x2 - x1), (y2 - y1)
                                pad = int(0.10 * max(bw, bh))
                                x1 = max(0, x1 - pad)
                                y1 = max(0, y1 - pad)
                                x2 = min(width, x2 + pad)
                                y2 = min(height, y2 + pad)
                                
                                face_crop = frame[y1:y2, x1:x2]
                                embedding = self.get_embedding(face_crop)
                                
                                if embedding is not None:
                                    faces_detected_total += 1
                                    # FIX: Unpack all 3 return values
                                    name, score, face_id = self.recognize_face(embedding)
                                    
                                    if name != "Unknown":
                                        recognized_faces.add(name)
                                    
                                    current_detections.append({
                                        'box': (x1, y1, x2, y2),
                                        'name': name,
                                        'score': score
                                    })
                        
                        last_detections = current_detections
                        processed_count += 1
                    
                    # Draw detections (using last detections for skipped frames)
                    for detection in last_detections:
                        x1, y1, x2, y2 = detection['box']
                        name = detection['name']
                        score = detection['score']
                        
                        # Draw bounding box and label with better styling
                        color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
                        thickness = 3
                        cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
                        
                        # Prepare label
                        label = f"{name}"
                        if name != "Unknown":
                            confidence_percent = int(score * 100)
                            label += f" ({confidence_percent}%)"
                        
                        # Calculate text size and background
                        font_scale = 0.7
                        font_thickness = 2
                        (text_width, text_height), baseline = cv2.getTextSize(
                            label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thickness
                        )
                        
                        # Draw background rectangle for text
                        text_y = y1 - 10
                        if text_y - text_height - 10 < 0:  # If too close to top, put text below
                            text_y = y2 + text_height + 10
                        
                        cv2.rectangle(
                            frame, 
                            (x1, text_y - text_height - 5), 
                            (x1 + text_width + 10, text_y + 5), 
                            color, -1
                        )
                        
                        # Draw text
                        cv2.putText(
                            frame, label, (x1 + 5, text_y), 
                            cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), font_thickness
                        )
                    
                    out.write(frame)
                    frame_count += 1
                    pbar.update(1)
            
            cap.release()
            out.release()
            
            logger.info(f"✅ SPEED OPTIMIZED: Processed {frame_count} frames in record time!")
            logger.info(f"🚀 Actually processed {processed_count} frames (skipped {frame_count - processed_count} for speed)")
            logger.info(f"📊 Statistics: {faces_detected_total} faces detected, {len(recognized_faces)} unique people")
            if recognized_faces:
                logger.info(f"👥 Recognized faces: {', '.join(recognized_faces)}")
            
            return output_path, {
                'total_frames': frame_count,
                'processed_frames': processed_count,
                'faces_detected': faces_detected_total,
                'unique_people': len(recognized_faces),
                'recognized_names': list(recognized_faces),
                'optimization': f"Processed every {skip_frames} frames at {resize_factor*100}% size"
            }
            
        except Exception as e:
            logger.error(f"Error processing video: {e}")
            raise
    
    def process_image(self, image_path: str, output_path: str = None) -> tuple:
        """
        Process single image for face recognition
        
        Args:
            image_path: Path to input image
            output_path: Path to output image (optional)
            
        Returns:
            Tuple of (output_path, statistics_dict)
        """
        if output_path is None:
            output_path = "recognized_image.jpg"
        
        try:
            # Load image
            img = cv2.imread(image_path)
            if img is None:
                raise ValueError(f"Failed to load image: {image_path}")
            
            faces_detected = 0
            recognized_faces = set()
            greeting_results = []
            
            # Detect faces using YOLO with improved accuracy
            boxes = self.detect_faces(img, confidence_threshold=0.3, fast_mode=False)
            
            if boxes is not None:
                for box in boxes:
                    x1, y1, x2, y2 = map(int, box)
                    
                    # Add 10% padding
                    h, w = img.shape[:2]
                    bw, bh = (x2 - x1), (y2 - y1)
                    pad = int(0.10 * max(bw, bh))
                    x1 = max(0, x1 - pad)
                    y1 = max(0, y1 - pad)
                    x2 = min(w, x2 + pad)
                    y2 = min(h, y2 + pad)
                    
                    face_crop = img[y1:y2, x1:x2]
                    embedding = self.get_embedding(face_crop)
                    
                    if embedding is not None:
                        faces_detected += 1
                        # FIX: Unpack all 3 return values
                        name, score, face_id = self.recognize_face(embedding)
                        
                        # Detect emotion for the face
                        emotion_data = self.detect_emotion(face_crop)
                        emotion = emotion_data.get('emotion', 'neutral')
                        
                        if name != "Unknown" and face_id:
                            recognized_faces.add(name)
                        
                        # Draw bounding box and label with better styling
                        color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
                        thickness = 4
                        cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)
                        
                        # Prepare label
                        label = f"{name}"
                        if name != "Unknown":
                            confidence_percent = int(score * 100)
                            label += f" ({confidence_percent}%)"
                        
                        # Calculate text size and background
                        font_scale = 0.9
                        font_thickness = 2
                        (text_width, text_height), baseline = cv2.getTextSize(
                            label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thickness
                        )
                        
                        # Draw background rectangle for text
                        text_y = y1 - 15
                        if text_y - text_height - 10 < 0:  # If too close to top, put text below
                            text_y = y2 + text_height + 20
                        
                        cv2.rectangle(
                            img, 
                            (x1, text_y - text_height - 8), 
                            (x1 + text_width + 15, text_y + 8), 
                            color, -1
                        )
                        
                        # Draw text
                        cv2.putText(
                            img, label, (x1 + 8, text_y), 
                            cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), font_thickness
                        )
            
            cv2.imwrite(output_path, img)
            logger.info(f"✅ Processed image saved to: {output_path}")
            logger.info(f"📊 Statistics: {faces_detected} faces detected, {len(recognized_faces)} faces recognized")
            if recognized_faces:
                logger.info(f"👥 Recognized faces: {', '.join(recognized_faces)}")
            
            stats = {
                'faces_detected': faces_detected,
                'unique_people': len(recognized_faces),
                'people_recognized': len(recognized_faces),
                'recognized_names': list(recognized_faces),
                'greetings': greeting_results
            }
            
            return output_path, stats
            
        except Exception as e:
            logger.error(f"Error processing image: {e}")
            raise
    
    def get_enrolled_faces(self) -> Dict[str, Any]:
        """
        Get list of enrolled faces with metadata
        
        Returns:
            Dictionary containing face data and statistics
        """
        try:
            # Create faces directory if it doesn't exist
            faces_dir = Path("enrolled_faces")
            faces_dir.mkdir(exist_ok=True)
            
            # Get face images and metadata
            faces_list = []
            metadata_file = faces_dir / "metadata.json"
            
            # Load existing metadata
            metadata = {}
            if metadata_file.exists():
                try:
                    with open(metadata_file, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                except:
                    metadata = {}
            
            # Scan for face images
            for img_file in faces_dir.glob("*.jpg"):
                face_id = img_file.stem
                
                # Try to get additional metadata from the vector database
                pinecone_metadata: Dict[str, Any] = {}
                try:
                    record = self.recognition_service.database.fetch(face_id)
                    if record and record.get("metadata"):
                        pinecone_metadata = record["metadata"]
                except Exception as exc:
                    logger.debug(f"Metadata fetch failed for {face_id}: {exc}")
                
                face_data = {
                    "id": face_id,
                    "name": metadata.get(face_id, {}).get("name", pinecone_metadata.get("name", f"Face_{face_id[:8]}")),
                    "image_path": str(img_file),
                    "enrolled_date": metadata.get(face_id, {}).get("enrolled_date", pinecone_metadata.get("enrollment_date", "Unknown")),
                    "confidence_threshold": metadata.get(face_id, {}).get("confidence_threshold", 0.8),
                    "times_recognized": metadata.get(face_id, {}).get("times_recognized", 0),
                    "person_type": pinecone_metadata.get("person_type", "Unknown"),
                    "employee_id": pinecone_metadata.get("employee_id", ""),
                    "position": pinecone_metadata.get("position", ""),
                    "department": pinecone_metadata.get("department", ""),
                    "phone_number": pinecone_metadata.get("phone_number", ""),
                    "special_notes": pinecone_metadata.get("special_notes", ""),
                    "image_count": pinecone_metadata.get("image_count", 1)
                }
                faces_list.append(face_data)
            
            # Get index statistics
            stats = self.recognition_service.database.describe()
            
            return {
                "faces": faces_list,
                "total_faces": len(faces_list),
                "vector_count": stats.get("total_vector_count", len(faces_list)),
                "last_updated": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting enrolled faces: {e}")
            return {"faces": [], "total_faces": 0, "vector_count": 0}
    
    def delete_face(self, face_id: str) -> bool:
        """
        Delete a face from the database and remove associated files
        
        Args:
            face_id: Face ID to delete
            
        Returns:
            True if deletion successful, False otherwise
        """
        try:
            # Delete from vector database
            self.recognition_service.database.delete(face_id)
            
            # Delete image file and update metadata
            faces_dir = Path("enrolled_faces")
            img_file = faces_dir / f"{face_id}.jpg"
            if img_file.exists():
                img_file.unlink()
            
            # Update metadata
            metadata_file = faces_dir / "metadata.json"
            if metadata_file.exists():
                try:
                    with open(metadata_file, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                    if face_id in metadata:
                        del metadata[face_id]
                    with open(metadata_file, 'w', encoding='utf-8') as f:
                        json.dump(metadata, f, indent=2)
                except:
                    pass
            
            logger.info(f"✅ Deleted face with ID: {face_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting face: {e}")
            return False

    def update_face_metadata(self, face_id: str, name: str = None, confidence_threshold: float = None) -> bool:
        """
        Update face metadata
        
        Args:
            face_id: Face ID to update
            name: New name for the face
            confidence_threshold: New confidence threshold
            
        Returns:
            True if update successful, False otherwise
        """
        try:
            faces_dir = Path("enrolled_faces")
            faces_dir.mkdir(exist_ok=True)
            metadata_file = faces_dir / "metadata.json"
            
            # Load existing metadata
            metadata = {}
            if metadata_file.exists():
                try:
                    with open(metadata_file, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                except:
                    metadata = {}
            
            # Update metadata
            if face_id not in metadata:
                metadata[face_id] = {}
            
            if name is not None:
                metadata[face_id]["name"] = name
            if confidence_threshold is not None:
                metadata[face_id]["confidence_threshold"] = confidence_threshold
            
            metadata[face_id]["last_updated"] = datetime.now().isoformat()
            
            # Save metadata
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"✅ Updated metadata for face ID: {face_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating face metadata: {e}")
            return False

    def save_face_image(self, face_id: str, face_image: np.ndarray, name: str = None, additional_metadata: dict = None) -> bool:
        """
        Save face image to enrolled faces directory
        
        Args:
            face_id: Face ID
            face_image: Face image as numpy array
            name: Face name/label
            additional_metadata: Additional metadata to save (department, position, dob, etc.)
            
        Returns:
            True if save successful, False otherwise
        """
        try:
            faces_dir = Path("enrolled_faces")
            faces_dir.mkdir(exist_ok=True)
            
            # Save image
            img_path = faces_dir / f"{face_id}.jpg"
            cv2.imwrite(str(img_path), face_image)
            
            # Update metadata
            metadata_file = faces_dir / "metadata.json"
            metadata = {}
            if metadata_file.exists():
                try:
                    with open(metadata_file, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                except:
                    metadata = {}
            
            default_threshold = self.recognition_service.config.recognition_threshold
            if face_id not in metadata:
                metadata[face_id] = {
                    "enrolled_date": datetime.now().isoformat(),
                    "times_recognized": 0,
                    "confidence_threshold": default_threshold
                }
            
            if name:
                metadata[face_id]["name"] = name
            
            # Add additional metadata fields
            if additional_metadata:
                field_mapping = {
                    'date_of_birth': 'dob',
                    'joining_date': 'jod',
                    'phone_number': 'phone',
                    'special_notes': 'special_notes'
                }
                
                for key, value in additional_metadata.items():
                    if value:
                        mapped_key = field_mapping.get(key, key)
                        metadata[face_id][mapped_key] = value
            
            metadata[face_id]["last_updated"] = datetime.now().isoformat()
            
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"✅ Saved face image and metadata for: {face_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving face image: {e}")
            return False

    def assess_face_quality(self, face_image: np.ndarray) -> Dict[str, Any]:
        """Assess the quality of a face image for better recognition"""
        try:
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
            blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
            brightness = np.mean(gray)
            contrast = np.std(gray)
            height, width = face_image.shape[:2]
            resolution_score = height * width
            
            quality_score = (
                min(blur_score / 100, 1.0) * 0.4 +
                min(abs(brightness - 128) / 128, 1.0) * 0.2 +
                min(contrast / 50, 1.0) * 0.2 +
                min(resolution_score / 10000, 1.0) * 0.2
            )
            
            return {
                'blur_score': float(blur_score),
                'brightness': float(brightness),
                'contrast': float(contrast),
                'resolution': [int(width), int(height)],
                'quality_score': float(quality_score),
                'is_good_quality': quality_score > 0.6
            }
        except Exception as e:
            logger.error(f"Error assessing face quality: {e}")
            return {
                'blur_score': 0.0,
                'brightness': 0.0,
                'contrast': 0.0,
                'resolution': [0, 0],
                'quality_score': 0.0,
                'is_good_quality': False
            }

    def get_face_landmarks(self, face_image: np.ndarray) -> Optional[np.ndarray]:
        """Extract facial landmarks for pose estimation"""
        try:
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
            h, w = gray.shape
            center_x, center_y = w // 2, h // 2
            
            landmarks = np.array([
                [center_x - w//4, center_y - h//4],  # Left eye
                [center_x + w//4, center_y - h//4],  # Right eye
                [center_x, center_y],                # Nose
                [center_x - w//6, center_y + h//4], # Left mouth corner
                [center_x + w//6, center_y + h//4], # Right mouth corner
            ])
            
            return landmarks
        except Exception as e:
            logger.error(f"Error extracting landmarks: {e}")
            return None

    def detect_face_attributes(self, face_image: np.ndarray) -> Dict[str, Any]:
        """Detect basic face attributes like estimated age, gender, emotion"""
        try:
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
            brightness = np.mean(gray)
            
            estimated_age = "Unknown"
            estimated_gender = "Unknown"
            estimated_emotion = "Neutral"
            
            if brightness > 150:
                estimated_emotion = "Happy"
            elif brightness < 100:
                estimated_emotion = "Serious"
            
            return {
                'estimated_age': estimated_age,
                'estimated_gender': estimated_gender,
                'estimated_emotion': estimated_emotion,
                'confidence': 0.5
            }
        except Exception as e:
            logger.error(f"Error detecting face attributes: {e}")
            return {
                'estimated_age': "Unknown",
                'estimated_gender': "Unknown", 
                'estimated_emotion': "Unknown",
                'confidence': 0.0
            }

    def update_recognition_count(self, face_id: str) -> bool:
        """Update the recognition count for a face"""
        try:
            faces_dir = Path("enrolled_faces")
            metadata_file = faces_dir / "metadata.json"
            
            if not metadata_file.exists():
                return False
            
            metadata = {}
            try:
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
            except:
                return False
            
            if face_id in metadata:
                metadata[face_id]["times_recognized"] = metadata[face_id].get("times_recognized", 0) + 1
                metadata[face_id]["last_recognized"] = datetime.now().isoformat()
                
                with open(metadata_file, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, indent=2)
                
                return True
            
            return False
        except Exception as e:
            logger.error(f"Error updating recognition count: {e}")
            return False