from __future__ import annotations

import cv2
import numpy as np
import logging
from typing import Dict, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class EmotionDetector:
    """
    Emotion detection service for facial expression analysis
    
    Detects emotions: Happy, Sad, Angry, Neutral, Surprise, Fear, Disgust
    """
    
    def __init__(self):
        """Initialize emotion detector with DeepFace"""
        self.model_name = "Emotion"  # DeepFace emotion model
        self.emotion_labels = ['angry', 'disgust', 'fear', 'happy', 'sad', 'surprise', 'neutral']
        self.initialized = False
        self.use_deepface = True
        self.fer_model = None
        
        try:
            # Try to import DeepFace
            from deepface import DeepFace
            self.deepface = DeepFace
            self.initialized = True
            logger.info("✅ DeepFace emotion detection initialized")
        except ImportError:
            logger.warning("⚠️  DeepFace not available, trying FER as fallback...")
            try:
                # Fallback to FER (Facial Expression Recognition)
                from fer import FER
                self.fer_model = FER(mtcnn=False)  # Don't use MTCNN for face detection (we already have faces)
                self.use_deepface = False
                self.initialized = True
                logger.info("✅ FER emotion detection initialized (fallback)")
            except ImportError:
                logger.warning("⚠️  FER not available, using basic emotion detection")
                self.initialized = False
    
    def detect_emotion(self, face_image: np.ndarray) -> Dict:
        """
        Detect emotion from a face image
        
        Args:
            face_image: BGR face image as numpy array
            
        Returns:
            Dictionary with emotion, confidence, and all emotion scores
        """
        try:
            # Validate input
            if face_image is None or face_image.size == 0:
                return self._get_default_emotion()
            
            # Check minimum size
            if face_image.shape[0] < 48 or face_image.shape[1] < 48:
                logger.warning(f"Face image too small for emotion detection: {face_image.shape}")
                return self._get_default_emotion()
            
            # Use DeepFace if available
            if self.initialized and self.use_deepface:
                result = self._detect_with_deepface(face_image)
            # Use FER if available
            elif self.initialized and self.fer_model:
                result = self._detect_with_fer(face_image)
            # Fallback to basic detection
            else:
                result = self._detect_basic_emotion(face_image)
            
            # Apply angry emotion threshold filter
            result = self._apply_angry_threshold(result)
            
            return result
                
        except Exception as e:
            logger.error(f"Error detecting emotion: {e}")
            return self._get_default_emotion()
    
    def _apply_angry_threshold(self, emotion_result: Dict) -> Dict:
        """
        Apply threshold filtering for angry emotion
        Only treat as angry if confidence > 0.65 (65%)
        
        Args:
            emotion_result: Emotion detection result
            
        Returns:
            Filtered emotion result (may change angry to neutral if below threshold)
        """
        if emotion_result['emotion'] == 'angry':
            if emotion_result['confidence'] <= 0.65:
                logger.debug(f"Angry emotion filtered out (confidence {emotion_result['confidence']:.2f} <= 0.65), defaulting to neutral")
                # Change to neutral if angry confidence is too low
                return {
                    'emotion': 'neutral',
                    'confidence': 0.6,
                    'all_emotions': emotion_result.get('all_emotions', {}),
                    'method': emotion_result.get('method', 'filtered'),
                    'original_emotion': 'angry',
                    'original_confidence': emotion_result['confidence']
                }
        
        return emotion_result
    
    def _detect_with_deepface(self, face_image: np.ndarray) -> Dict:
        """Detect emotion using DeepFace"""
        try:
            # Convert BGR to RGB (DeepFace expects RGB)
            face_rgb = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
            
            # Analyze emotion
            result = self.deepface.analyze(
                img_path=face_rgb,
                actions=['emotion'],
                enforce_detection=False,  # Don't require face detection (we already have the face)
                detector_backend='skip',  # Skip face detection
                silent=True
            )
            
            # Extract emotion data
            if isinstance(result, list) and len(result) > 0:
                result = result[0]
            
            emotion_scores = result.get('emotion', {})
            dominant_emotion = result.get('dominant_emotion', 'neutral')
            
            # Get confidence for dominant emotion
            confidence = emotion_scores.get(dominant_emotion, 0.0) / 100.0  # Convert to 0-1 range
            
            # Normalize emotion name
            emotion = self._normalize_emotion(dominant_emotion)
            
            logger.debug(f"DeepFace detected emotion: {emotion} ({confidence:.2f})")
            
            return {
                'emotion': emotion,
                'confidence': confidence,
                'all_emotions': emotion_scores,
                'method': 'deepface'
            }
            
        except Exception as e:
            logger.error(f"DeepFace emotion detection failed: {e}")
            return self._get_default_emotion()
    
    def _detect_with_fer(self, face_image: np.ndarray) -> Dict:
        """Detect emotion using FER"""
        try:
            # Convert BGR to RGB
            face_rgb = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
            
            # Detect emotion
            emotions = self.fer_model.detect_emotions(face_rgb)
            
            if emotions and len(emotions) > 0:
                # Get first face's emotions
                emotion_scores = emotions[0]['emotions']
                
                # Find dominant emotion
                dominant_emotion = max(emotion_scores, key=emotion_scores.get)
                confidence = emotion_scores[dominant_emotion]
                
                # Normalize emotion name
                emotion = self._normalize_emotion(dominant_emotion)
                
                logger.debug(f"FER detected emotion: {emotion} ({confidence:.2f})")
                
                return {
                    'emotion': emotion,
                    'confidence': confidence,
                    'all_emotions': emotion_scores,
                    'method': 'fer'
                }
            else:
                return self._get_default_emotion()
                
        except Exception as e:
            logger.error(f"FER emotion detection failed: {e}")
            return self._get_default_emotion()
    
    def _detect_basic_emotion(self, face_image: np.ndarray) -> Dict:
        """
        Basic emotion detection using image analysis
        This is a fallback when no ML models are available
        """
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
            
            # Calculate brightness (can indicate happiness vs sadness)
            brightness = np.mean(gray)
            
            # Calculate contrast (can indicate emotion intensity)
            contrast = np.std(gray)
            
            # Simple heuristic-based emotion detection
            if brightness > 140 and contrast > 40:
                emotion = "happy"
                confidence = 0.6
            elif brightness < 100:
                emotion = "sad"
                confidence = 0.5
            elif contrast > 50:
                emotion = "angry"
                confidence = 0.5
            else:
                emotion = "neutral"
                confidence = 0.7
            
            logger.debug(f"Basic emotion detection: {emotion} ({confidence:.2f})")
            
            return {
                'emotion': emotion,
                'confidence': confidence,
                'all_emotions': {emotion: confidence * 100},
                'method': 'basic'
            }
            
        except Exception as e:
            logger.error(f"Basic emotion detection failed: {e}")
            return self._get_default_emotion()
    
    def _normalize_emotion(self, emotion: str) -> str:
        """Normalize emotion names to standard format"""
        emotion_lower = emotion.lower()
        
        # Map variations to standard emotions
        emotion_map = {
            'happy': 'happy',
            'happiness': 'happy',
            'joy': 'happy',
            'sad': 'sad',
            'sadness': 'sad',
            'angry': 'angry',
            'anger': 'angry',
            'neutral': 'neutral',
            'surprise': 'surprise',
            'surprised': 'surprise',
            'fear': 'fear',
            'scared': 'fear',
            'disgust': 'disgust',
            'disgusted': 'disgust'
        }
        
        return emotion_map.get(emotion_lower, 'neutral')
    
    def _get_default_emotion(self) -> Dict:
        """Return default neutral emotion when detection fails"""
        return {
            'emotion': 'neutral',
            'confidence': 0.5,
            'all_emotions': {'neutral': 50.0},
            'method': 'default'
        }
    
    def get_emotion_category(self, emotion: str) -> str:
        """
        Categorize emotion into positive/negative/neutral
        
        Args:
            emotion: Emotion string
            
        Returns:
            Category: 'positive', 'negative', or 'neutral'
        """
        positive_emotions = ['happy', 'surprise']
        negative_emotions = ['sad', 'angry', 'fear', 'disgust']
        
        emotion_lower = emotion.lower()
        
        if emotion_lower in positive_emotions:
            return 'positive'
        elif emotion_lower in negative_emotions:
            return 'negative'
        else:
            return 'neutral'
    
    def is_available(self) -> bool:
        """Check if emotion detection is available"""
        return self.initialized


# Global emotion detector instance
emotion_detector = EmotionDetector()

