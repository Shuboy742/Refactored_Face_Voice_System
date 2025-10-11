#!/usr/bin/env python3
"""
Capture reference audio from Gemini Sulafat voice for XTTSv2 cloning.
This creates the reference audio sample needed for voice cloning.
"""

import os
import sys
from pathlib import Path
import struct
import mimetypes

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

# Import new Gemini API
try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    print("❌ google-genai not installed!")
    print("   Run: pip install google-genai")
    sys.exit(1)


def convert_to_wav(audio_data: bytes, mime_type: str) -> bytes:
    """
    Generates a WAV file header for the given audio data.
    
    Args:
        audio_data: The raw audio data as bytes
        mime_type: Mime type of the audio data
        
    Returns:
        bytes object representing the WAV file
    """
    parameters = parse_audio_mime_type(mime_type)
    bits_per_sample = parameters["bits_per_sample"]
    sample_rate = parameters["rate"]
    num_channels = 1
    data_size = len(audio_data)
    bytes_per_sample = bits_per_sample // 8
    block_align = num_channels * bytes_per_sample
    byte_rate = sample_rate * block_align
    chunk_size = 36 + data_size
    
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",          # ChunkID
        chunk_size,       # ChunkSize
        b"WAVE",          # Format
        b"fmt ",          # Subchunk1ID
        16,               # Subchunk1Size (16 for PCM)
        1,                # AudioFormat (1 for PCM)
        num_channels,     # NumChannels
        sample_rate,      # SampleRate
        byte_rate,        # ByteRate
        block_align,      # BlockAlign
        bits_per_sample,  # BitsPerSample
        b"data",          # Subchunk2ID
        data_size         # Subchunk2Size
    )
    return header + audio_data


def parse_audio_mime_type(mime_type: str) -> dict:
    """
    Parses bits per sample and rate from an audio MIME type string.
    
    Args:
        mime_type: The audio MIME type string
        
    Returns:
        Dictionary with "bits_per_sample" and "rate" keys
    """
    bits_per_sample = 16
    rate = 24000
    
    parts = mime_type.split(";")
    for param in parts:
        param = param.strip()
        if param.lower().startswith("rate="):
            try:
                rate_str = param.split("=", 1)[1]
                rate = int(rate_str)
            except (ValueError, IndexError):
                pass
        elif param.startswith("audio/L"):
            try:
                bits_per_sample = int(param.split("L", 1)[1])
            except (ValueError, IndexError):
                pass
    
    return {"bits_per_sample": bits_per_sample, "rate": rate}


def capture_sulafat_reference():
    """Capture clean reference audio from Gemini Sulafat voice."""
    
    print("=" * 80)
    print("🎤 CAPTURING SULAFAT VOICE REFERENCE FROM GEMINI 2.5 PRO TTS")
    print("=" * 80)
    print()
    
    # Get API key
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("❌ GEMINI_API_KEY not set!")
        print("   Please set your Gemini API key in .env file")
        return None
    
    print(f"✅ API key found: {api_key[:10]}...")
    print()
    
    # Configure Gemini
    client = genai.Client(api_key=api_key)
    
    # Create directory for reference samples
    ref_dir = Path("voice_samples/reference")
    ref_dir.mkdir(parents=True, exist_ok=True)
    
    # Reference texts - clear, expressive, varied tone
    # These capture the voice characteristics for cloning
    reference_texts = [
        "Hello! Welcome to Stark Digital Media Services Private Limited. I hope you have a wonderful and productive day ahead.",
        "Good morning! It's great to see you today. Your presence brings positive energy to our team.",
        "Happy birthday! Wishing you an absolutely fantastic year filled with success and happiness."
    ]
    
    print("🔄 Generating reference audio samples from Gemini Sulafat voice...")
    print()
    
    model = "gemini-2.5-pro-preview-tts"  # TTS-enabled model
    
    for idx, text in enumerate(reference_texts, 1):
        print(f"📝 Sample {idx}/3: {text[:60]}...")
        
        try:
            # Create content
            contents = [
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(
                            text=f"Read aloud in a warm, welcoming, energetic Indian English tone: {text}"
                        ),
                    ],
                ),
            ]
            
            # Configure speech with Sulafat voice
            generate_content_config = types.GenerateContentConfig(
                temperature=1,
                response_modalities=["audio"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name="Sulafat"
                        )
                    ),
                ),
            )
            
            # Generate audio stream
            audio_chunks = []
            for chunk in client.models.generate_content_stream(
                model=model,
                contents=contents,
                config=generate_content_config,
            ):
                if (chunk.candidates is None or
                    chunk.candidates[0].content is None or
                    chunk.candidates[0].content.parts is None):
                    continue
                
                # Get inline audio data
                if (chunk.candidates[0].content.parts[0].inline_data and
                    chunk.candidates[0].content.parts[0].inline_data.data):
                    inline_data = chunk.candidates[0].content.parts[0].inline_data
                    data_buffer = inline_data.data
                    
                    # Convert to WAV
                    file_extension = mimetypes.guess_extension(inline_data.mime_type)
                    if file_extension is None or file_extension != ".wav":
                        data_buffer = convert_to_wav(inline_data.data, inline_data.mime_type)
                    
                    audio_chunks.append(data_buffer)
            
            if not audio_chunks:
                print(f"   ⚠️  No audio data received for sample {idx}")
                continue
            
            # Save audio file
            output_path = ref_dir / f"sulafat_reference_{idx}.wav"
            with open(output_path, "wb") as f:
                for chunk in audio_chunks:
                    f.write(chunk)
            
            file_size = output_path.stat().st_size / 1024
            print(f"   ✅ Generated: {output_path.name} ({file_size:.1f} KB)")
            
        except Exception as e:
            print(f"   ❌ Error: {str(e)}")
            continue
        
        print()
    
    # Check results
    generated_files = list(ref_dir.glob("sulafat_reference_*.wav"))
    
    print("=" * 80)
    print("📊 CAPTURE COMPLETE")
    print("=" * 80)
    print()
    
    if generated_files:
        print(f"✅ Successfully generated {len(generated_files)} reference samples")
        print()
        print("📁 Reference files:")
        for f in sorted(generated_files):
            size = f.stat().st_size / 1024
            print(f"   • {f.name} ({size:.1f} KB)")
        
        print()
        print("🎯 Recommended for XTTSv2 cloning:")
        print(f"   {generated_files[0]}")
        print()
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print()
        print("✅ READY FOR VOICE CLONING!")
        print()
        print("Next step: Run voice cloning test")
        print("  python test_xtts_voice_cloning.py")
        print()
        
        return generated_files[0]
    else:
        print("❌ No reference samples generated!")
        print("   Please check:")
        print("   1. Your Gemini API key is correct")
        print("   2. You have internet connection")
        print("   3. The Gemini API is accessible")
        print()
        return None


if __name__ == "__main__":
    try:
        reference_path = capture_sulafat_reference()
        if reference_path:
            print(f"🎉 Primary reference audio ready: {reference_path}")
    except KeyboardInterrupt:
        print("\n\n⚠️  Capture interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Capture failed with error: {e}")
        import traceback
        traceback.print_exc()

