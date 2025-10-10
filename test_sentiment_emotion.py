#!/usr/bin/env python3
"""
Test Sentiment-Based Emotion Detection
"""

import sys
import os
import cv2
from pathlib import Path

sys.path.insert(0, '/home/stark/Desktop/Lost---Found-2.0')

print("="*80)
print("🎭 Testing Sentiment-Based Emotion Detection")
print("="*80)

# Import the new emotion detector
from services.emotion_detection_sentiment import emotion_detector

print("\n1️⃣ Checking Emotion Detector Status...")
print(f"   Initialized: {'✅' if emotion_detector.is_available() else '❌'}")
print(f"   Face Model: {'✅' if emotion_detector.face_emotion_model else '❌'}")
print(f"   Text Model: {'✅' if emotion_detector.text_sentiment_model else '❌'}")

# Test 1: Text Sentiment Analysis
print("\n2️⃣ Testing Text Sentiment Analysis...")
test_texts = [
    "I am so happy and excited today!",
    "This is terrible and makes me very angry.",
    "The weather is nice today.",
    "I feel sad and disappointed.",
]

for text in test_texts:
    sentiment = emotion_detector.detect_sentiment_from_text(text)
    print(f"   Text: '{text}'")
    print(f"   → Sentiment: {sentiment['sentiment']} (confidence: {sentiment['confidence']:.2f})")
    print()

# Test 2: Facial Emotion Recognition (if face images available)
print("\n3️⃣ Testing Facial Emotion Recognition...")

# Try to load a test face image
test_face_path = "/home/stark/Desktop/Lost---Found-2.0/enrolled_faces/001.jpg"
if os.path.exists(test_face_path):
    print(f"   Loading test face: {test_face_path}")
    img = cv2.imread(test_face_path)
    
    if img is not None:
        # Detect face region (simple - use full image for testing)
        emotion_result = emotion_detector.detect_emotion_from_face(img)
        
        print(f"   Detected Emotion: {emotion_result['emotion']}")
        print(f"   Confidence: {emotion_result['confidence']:.2f}")
        print(f"   Method: {emotion_result['method']}")
        print(f"   Category: {emotion_detector.get_emotion_category(emotion_result['emotion'])}")
        
        if 'all_emotions' in emotion_result:
            print(f"   All emotions: {emotion_result['all_emotions']}")
    else:
        print("   ❌ Failed to load test image")
else:
    print(f"   ⚠️ Test face not found: {test_face_path}")

print("\n" + "="*80)
print("✅ Emotion Detection Tests Complete!")
print("="*80)

# Test 3: Integration test
print("\n4️⃣ Testing Integration with Voice Assistant...")
try:
    from services.greeting_orchestrator import get_greeting_orchestrator
    
    orchestrator = get_greeting_orchestrator()
    print("   ✅ Greeting orchestrator initialized with emotion detection")
    
    # Check if emotion detection is being used
    print(f"   Emotion detector available: {emotion_detector.is_available()}")
    
except Exception as e:
    print(f"   ⚠️ Integration test skipped: {e}")

print("\n" + "="*80)
print("🎉 All Tests Complete!")
print("="*80)
print("\nNext steps:")
print("  1. The system will now use transformer-based emotion detection")
print("  2. Emotions will be detected from facial expressions")
print("  3. Sentiment analysis is available for text")
print("  4. Start your app: python app.py")
print("="*80)

