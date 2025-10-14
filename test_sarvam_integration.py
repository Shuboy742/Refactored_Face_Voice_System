#!/usr/bin/env python3
"""
Test Sarvam AI Voice Integration
Tests the complete voice fallback chain: Sarvam AI → ElevenLabs → XTTS → gTTS
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

def test_sarvam_ai_direct():
    """Test Sarvam AI voice assistant directly"""
    print("\n" + "="*80)
    print("TEST 1: Sarvam AI Direct Integration")
    print("="*80)
    
    try:
        from services.sarvam_voice_assistant import get_sarvam_voice_assistant
        
        # Get API key
        api_key = os.getenv('SARVAM_API_KEY', 'sk_s4n38fzi_ZKnUvaVk4hpHmwIS3Le7ExHe')
        speaker = os.getenv('SARVAM_SPEAKER', 'anushka')
        
        print(f"📌 API Key: {api_key[:20]}...{api_key[-10:]}")
        print(f"📌 Speaker: {speaker}")
        print()
        
        # Initialize assistant
        print("🔄 Initializing Sarvam AI assistant...")
        assistant = get_sarvam_voice_assistant(
            api_key=api_key,
            speaker=speaker
        )
        
        if not assistant.available:
            print("❌ Sarvam AI assistant not available!")
            return False
        
        print(f"✅ Sarvam AI initialized successfully")
        print(f"   Speaker: {assistant.speaker}")
        print(f"   Model: Bulbul v2")
        print()
        
        # Test greetings
        test_cases = [
            ("Hello! Welcome to our office.", "neutral"),
            ("Good morning! Hope you have a great day!", "energetic"),
            ("Happy birthday! Wishing you an amazing year ahead!", "happy"),
        ]
        
        for idx, (text, emotion) in enumerate(test_cases, 1):
            print(f"🧪 Test {idx}/{len(test_cases)}: {emotion.upper()}")
            print(f"   Text: {text}")
            
            audio_file = assistant.speak(
                text=text,
                emotion=emotion,
                play=False  # Don't play during test
            )
            
            if audio_file and Path(audio_file).exists():
                size = Path(audio_file).stat().st_size / 1024
                print(f"   ✅ Generated: {Path(audio_file).name} ({size:.1f} KB)")
            else:
                print(f"   ❌ Failed to generate audio")
                return False
            print()
        
        # Get stats
        stats = assistant.get_stats()
        print("📊 Sarvam AI Statistics:")
        print(f"   Engine: {stats.get('voice_engine')}")
        print(f"   Voice: {stats.get('voice_name')}")
        print(f"   Model: {stats.get('model')}")
        print(f"   Audio generated: {stats.get('audio_generated_today')}")
        print(f"   Cached audio: {stats.get('cached_audio')}")
        print()
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("💡 Run: pip install sarvamai")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_greeting_orchestrator():
    """Test complete greeting orchestrator with fallback chain"""
    print("\n" + "="*80)
    print("TEST 2: Multi-Voice Greeting Orchestrator (Fallback Chain)")
    print("="*80)
    
    try:
        from services.elevenlabs_greeting_orchestrator import get_elevenlabs_greeting_orchestrator
        
        # Get API keys
        gemini_key = os.getenv('GEMINI_API_KEY')
        sarvam_key = os.getenv('SARVAM_API_KEY', 'sk_s4n38fzi_ZKnUvaVk4hpHmwIS3Le7ExHe')
        eleven_key = os.getenv('ELEVEN_API_KEY')
        voice_id = os.getenv('VOICE_ID', '0ZOhGcBopt9S6GBK8tnj')
        sarvam_speaker = os.getenv('SARVAM_SPEAKER', 'anushka')
        
        print("🔄 Initializing Multi-Voice Orchestrator...")
        print(f"   Gemini API: {'✓' if gemini_key else '✗'}")
        print(f"   Sarvam AI: {'✓' if sarvam_key else '✗'}")
        print(f"   ElevenLabs: {'✓' if eleven_key else '✗'}")
        print()
        
        # Initialize orchestrator
        orchestrator = get_elevenlabs_greeting_orchestrator(
            gemini_api_key=gemini_key,
            sarvam_api_key=sarvam_key,
            elevenlabs_api_key=eleven_key,
            voice_id=voice_id,
            cooldown_minutes=0,  # No cooldown for testing
            sarvam_speaker=sarvam_speaker
        )
        
        # Check availability
        if not orchestrator.is_available():
            print("❌ Orchestrator not available (no voice services or LLM)")
            print("💡 Make sure at least one TTS service is configured")
            # Still show status even if not fully available
        
        # Get voice status
        voice_status = orchestrator.get_voice_status()
        print("📊 Voice Services Status:")
        for key, info in voice_status.items():
            status = '✓' if info['available'] else '✗'
            print(f"   {status} Priority {info['priority']}: {info['name']}")
        print()
        
        # Test greeting generation
        print("🧪 Testing greeting generation...")
        print(f"   Employee ID: test_001")
        print(f"   Employee Name: Shubham Kamble")
        print(f"   Emotion: happy")
        print()
        
        result = orchestrator.greet_employee(
            employee_id="test_001",
            employee_name="Shubham Kamble",
            detected_emotion="happy",
            play_audio=False  # Don't play during test
        )
        
        if result:
            print("✅ Greeting generated successfully!")
            print(f"   Text: {result.get('greeting_text')}")
            print(f"   Type: {result.get('greeting_type')}")
            print(f"   Voice Method: {result.get('voice_method')}")
            print(f"   Audio File: {result.get('audio_file')}")
            print(f"   Voice Emotion: {result.get('voice_emotion')}")
            
            # Check if audio file exists
            audio_file = result.get('audio_file')
            if audio_file and Path(audio_file).exists():
                size = Path(audio_file).stat().st_size / 1024
                print(f"   File Size: {size:.1f} KB")
            print()
            return True
        else:
            print("⚠️  Greeting generation returned None")
            print("   This is expected if cooldown is active or no voice services available")
            print()
            return False
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_fallback_priority():
    """Test that fallback priority is correctly configured"""
    print("\n" + "="*80)
    print("TEST 3: Fallback Priority Order")
    print("="*80)
    
    try:
        from services.elevenlabs_greeting_orchestrator import (
            SARVAM_AVAILABLE,
            ELEVENLABS_AVAILABLE,
            XTTS_AVAILABLE,
            GTTS_AVAILABLE
        )
        
        print("📦 Package Availability:")
        print(f"   {'✓' if SARVAM_AVAILABLE else '✗'} sarvamai (Priority 1)")
        print(f"   {'✓' if ELEVENLABS_AVAILABLE else '✗'} elevenlabs (Priority 2)")
        print(f"   {'✓' if XTTS_AVAILABLE else '✗'} TTS/Coqui (Priority 3)")
        print(f"   {'✓' if GTTS_AVAILABLE else '✗'} gTTS (Priority 4)")
        print()
        
        if SARVAM_AVAILABLE:
            print("✅ Sarvam AI is available as primary voice service")
        else:
            print("⚠️  Sarvam AI not available - will use fallback services")
            print("💡 Run: pip install sarvamai")
        
        print()
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    """Run all tests"""
    print("╔" + "="*78 + "╗")
    print("║" + " "*20 + "SARVAM AI INTEGRATION TEST SUITE" + " "*26 + "║")
    print("╚" + "="*78 + "╝")
    
    results = []
    
    # Test 1: Fallback priority
    results.append(("Fallback Priority", test_fallback_priority()))
    
    # Test 2: Sarvam AI direct
    results.append(("Sarvam AI Direct", test_sarvam_ai_direct()))
    
    # Test 3: Greeting orchestrator
    results.append(("Greeting Orchestrator", test_greeting_orchestrator()))
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print()
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Sarvam AI integration is working correctly.")
    else:
        print("\n⚠️  Some tests failed. Check the output above for details.")
    
    print("="*80)
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

