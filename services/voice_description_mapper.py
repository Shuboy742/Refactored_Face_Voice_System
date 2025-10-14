"""
Voice Description Mapper
Converts natural language voice descriptions to API parameters
Enables precise voice control using descriptive prompts
"""

import re
import logging
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class VoiceCharacteristics:
    """Voice characteristics extracted from description"""
    stability: float = 0.4
    similarity_boost: float = 0.85
    style: float = 0.3
    use_speaker_boost: bool = True
    speaking_rate: float = 1.0
    pitch: float = 0.0
    energy_level: str = "moderate"
    accent: str = "indian"
    gender: str = "female"
    quality: str = "high"


class VoiceDescriptionMapper:
    """
    Maps natural language voice descriptions to ElevenLabs API parameters
    
    Supports descriptions like:
    - "A female speaker with Indian accent delivers expressive speech with moderate speed"
    - "Energetic and animated voice with high pitch and clear quality"
    - "Calm and gentle voice with slow pace and warm tone"
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Pattern mappings for voice characteristics
        self.accent_patterns = {
            r'indian|hindi|marathi|mumbai|delhi': 'indian',
            r'american|us|usa': 'american',
            r'british|uk|england': 'british',
            r'australian|aussie': 'australian'
        }
        
        self.gender_patterns = {
            r'female|woman|lady|she|her': 'female',
            r'male|man|guy|he|him': 'male'
        }
        
        self.speed_patterns = {
            r'very\s+slow|extremely\s+slow': 0.7,
            r'slow|slowly|leisurely': 0.85,
            r'moderate|normal|regular': 1.0,
            r'fast|quickly|rapid': 1.2,
            r'very\s+fast|extremely\s+fast|super\s+fast': 1.4
        }
        
        self.pitch_patterns = {
            r'very\s+low|extremely\s+low|deep': -0.3,
            r'low|lower': -0.15,
            r'normal|regular|moderate': 0.0,
            r'high|higher|elevated': 0.15,
            r'very\s+high|extremely\s+high': 0.3
        }
        
        self.energy_patterns = {
            r'very\s+calm|extremely\s+calm|monotone': {'stability': 0.8, 'style': 0.1, 'energy': 'very_low'},
            r'calm|gentle|soft|quiet': {'stability': 0.6, 'style': 0.2, 'energy': 'low'},
            r'moderate|normal|regular': {'stability': 0.4, 'style': 0.3, 'energy': 'moderate'},
            r'energetic|lively|animated|expressive': {'stability': 0.3, 'style': 0.4, 'energy': 'high'},
            r'very\s+energetic|extremely\s+energetic|super\s+animated': {'stability': 0.2, 'style': 0.5, 'energy': 'very_high'}
        }
        
        self.quality_patterns = {
            r'very\s+high\s+quality|crystal\s+clear|studio\s+quality': {'similarity_boost': 0.95, 'use_speaker_boost': True},
            r'high\s+quality|clear|crisp': {'similarity_boost': 0.85, 'use_speaker_boost': True},
            r'good\s+quality|decent': {'similarity_boost': 0.75, 'use_speaker_boost': True},
            r'low\s+quality|muffled|distant': {'similarity_boost': 0.6, 'use_speaker_boost': False}
        }
        
        self.expressiveness_patterns = {
            r'very\s+expressive|highly\s+expressive|dramatic': 0.6,
            r'expressive|animated|lively': 0.4,
            r'slightly\s+expressive|somewhat\s+expressive': 0.3,
            r'neutral|flat|monotone': 0.1,
            r'very\s+flat|extremely\s+monotone': 0.05
        }
        
        self.emotion_patterns = {
            r'happy|joyful|cheerful|upbeat': {'stability': 0.35, 'style': 0.4, 'emotion': 'happy'},
            r'sad|melancholy|down|depressed': {'stability': 0.6, 'style': 0.2, 'emotion': 'sad'},
            r'angry|mad|furious|irritated': {'stability': 0.4, 'style': 0.5, 'emotion': 'angry'},
            r'excited|thrilled|enthusiastic': {'stability': 0.25, 'style': 0.5, 'emotion': 'energetic'},
            r'calm|peaceful|serene|relaxed': {'stability': 0.7, 'style': 0.2, 'emotion': 'calm'},
            r'surprised|shocked|amazed': {'stability': 0.35, 'style': 0.45, 'emotion': 'surprise'},
            r'confident|assured|strong': {'stability': 0.4, 'style': 0.35, 'emotion': 'confident'}
        }
    
    def parse_voice_description(self, description: str) -> VoiceCharacteristics:
        """
        Parse natural language voice description into voice characteristics
        
        Args:
            description: Natural language description of desired voice
            
        Returns:
            VoiceCharacteristics object with extracted parameters
        """
        description_lower = description.lower()
        characteristics = VoiceCharacteristics()
        
        logger.debug(f"🎤 Parsing voice description: {description}")
        
        # Extract accent
        for pattern, accent in self.accent_patterns.items():
            if re.search(pattern, description_lower):
                characteristics.accent = accent
                logger.debug(f"   Detected accent: {accent}")
                break
        
        # Extract gender
        for pattern, gender in self.gender_patterns.items():
            if re.search(pattern, description_lower):
                characteristics.gender = gender
                logger.debug(f"   Detected gender: {gender}")
                break
        
        # Extract speaking rate/speed
        for pattern, rate in self.speed_patterns.items():
            if re.search(pattern, description_lower):
                characteristics.speaking_rate = rate
                logger.debug(f"   Detected speaking rate: {rate}")
                break
        
        # Extract pitch
        for pattern, pitch in self.pitch_patterns.items():
            if re.search(pattern, description_lower):
                characteristics.pitch = pitch
                logger.debug(f"   Detected pitch: {pitch}")
                break
        
        # Extract energy/animation level
        for pattern, energy_config in self.energy_patterns.items():
            if re.search(pattern, description_lower):
                characteristics.stability = energy_config['stability']
                characteristics.style = energy_config['style']
                characteristics.energy_level = energy_config['energy']
                logger.debug(f"   Detected energy: {energy_config['energy']} (stability: {energy_config['stability']}, style: {energy_config['style']})")
                break
        
        # Extract quality settings
        for pattern, quality_config in self.quality_patterns.items():
            if re.search(pattern, description_lower):
                characteristics.similarity_boost = quality_config['similarity_boost']
                characteristics.use_speaker_boost = quality_config['use_speaker_boost']
                characteristics.quality = 'high' if quality_config['similarity_boost'] > 0.8 else 'moderate'
                logger.debug(f"   Detected quality: {characteristics.quality} (similarity_boost: {quality_config['similarity_boost']})")
                break
        
        # Extract expressiveness
        for pattern, style_value in self.expressiveness_patterns.items():
            if re.search(pattern, description_lower):
                characteristics.style = style_value
                logger.debug(f"   Detected expressiveness: {style_value}")
                break
        
        # Extract emotion-specific settings
        for pattern, emotion_config in self.emotion_patterns.items():
            if re.search(pattern, description_lower):
                characteristics.stability = emotion_config['stability']
                characteristics.style = emotion_config['style']
                logger.debug(f"   Detected emotion: {emotion_config['emotion']} (stability: {emotion_config['stability']}, style: {emotion_config['style']})")
                break
        
        return characteristics
    
    def characteristics_to_elevenlabs_params(self, characteristics: VoiceCharacteristics) -> Dict[str, Any]:
        """
        Convert voice characteristics to ElevenLabs API parameters
        
        Args:
            characteristics: VoiceCharacteristics object
            
        Returns:
            Dictionary with ElevenLabs API parameters
        """
        return {
            "stability": max(0.0, min(1.0, characteristics.stability)),
            "similarity_boost": max(0.0, min(1.0, characteristics.similarity_boost)),
            "style": max(0.0, min(1.0, characteristics.style)),
            "use_speaker_boost": characteristics.use_speaker_boost
        }
    
    def get_model_settings(self, characteristics: VoiceCharacteristics) -> Dict[str, Any]:
        """
        Get additional model settings based on characteristics
        
        Args:
            characteristics: VoiceCharacteristics object
            
        Returns:
            Dictionary with additional settings
        """
        settings = {
            "model_id": "eleven_multilingual_v2",
            "output_format": "mp3_44100_128"
        }
        
        # Adjust model based on accent
        if characteristics.accent == "indian":
            settings["model_id"] = "eleven_multilingual_v2"  # Best for Indian English
        elif characteristics.accent in ["american", "british"]:
            settings["model_id"] = "eleven_monolingual_v1"  # Good for native English
        
        # Adjust quality based on characteristics
        if characteristics.quality == "high":
            settings["output_format"] = "mp3_44100_128"
        else:
            settings["output_format"] = "mp3_22050_32"
        
        return settings
    
    def create_voice_prompt(self, text: str, description: str) -> Tuple[str, Dict[str, Any]]:
        """
        Create voice generation prompt with description-based parameters
        
        Args:
            text: Text to speak
            description: Voice description
            
        Returns:
            Tuple of (text, voice_parameters)
        """
        characteristics = self.parse_voice_description(description)
        voice_params = self.characteristics_to_elevenlabs_params(characteristics)
        model_settings = self.get_model_settings(characteristics)
        
        # Combine parameters
        full_params = {
            "text": text,
            "voice_settings": voice_params,
            **model_settings
        }
        
        logger.info(f"🎭 Voice prompt created:")
        logger.info(f"   Text: {text[:50]}...")
        logger.info(f"   Description: {description}")
        logger.info(f"   Characteristics: {characteristics.accent} {characteristics.gender}, {characteristics.energy_level} energy")
        logger.info(f"   Parameters: stability={voice_params['stability']:.2f}, style={voice_params['style']:.2f}")
        
        return text, full_params


# Pre-defined voice descriptions for common scenarios
VOICE_DESCRIPTIONS = {
    "indian_female_energetic": (
        "A female speaker with Indian accent delivers expressive and animated speech "
        "with moderate speed and slightly elevated pitch. The recording is of very high quality, "
        "with the speaker's voice sounding clear, energetic, and professional."
    ),
    
    "indian_female_calm": (
        "A gentle female speaker with Indian accent delivers calm and soothing speech "
        "with slow pace and warm tone. The recording is crystal clear with a peaceful, "
        "reassuring voice quality."
    ),
    
    "indian_female_excited": (
        "An enthusiastic female speaker with Indian accent delivers very energetic and "
        "highly expressive speech with fast pace and elevated pitch. The voice is "
        "animated, cheerful, and full of positive energy with studio quality clarity."
    ),
    
    "indian_female_professional": (
        "A confident female speaker with Indian accent delivers clear and articulate speech "
        "with moderate pace and professional tone. The recording quality is excellent "
        "with authoritative yet friendly voice characteristics."
    ),
    
    "indian_female_friendly": (
        "A warm and friendly female speaker with Indian accent delivers slightly expressive "
        "speech with comfortable pace and welcoming tone. The voice quality is high "
        "with clear pronunciation and approachable characteristics."
    )
}


# Global mapper instance
_voice_mapper = None

def get_voice_description_mapper() -> VoiceDescriptionMapper:
    """Get global voice description mapper instance"""
    global _voice_mapper
    if _voice_mapper is None:
        _voice_mapper = VoiceDescriptionMapper()
    return _voice_mapper
