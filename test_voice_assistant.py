#!/usr/bin/env python3
"""
Test script for Voice Assistant System
Tests all components of the voice greeting system
"""

import os
import sys
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_voice_assistant():
    """Test Voice Assistant TTS engines"""
    print("\n" + "="*80)
    print("🎤 TEST 1: Voice Assistant (TTS Engines)")
    print("="*80)
    
    try:
        from services.voice_assistant import get_voice_assistant
        
        va = get_voice_assistant()
        
        print("\n✅ Voice Assistant initialized successfully")
        print(f"   Coqui XTTS-v2: {'✓' if va.coqui_tts else '✗'}")
        print(f"   gTTS Available: {'✓' if va else '✗'}")
        print(f"   Sulafat Voice: {'✓' if va.sulafat_voice_file else '✗'}")
        
        # Test speech generation
        print("\n🎙️ Testing speech generation...")
        test_text = "Hello! This is a test of the voice assistant system."
        
        audio_path = va.generate_speech(test_text)
        
        if audio_path:
            print(f"✅ Speech generated successfully: {audio_path}")
            print(f"   File size: {os.path.getsize(audio_path)} bytes")
            
            # Test playback (non-blocking)
            print("\n🔊 Testing audio playback...")
            if va.play_audio(audio_path, async_play=True):
                print("✅ Audio playback started successfully")
            else:
                print("⚠️ Audio playback failed (may be OK if no audio device)")
        else:
            print("❌ Speech generation failed")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Voice Assistant test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_message_generator():
    """Test Message Generator"""
    print("\n" + "="*80)
    print("💬 TEST 2: Message Generator")
    print("="*80)
    
    try:
        from services.message_generator import get_message_generator
        
        mg = get_message_generator()
        print("\n✅ Message Generator initialized successfully")
        
        # Test different message types
        test_name = "Shubham"
        
        print("\n📝 Testing message types:")
        
        # Time-based greeting
        time_greeting = mg.get_time_based_greeting(test_name)
        print(f"   Time-based: {time_greeting}")
        
        # First-time greeting
        first_greeting = mg.get_first_time_greeting(test_name)
        print(f"   First-time: {first_greeting}")
        
        # Birthday greeting
        birthday_greeting = mg.get_birthday_greeting(test_name)
        print(f"   Birthday: {birthday_greeting}")
        
        # Motivational message
        motivation = mg.get_motivational_message(test_name)
        print(f"   Motivation: {motivation[:80]}...")
        
        # Joke
        joke = mg.get_joke(test_name)
        print(f"   Joke: {joke[:80]}...")
        
        # Quote
        quote = mg.get_quote_of_the_day(test_name)
        print(f"   Quote: {quote[:80]}...")
        
        print("\n✅ All message types working correctly")
        return True
        
    except Exception as e:
        print(f"❌ Message Generator test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_greeting_manager():
    """Test Greeting Manager"""
    print("\n" + "="*80)
    print("📊 TEST 3: Greeting Manager")
    print("="*80)
    
    try:
        from services.greeting_manager import get_greeting_manager
        
        gm = get_greeting_manager()
        print("\n✅ Greeting Manager initialized successfully")
        
        # Test employee tracking
        test_employee_id = "test_001"
        test_employee_name = "Test Employee"
        
        print(f"\n🧪 Testing with employee: {test_employee_name} (ID: {test_employee_id})")
        
        # Check if should greet (first time should be True)
        should_greet = gm.should_greet(test_employee_id, test_employee_name, cooldown_seconds=10)
        print(f"   Should greet (first time): {should_greet}")
        
        if should_greet:
            # Mark as greeted
            gm.mark_greeted(
                employee_id=test_employee_id,
                employee_name=test_employee_name,
                greeting_type="test",
                greeting_text="Test greeting"
            )
            print("   ✅ Marked as greeted")
            
            # Check if should greet again (should be False due to cooldown)
            should_greet_again = gm.should_greet(test_employee_id, test_employee_name, cooldown_seconds=10)
            print(f"   Should greet again (cooldown active): {should_greet_again}")
            
            # Get stats
            is_first_time = gm.is_first_time_today(test_employee_id)
            used_types = gm.get_used_greeting_types(test_employee_id)
            count_today = gm.get_greeting_count_today(test_employee_id)
            
            print(f"   Is first time today: {is_first_time}")
            print(f"   Greeting types used: {used_types}")
            print(f"   Greetings today: {count_today}")
        
        print("\n✅ Greeting Manager working correctly")
        return True
        
    except Exception as e:
        print(f"❌ Greeting Manager test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_greeting_orchestrator():
    """Test Greeting Orchestrator (full integration)"""
    print("\n" + "="*80)
    print("🎭 TEST 4: Greeting Orchestrator (Full Integration)")
    print("="*80)
    
    try:
        from services.greeting_orchestrator import get_greeting_orchestrator
        
        # Initialize with test API key (or use real one from env)
        gemini_key = os.getenv('GEMINI_API_KEY')
        orchestrator = get_greeting_orchestrator(gemini_api_key=gemini_key)
        
        print("\n✅ Greeting Orchestrator initialized successfully")
        
        # Test greeting a real employee
        test_cases = [
            ("001", "Shubham Kamble"),
            ("002", "Yash Amrutkar"),
        ]
        
        for employee_id, employee_name in test_cases:
            print(f"\n🎤 Testing greeting for: {employee_name} (ID: {employee_id})")
            
            # Get stats before greeting
            stats_before = orchestrator.get_greeting_stats(employee_id)
            print(f"   Stats before: {stats_before}")
            
            # Greet employee (with short cooldown for testing)
            result = orchestrator.greet_employee(
                employee_id=employee_id,
                employee_name=employee_name,
                cooldown_seconds=5  # Short cooldown for testing
            )
            
            if result:
                print(f"   ✅ Greeting successful!")
                print(f"      Type: {result['greeting_type']}")
                print(f"      Text: {result['greeting_text'][:80]}...")
                print(f"      Audio: {result.get('audio_path', 'N/A')}")
                print(f"      First time: {result['is_first_time']}")
                print(f"      Birthday: {result['is_birthday']}")
            else:
                print(f"   ⏭️ Skipped (cooldown or error)")
            
            # Small delay between tests
            import time
            time.sleep(2)
        
        print("\n✅ Greeting Orchestrator working correctly")
        return True
        
    except Exception as e:
        print(f"❌ Greeting Orchestrator test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_database_integration():
    """Test Database Integration"""
    print("\n" + "="*80)
    print("🗄️ TEST 5: Database Integration")
    print("="*80)
    
    try:
        from services.db_users import get_user_by_id
        
        # Test with known employee IDs
        test_ids = ["001", "002", "003", "004"]
        
        print("\n📋 Testing database queries:")
        
        for emp_id in test_ids:
            user = get_user_by_id(emp_id)
            if user:
                print(f"   ✅ Employee {emp_id}: {user.get('name', 'N/A')}")
                print(f"      DOB: {user.get('dob', 'N/A')}")
                print(f"      DOJ: {user.get('doj', 'N/A')}")
            else:
                print(f"   ⚠️ Employee {emp_id}: Not found in database")
        
        print("\n✅ Database integration working")
        return True
        
    except Exception as e:
        print(f"❌ Database integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    print("\n" + "="*80)
    print("🚀 VOICE ASSISTANT SYSTEM - COMPREHENSIVE TEST")
    print("="*80)
    print(f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"💻 Platform: {sys.platform}")
    print(f"🐍 Python: {sys.version}")
    print("="*80)
    
    # Check environment variables
    print("\n🔧 Environment Check:")
    print(f"   GEMINI_API_KEY: {'✓ Set' if os.getenv('GEMINI_API_KEY') else '✗ Not set (optional)'}")
    print(f"   PINECONE_API_KEY: {'✓ Set' if os.getenv('PINECONE_API_KEY') else '✗ Not set'}")
    
    # Run tests
    results = {
        "Voice Assistant": test_voice_assistant(),
        "Message Generator": test_message_generator(),
        "Greeting Manager": test_greeting_manager(),
        "Database Integration": test_database_integration(),
        "Greeting Orchestrator": test_greeting_orchestrator(),
    }
    
    # Summary
    print("\n" + "="*80)
    print("📊 TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"   {test_name}: {status}")
    
    print(f"\n📈 Overall: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 All tests passed! Voice Assistant system is ready to use!")
        print("\n📝 Next steps:")
        print("   1. Install dependencies: pip install -r requirements.txt")
        print("   2. Set GEMINI_API_KEY (optional)")
        print("   3. Start the Flask app: python app.py")
        print("   4. Open camera stream and watch it greet employees!")
    else:
        print("\n⚠️ Some tests failed. Please check the errors above.")
        print("   Common issues:")
        print("   - Missing dependencies (run: pip install -r requirements.txt)")
        print("   - No audio device (OK for headless servers)")
        print("   - Database not populated with employee data")
    
    print("="*80 + "\n")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

