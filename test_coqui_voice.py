#!/usr/bin/env python3
"""
Test Coqui XTTS-v2 voice cloning with Sulafat voice
"""

import sys
import os
from pathlib import Path

# Add project to path
sys.path.insert(0, '/home/stark/Desktop/Lost---Found-2.0')

print("="*80)
print("🎤 Testing Coqui XTTS-v2 Voice Cloning with Sulafat Voice")
print("="*80)

# Import voice assistant
from services.voice_assistant import get_voice_assistant

print("\n1️⃣ Initializing Voice Assistant...")
va = get_voice_assistant()

print(f"\n📊 Status:")
print(f"   Coqui XTTS-v2: {'✅' if va.coqui_tts else '❌'}")
print(f"   Sulafat Voice: {'✅' if va.sulafat_voice_file else '❌'}")
if va.sulafat_voice_file:
    print(f"   Voice Sample: {Path(va.sulafat_voice_file).name}")

if not va.coqui_tts or not va.sulafat_voice_file:
    print("\n❌ Cannot test - Coqui XTTS-v2 or voice sample not available")
    sys.exit(1)

print("\n2️⃣ Testing voice cloning...")
test_text = "Hello! This is a test of Sulafat voice cloning using Coqui XTTS version 2."

print(f"   Text: {test_text}")
print(f"   Generating...")

audio_path = va.generate_speech_coqui(test_text)

if audio_path:
    print(f"\n✅ SUCCESS!")
    print(f"   Audio generated: {audio_path}")
    print(f"   File size: {os.path.getsize(audio_path)} bytes")
    
    print(f"\n🔊 Playing audio...")
    va.play_audio(audio_path, async_play=False)  # Blocking playback
    
    print(f"\n🎉 Coqui XTTS-v2 with Sulafat voice is working perfectly!")
else:
    print(f"\n❌ FAILED - Audio generation failed")
    print(f"   Check logs above for error details")
    sys.exit(1)

print("\n" + "="*80)
print("✅ Test Complete - Voice cloning is ready!")
print("="*80)

