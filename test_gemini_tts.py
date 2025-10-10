#!/usr/bin/env python3
"""
Test Gemini 2.5 Pro TTS with Sulafat voice (Indian English)
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, '/home/stark/Desktop/Lost---Found-2.0')

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

print("="*80)
print("🎤 Testing Gemini 2.5 Pro TTS with Sulafat Voice (Indian English)")
print("="*80)

# Import voice assistant
from services.voice_assistant import get_voice_assistant

print("\n1️⃣ Initializing Voice Assistant...")
va = get_voice_assistant(gemini_api_key=os.getenv('GEMINI_API_KEY'))

print(f"\n📊 Status:")
print(f"   Gemini 2.5 Pro TTS: {'✅' if va.gemini_tts else '❌'}")
print(f"   Coqui XTTS-v2: {'✅' if va.coqui_tts else '❌'}")
print(f"   gTTS Fallback: {'✅' if va else '❌'}")
print(f"   Sulafat Voice Sample: {'✅' if va.sulafat_voice_file else '❌'}")

print("\n2️⃣ Testing Gemini 2.5 Pro TTS...")
test_text = "Hello! This is Sulafat speaking with Indian English accent using Gemini 2.5 Pro TTS. Welcome to Stark Digital Media Services!"

print(f"   Text: {test_text}")
print(f"   Voice: Sulafat (Indian English)")
print(f"   Generating...")

audio_path = va.generate_speech(test_text, emotion="energetic")

if audio_path:
    print(f"\n✅ SUCCESS!")
    print(f"   Audio generated: {audio_path}")
    print(f"   File size: {os.path.getsize(audio_path)} bytes")
    print(f"   Engine: {'Gemini 2.5 Pro' if 'gemini' in audio_path else 'Coqui XTTS-v2' if 'coqui' in audio_path else 'gTTS'}")
    
    print(f"\n🔊 Playing audio...")
    va.play_audio(audio_path, async_play=False)  # Blocking playback
    
    print(f"\n🎉 Voice generation successful!")
else:
    print(f"\n❌ FAILED - Audio generation failed")
    sys.exit(1)

print("\n" + "="*80)
print("✅ Test Complete!")
print("="*80)

