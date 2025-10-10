"""
Enhanced Emotion Detection with Sentiment Analysis
Uses transformer models for facial emotion recognition and text sentiment analysis
"""

from __future__ import annotations

import cv2
import numpy as np
import logging
from typing import Dict, Optional, Tuple, List
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)

# Try to import transformers for advanced emotion detection
try:
    from transformers import pipeline
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logger.warning("⚠️ Transformers not available - advanced emotion detection disabled")

# Try to import PIL for image processing
try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class SentimentEmotionDetector:
    """
    Advanced Emotion Detection using Sentiment Analysis
    
    Features:
    - Facial emotion recognition using transformers
    - Text sentiment analysis
    - Multi-modal emotion detection
    - High accuracy with pre-trained models
    """
    
    def __init__(self):
        """Initialize sentiment-based emotion detector"""
        self.emotion_labels = ['angry', 'disgust', 'fear', 'happy', 'sad', 'surprise', 'neutral']
        self.initialized = False
        
        # Emotion detection models
        self.face_emotion_model = None
        self.text_sentiment_model = None
        
        # Initialize models
        self._init_models()
        
        if self.initialized:
            logger.info("✅ Sentiment-based Emotion Detection initialized")
        else:
            logger.warning("⚠️ Using basic emotion detection (transformers not available)")
    
    def _init_models(self):
        """Initialize transformer models for emotion detection"""
        if not TRANSFORMERS_AVAILABLE:
            self.initialized = False
            return
        
        try:
            # Check if CUDA is available
            device = 0 if torch.cuda.is_available() else -1
            device_name = "GPU" if device == 0 else "CPU"
            
            logger.info(f"🔄 Loading emotion detection models on {device_name}...")
            
            # 1. Face Emotion Recognition Model
            # Using a fine-tuned model for facial emotion recognition
            try:
                self.face_emotion_model = pipeline(
                    "image-classification",
                    model="dima806/facial_emotions_image_detection",  # Specialized for facial emotions
                    device=device
                )
                logger.info("✅ Face emotion model loaded (dima806/facial_emotions_image_detection)")
            except Exception as e:
                logger.warning(f"⚠️ Primary face emotion model failed: {e}")
                # Fallback to alternative model
                try:
                    self.face_emotion_model = pipeline(
                        "image-classification",
                        model="trpakov/vit-face-expression",  # Alternative model
                        device=device
                    )
                    logger.info("✅ Face emotion model loaded (fallback: trpakov/vit-face-expression)")
                except Exception as e2:
                    logger.error(f"❌ Face emotion model loading failed: {e2}")
                    self.face_emotion_model = None
            
            # 2. Text Sentiment Analysis Model
            # Using a robust sentiment analysis model
            try:
                self.text_sentiment_model = pipeline(
                    "sentiment-analysis",
                    model="distilbert-base-uncased-finetuned-sst-2-english",  # Fast and accurate
                    device=device
                )
                logger.info("✅ Text sentiment model loaded")
            except Exception as e:
                logger.warning(f"⚠️ Text sentiment model failed: {e}")
                self.text_sentiment_model = None
            
            # Mark as initialized if at least one model loaded
            self.initialized = (self.face_emotion_model is not None or 
                              self.text_sentiment_model is not None)
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize emotion models: {e}")
            self.initialized = False
    
    def detect_emotion_from_face(self, face_image: np.ndarray) -> Dict:
        """
        Detect emotion from facial expression using transformer model
        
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
                logger.warning(f"Face image too small: {face_image.shape}")
                return self._get_default_emotion()
            
            # Use transformer model if available
            if self.face_emotion_model is not None and PIL_AVAILABLE:
                return self._detect_with_transformer(face_image)
            else:
                # Fallback to basic detection
                return self._detect_basic_emotion(face_image)
                
        except Exception as e:
            logger.error(f"Error detecting emotion from face: {e}")
            return self._get_default_emotion()
    
    def _detect_with_transformer(self, face_image: np.ndarray) -> Dict:
        """Detect emotion using transformer model"""
        try:
            # Convert BGR to RGB
            face_rgb = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
            
            # Convert to PIL Image
            pil_image = Image.fromarray(face_rgb)
            
            # Resize to optimal size for model (224x224 is common)
            pil_image = pil_image.resize((224, 224))
            
            # Run emotion detection
            results = self.face_emotion_model(pil_image)
            
            if results and len(results) > 0:
                # Extract top emotion
                top_result = results[0]
                emotion_raw = top_result['label'].lower()
                confidence = top_result['score']
                
                # Normalize emotion name
                emotion = self._normalize_emotion(emotion_raw)
                
                # Build all emotions dict
                all_emotions = {}
                for result in results:
                    norm_emotion = self._normalize_emotion(result['label'].lower())
                    all_emotions[norm_emotion] = result['score'] * 100
                
                # Apply angry emotion threshold filter
                result = self._apply_angry_threshold({
                    'emotion': emotion,
                    'confidence': confidence,
                    'all_emotions': all_emotions,
                    'method': 'transformer'
                })
                
                logger.debug(f"Transformer detected emotion: {result['emotion']} ({result['confidence']:.2f})")
                return result
            else:
                return self._get_default_emotion()
                
        except Exception as e:
            logger.error(f"Transformer emotion detection failed: {e}")
            return self._get_default_emotion()
    
    def detect_sentiment_from_text(self, text: str) -> Dict:
        """
        Analyze sentiment from text
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with sentiment (positive/negative/neutral) and confidence
        """
        try:
            if not text or not text.strip():
                return {'sentiment': 'neutral', 'confidence': 0.5}
            
            if self.text_sentiment_model is not None:
                # Use transformer model
                results = self.text_sentiment_model(text[:512])  # Limit text length
                
                if results and len(results) > 0:
                    label = results[0]['label'].lower()
                    confidence = results[0]['score']
                    
                    # Map to sentiment
                    sentiment = 'positive' if 'pos' in label else 'negative' if 'neg' in label else 'neutral'
                    
                    logger.debug(f"Text sentiment: {sentiment} ({confidence:.2f})")
                    
                    return {
                        'sentiment': sentiment,
                        'confidence': confidence,
                        'label': label,
                        'method': 'transformer'
                    }
            
            # Fallback: basic sentiment analysis
            return self._detect_basic_sentiment(text)
            
        except Exception as e:
            logger.error(f"Error detecting sentiment from text: {e}")
            return {'sentiment': 'neutral', 'confidence': 0.5}
    
    def _detect_basic_sentiment(self, text: str) -> Dict:
        """Basic rule-based sentiment analysis (fallback)"""
        # Simple positive/negative word counting
        positive_words = ['good', 'great', 'excellent', 'happy', 'wonderful', 'amazing', 'fantastic', 
                         'love', 'like', 'best', 'perfect', 'awesome', 'nice', 'beautiful']
        negative_words = ['bad', 'terrible', 'awful', 'hate', 'worst', 'horrible', 'poor', 
                         'sad', 'angry', 'disappointed', 'ugly', 'disgusting']
        
        text_lower = text.lower()
        
        pos_count = sum(1 for word in positive_words if word in text_lower)
        neg_count = sum(1 for word in negative_words if word in text_lower)
        
        if pos_count > neg_count:
            sentiment = 'positive'
            confidence = min(0.5 + (pos_count * 0.1), 0.9)
        elif neg_count > pos_count:
            sentiment = 'negative'
            confidence = min(0.5 + (neg_count * 0.1), 0.9)
        else:
            sentiment = 'neutral'
            confidence = 0.6
        
        return {
            'sentiment': sentiment,
            'confidence': confidence,
            'method': 'basic'
        }
    
    def _apply_angry_threshold(self, emotion_result: Dict) -> Dict:
        """
        Apply threshold filtering for angry emotion
        Only treat as angry if confidence > 0.65 (65%)
        """
        if emotion_result['emotion'] == 'angry':
            if emotion_result['confidence'] <= 0.65:
                logger.debug(f"Angry emotion filtered (confidence {emotion_result['confidence']:.2f} <= 0.65)")
                return {
                    'emotion': 'neutral',
                    'confidence': 0.6,
                    'all_emotions': emotion_result.get('all_emotions', {}),
                    'method': emotion_result.get('method', 'filtered'),
                    'original_emotion': 'angry',
                    'original_confidence': emotion_result['confidence']
                }
        
        return emotion_result
    
    def _detect_basic_emotion(self, face_image: np.ndarray) -> Dict:
        """
        Basic emotion detection using image analysis (fallback)
        """
        try:
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
            
            brightness = np.mean(gray)
            contrast = np.std(gray)
            
            # Simple heuristic-based emotion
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
        
        # Extended emotion mapping
        emotion_map = {
            'happy': 'happy', 'happiness': 'happy', 'joy': 'happy', 'joyful': 'happy',
            'sad': 'sad', 'sadness': 'sad', 'sorrow': 'sad', 'melancholy': 'sad',
            'angry': 'angry', 'anger': 'angry', 'rage': 'angry', 'mad': 'angry',
            'neutral': 'neutral', 'calm': 'neutral', 'normal': 'neutral',
            'surprise': 'surprise', 'surprised': 'surprise', 'shock': 'surprise', 'amazed': 'surprise',
            'fear': 'fear', 'scared': 'fear', 'afraid': 'fear', 'frightened': 'fear',
            'disgust': 'disgust', 'disgusted': 'disgust', 'contempt': 'disgust'
        }
        
        # Try to find match
        for key, value in emotion_map.items():
            if key in emotion_lower:
                return value
        
        return 'neutral'
    
    def _get_default_emotion(self) -> Dict:
        """Return default neutral emotion"""
        return {
            'emotion': 'neutral',
            'confidence': 0.5,
            'all_emotions': {'neutral': 50.0},
            'method': 'default'
        }
    
    def get_emotion_category(self, emotion: str) -> str:
        """
        Categorize emotion into positive/negative/neutral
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
    
    def detect_emotion(self, face_image: np.ndarray) -> Dict:
        """
        Main emotion detection method (compatibility with existing code)
        
        Args:
            face_image: BGR face image as numpy array
            
        Returns:
            Dictionary with emotion, confidence, and all emotion scores
        """
        return self.detect_emotion_from_face(face_image)


# Global emotion detector instance
emotion_detector = SentimentEmotionDetector()

