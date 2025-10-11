"""
Gemini 2.5 Pro TTS Assistant with Native Sulafat Voice
Official Gemini TTS API with high-quality voice synthesis
"""

import os
import logging
import struct
import mimetypes
from pathlib import Path
from datetime import datetime
from typing import Optional

# Audio playback
try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    logging.warning("pygame not available - audio playback disabled")

# Gemini API
try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    logging.warning("google-genai not available - Gemini TTS disabled")

logger = logging.getLogger(__name__)


class GeminiTTSAssistant:
    """
    Gemini 2.5 Pro TTS Assistant with Native Sulafat Voice
    
    Features:
    - Native Sulafat voice (Indian English female)
    - High-quality synthesis
    - Streaming audio generation
    - Natural prosody and intonation
    """
    
    def __init__(self, 
                 api_key: Optional[str] = None,
                 output_dir: str = "outputs/voice"):
        """
        Initialize Gemini TTS Assistant
        
        Args:
            api_key: Gemini API key
            output_dir: Directory to save generated audio files
        """
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create today's output directory
        today = datetime.now().strftime('%Y-%m-%d')
        self.today_output_dir = self.output_dir / today
        self.today_output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize Gemini client
        self.client = None
        self.available = False
        
        if GEMINI_AVAILABLE and self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
                self.available = True
                logger.info("✅ Gemini TTS Assistant initialized (Native Sulafat Voice)")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Gemini TTS: {e}")
                self.available = False
        else:
            logger.warning("⚠️  Gemini TTS not available (missing API key or library)")
    
    def _convert_to_wav(self, audio_data: bytes, mime_type: str) -> bytes:
        """
        Generates a WAV file header for the given audio data
        
        Args:
            audio_data: The raw audio data as bytes
            mime_type: Mime type of the audio data
            
        Returns:
            bytes object representing the WAV file
        """
        parameters = self._parse_audio_mime_type(mime_type)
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
    
    def _parse_audio_mime_type(self, mime_type: str) -> dict:
        """
        Parses bits per sample and rate from audio MIME type
        
        Args:
            mime_type: The audio MIME type string
            
        Returns:
            Dictionary with bits_per_sample and rate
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
    
    def generate_speech(self,
                       text: str,
                       output_file: str,
                       voice_name: str = "Sulafat") -> bool:
        """
        Generate speech using Gemini TTS with Sulafat voice
        
        Args:
            text: Text to convert to speech
            output_file: Output file path
            voice_name: Voice name (default: Sulafat)
            
        Returns:
            True if successful, False otherwise
        """
        if not self.available:
            return False
        
        try:
            logger.debug(f"🎤 Generating with Gemini TTS (Sulafat): {text[:50]}...")
            
            # Use the TTS-enabled model
            model = "gemini-2.5-pro-preview-tts"
            
            # Create content with greeting text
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
                            voice_name=voice_name
                        )
                    ),
                ),
            )
            
            # Generate audio stream
            audio_chunks = []
            for chunk in self.client.models.generate_content_stream(
                model=model,
                contents=contents,
                config=generate_content_config,
            ):
                if (chunk.candidates is None or 
                    chunk.candidates[0].content is None or 
                    chunk.candidates[0].content.parts is None):
                    continue
                
                # Check for inline audio data
                if (chunk.candidates[0].content.parts[0].inline_data and 
                    chunk.candidates[0].content.parts[0].inline_data.data):
                    inline_data = chunk.candidates[0].content.parts[0].inline_data
                    data_buffer = inline_data.data
                    
                    # Convert to WAV if needed
                    file_extension = mimetypes.guess_extension(inline_data.mime_type)
                    if file_extension is None or file_extension != ".wav":
                        data_buffer = self._convert_to_wav(inline_data.data, inline_data.mime_type)
                    
                    audio_chunks.append(data_buffer)
            
            if not audio_chunks:
                logger.error("❌ No audio data received from Gemini TTS")
                return False
            
            # Save combined audio
            with open(output_file, 'wb') as f:
                for chunk in audio_chunks:
                    f.write(chunk)
            
            logger.info(f"✅ Gemini TTS successful: {Path(output_file).name}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Gemini TTS generation failed: {e}")
            return False
    
    def generate_greeting(self,
                         text: str,
                         employee_id: str,
                         employee_name: str,
                         play_audio: bool = True) -> Optional[str]:
        """
        Generate and optionally play greeting audio
        
        Args:
            text: Greeting text
            employee_id: Employee ID
            employee_name: Employee name
            play_audio: Whether to play audio immediately
            
        Returns:
            Path to generated audio file or None if failed
        """
        # Create unique filename
        timestamp = datetime.now().strftime('%H%M%S')
        filename = f"{employee_id}_{timestamp}.wav"
        output_file = str(self.today_output_dir / filename)
        
        # Generate speech
        success = self.generate_speech(text, output_file, voice_name="Sulafat")
        
        if not success:
            logger.error(f"❌ Failed to generate greeting for {employee_name}")
            return None
        
        # Play audio if requested
        if play_audio and PYGAME_AVAILABLE:
            try:
                self.play_audio(output_file)
            except Exception as e:
                logger.error(f"❌ Audio playback failed: {e}")
        
        return output_file
    
    def play_audio(self, audio_file: str):
        """
        Play audio file
        
        Args:
            audio_file: Path to audio file
        """
        if not PYGAME_AVAILABLE:
            logger.warning("⚠️  Pygame not available - cannot play audio")
            return
        
        try:
            pygame.mixer.music.load(audio_file)
            pygame.mixer.music.play()
            
            # Wait for playback to finish
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            
            logger.debug(f"🔊 Played audio: {Path(audio_file).name}")
            
        except Exception as e:
            logger.error(f"❌ Failed to play audio: {e}")


# Singleton instance
_gemini_tts_assistant_instance: Optional[GeminiTTSAssistant] = None


def get_gemini_tts_assistant(
    api_key: Optional[str] = None,
    output_dir: str = "outputs/voice"
) -> GeminiTTSAssistant:
    """Get or create GeminiTTSAssistant singleton instance"""
    global _gemini_tts_assistant_instance
    
    if _gemini_tts_assistant_instance is None:
        _gemini_tts_assistant_instance = GeminiTTSAssistant(
            api_key=api_key,
            output_dir=output_dir
        )
    
    return _gemini_tts_assistant_instance

