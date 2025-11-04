"""
Multi-Voice Orchestrator - Intelligent Voice Service Management
Automatically switches between Azure TTS, ElevenLabs, and Sarvam AI
Based on availability, quality, and performance requirements
"""

import os
import logging
from typing import Optional, Dict, Any, List
from enum import Enum
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

"""Limit to Edge-TTS and gTTS only"""

# Edge TTS assistant
try:
    from .edge_tts_voice_assistant import get_edge_tts_voice_assistant, EdgeTTSVoiceAssistant
    EDGE_AVAILABLE = True
except ImportError:
    EDGE_AVAILABLE = False
    logging.warning("Edge TTS voice assistant not available")
# gTTS production assistant (fallback)
try:
    from .production_voice_assistant import get_production_voice_assistant, ProductionVoiceAssistant
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False
    logging.warning("gTTS production voice assistant not available")

XTTS_AVAILABLE = False

logger = logging.getLogger(__name__)


class VoiceProvider(Enum):
    """Voice service providers"""
    EDGE = "edge"
    GTTS = "gtts"


class VoiceQuality(Enum):
    """Voice quality levels"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class MultiVoiceOrchestrator:
    """
    Multi-Voice Orchestrator for intelligent voice service management
    
    Features:
    - Automatic failover between voice services
    - Quality-based service selection
    - Performance monitoring and optimization
    - Emotion-aware voice switching
    - Load balancing across services
    """
    
    def __init__(self, 
                 primary_provider: VoiceProvider = VoiceProvider.EDGE,
                 fallback_providers: List[VoiceProvider] = None,
                 quality_preference: VoiceQuality = VoiceQuality.HIGH):
        """
        Initialize Multi-Voice Orchestrator
        
        Args:
            primary_provider: Primary voice service provider
            fallback_providers: List of fallback providers in order of preference
            quality_preference: Preferred voice quality level
        """
        self.primary_provider = primary_provider
        self.fallback_providers = fallback_providers or [
            VoiceProvider.GTTS
        ]
        self.quality_preference = quality_preference
        
        # Initialize voice assistants
        self.voice_assistants = {}
        self.service_status = {}
        self.performance_stats = {}
        
        self._initialize_services()
        
        logger.info("✅ Multi-Voice Orchestrator initialized")
        logger.info(f"   Primary Provider: {self.primary_provider.value}")
        logger.info(f"   Fallback Providers: {[p.value for p in self.fallback_providers]}")
        logger.info(f"   Quality Preference: {self.quality_preference.value}")
        logger.info(f"   Available Services: {list(self.service_status.keys())}")
    
    def _initialize_services(self):
        """Initialize all available voice services"""
        
        # Initialize Edge TTS (no API key required)
        if EDGE_AVAILABLE:
            try:
                edge_assistant = get_edge_tts_voice_assistant()
                self.voice_assistants[VoiceProvider.EDGE] = edge_assistant
                self.service_status[VoiceProvider.EDGE] = edge_assistant.available
                logger.info(f"✅ Edge TTS initialized: {'Available' if self.service_status[VoiceProvider.EDGE] else 'Unavailable'}")
            except Exception as e:
                logger.warning(f"⚠️  Edge TTS initialization failed: {e}")
                self.service_status[VoiceProvider.EDGE] = False

        # Initialize gTTS production assistant
        if GTTS_AVAILABLE:
            try:
                gtts_assistant = get_production_voice_assistant()
                self.voice_assistants[VoiceProvider.GTTS] = gtts_assistant
                self.service_status[VoiceProvider.GTTS] = gtts_assistant.available
                logger.info(f"✅ gTTS initialized: {'Available' if self.service_status[VoiceProvider.GTTS] else 'Unavailable'}")
            except Exception as e:
                logger.warning(f"⚠️  gTTS initialization failed: {e}")
                self.service_status[VoiceProvider.GTTS] = False

        # (duplicate Edge init removed)
    
    def _get_best_provider(self, emotion: str = "neutral") -> Optional[VoiceProvider]:
        """
        Get the best available voice provider based on current status and preferences
        
        Args:
            emotion: Emotion for voice selection
            
        Returns:
            Best available voice provider or None if none available
        """
        # Check primary provider first
        if (self.primary_provider in self.service_status and 
            self.service_status[self.primary_provider]):
            logger.info(f"🎯 Using primary provider: {self.primary_provider.value}")
            return self.primary_provider
        
        # Check fallback providers
        for provider in self.fallback_providers:
            if (provider in self.service_status and 
                self.service_status[provider]):
                logger.info(f"🔄 Switching to fallback provider: {provider.value}")
                return provider
        
        # If no providers available, return None
        logger.error("❌ No voice providers available")
        return None
    
    def _update_performance_stats(self, provider: VoiceProvider, success: bool, duration: float):
        """
        Update performance statistics for a provider
        
        Args:
            provider: Voice provider
            success: Whether the operation was successful
            duration: Operation duration in seconds
        """
        if provider not in self.performance_stats:
            self.performance_stats[provider] = {
                'total_requests': 0,
                'successful_requests': 0,
                'failed_requests': 0,
                'total_duration': 0.0,
                'average_duration': 0.0,
                'success_rate': 0.0
            }
        
        stats = self.performance_stats[provider]
        stats['total_requests'] += 1
        stats['total_duration'] += duration
        
        if success:
            stats['successful_requests'] += 1
        else:
            stats['failed_requests'] += 1
        
        stats['average_duration'] = stats['total_duration'] / stats['total_requests']
        stats['success_rate'] = stats['successful_requests'] / stats['total_requests']
    
    def generate_speech(self,
                       text: str,
                       output_file: str,
                       emotion: str = "neutral",
                       preferred_provider: Optional[VoiceProvider] = None) -> bool:
        """
        Generate speech using the best available voice service
        
        Args:
            text: Text to convert to speech
            output_file: Output file path
            emotion: Emotion for voice modulation
            preferred_provider: Preferred voice provider (if available)
            
        Returns:
            True if successful, False otherwise
        """
        start_time = datetime.now()
        
        # Build ordered providers list
        providers: List[VoiceProvider] = []
        if preferred_provider and (preferred_provider in self.service_status and self.service_status[preferred_provider]):
            providers = [preferred_provider]
        else:
            providers = [self.primary_provider] + (self.fallback_providers or [])

        for provider in providers:
            if not (provider in self.service_status and self.service_status[provider]):
                continue
            try:
                voice_assistant = self.voice_assistants[provider]
                success = voice_assistant.generate_speech(
                    text=text,
                    output_file=output_file,
                    emotion=emotion
                )
                duration = (datetime.now() - start_time).total_seconds()
                self._update_performance_stats(provider, success, duration)
                if success:
                    logger.info(f"✅ Speech generated successfully using {provider.value}")
                    return True
                else:
                    logger.error(f"❌ Speech generation failed using {provider.value}")
            except Exception as e:
                duration = (datetime.now() - start_time).total_seconds()
                self._update_performance_stats(provider, False, duration)
                logger.error(f"❌ Error generating speech with {provider.value}: {e}")
                continue
        logger.error("❌ All providers failed to generate speech")
        return False
    
    def generate_greeting(self,
                         text: str,
                         employee_id: str,
                         employee_name: str,
                         emotion: str = "neutral",
                         play_audio: bool = True,
                         use_cache: bool = True,
                         preferred_provider: Optional[VoiceProvider] = None) -> Optional[str]:
        """
        Generate and optionally play greeting audio using the best available service
        
        Args:
            text: Greeting text
            employee_id: Employee ID
            employee_name: Employee name
            emotion: Detected emotion for voice modulation
            play_audio: Whether to play audio immediately
            use_cache: Whether to use cached audio for repeated greetings
            preferred_provider: Preferred voice provider (if available)
            
        Returns:
            Path to generated audio file or None if failed
        """
        # Build ordered providers list
        providers: List[VoiceProvider] = []
        if preferred_provider and (preferred_provider in self.service_status and self.service_status[preferred_provider]):
            providers = [preferred_provider]
        else:
            providers = [self.primary_provider] + (self.fallback_providers or [])

        for provider in providers:
            if not (provider in self.service_status and self.service_status[provider]):
                continue
            try:
                voice_assistant = self.voice_assistants[provider]
                audio_file = voice_assistant.generate_greeting(
                    text=text,
                    employee_id=employee_id,
                    employee_name=employee_name,
                    emotion=emotion,
                    play_audio=play_audio,
                    use_cache=use_cache
                )
                if audio_file:
                    logger.info(f"✅ Greeting generated using {provider.value}")
                    return audio_file
            except Exception as e:
                logger.error(f"❌ Error generating greeting with {provider.value}: {e}")
                continue
        logger.error("❌ All providers failed to generate greeting")
        return None
    
    def speak(self, 
             text: str,
             emotion: str = "neutral",
             play: bool = True,
             preferred_provider: Optional[VoiceProvider] = None) -> Optional[str]:
        """
        Generate and optionally play speech using the best available service
        
        Args:
            text: Text to speak
            emotion: Emotion for voice adjustment
            play: Whether to play the audio immediately
            preferred_provider: Preferred voice provider (if available)
            
        Returns:
            Path to generated audio file or None if failed
        """
        # Build ordered providers list
        providers: List[VoiceProvider] = []
        if preferred_provider and (preferred_provider in self.service_status and self.service_status[preferred_provider]):
            providers = [preferred_provider]
        else:
            providers = [self.primary_provider] + (self.fallback_providers or [])

        for provider in providers:
            if not (provider in self.service_status and self.service_status[provider]):
                continue
            try:
                voice_assistant = self.voice_assistants[provider]
                audio_file = voice_assistant.speak(
                    text=text,
                    emotion=emotion,
                    play=play
                )
                if audio_file:
                    logger.info(f"✅ Speech generated using {provider.value}")
                    return audio_file
            except Exception as e:
                logger.error(f"❌ Error generating speech with {provider.value}: {e}")
                continue
        logger.error("❌ All providers failed to speak")
        return None
    
    def get_service_status(self) -> Dict[str, Any]:
        """
        Get status of all voice services
        
        Returns:
            Dictionary with service status information
        """
        return {
            'primary_provider': self.primary_provider.value,
            'fallback_providers': [p.value for p in self.fallback_providers],
            'service_status': {k.value: v for k, v in self.service_status.items()},
            'performance_stats': {k.value: v for k, v in self.performance_stats.items()},
            'available_services': [k.value for k, v in self.service_status.items() if v]
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive statistics from all voice services
        
        Returns:
            Dictionary with combined statistics
        """
        combined_stats = {
            'orchestrator': {
                'primary_provider': self.primary_provider.value,
                'fallback_providers': [p.value for p in self.fallback_providers],
                'available_services': [k.value for k, v in self.service_status.items() if v],
                'performance_stats': {k.value: v for k, v in self.performance_stats.items()}
            },
            'services': {}
        }
        
        # Get stats from each service
        for provider, voice_assistant in self.voice_assistants.items():
            try:
                service_stats = voice_assistant.get_stats()
                combined_stats['services'][provider.value] = service_stats
            except Exception as e:
                logger.warning(f"⚠️  Could not get stats for {provider.value}: {e}")
                combined_stats['services'][provider.value] = {'error': str(e)}
        
        return combined_stats


# Singleton instance
_multi_voice_orchestrator_instance: Optional[MultiVoiceOrchestrator] = None


def get_multi_voice_orchestrator(
    primary_provider: VoiceProvider = VoiceProvider.EDGE,
    fallback_providers: List[VoiceProvider] = None,
    quality_preference: VoiceQuality = VoiceQuality.HIGH,
    force_refresh: bool = False
) -> MultiVoiceOrchestrator:
    """
    Get or create MultiVoiceOrchestrator singleton instance
    
    Args:
        primary_provider: Primary voice service provider
        fallback_providers: List of fallback providers in order of preference
        quality_preference: Preferred voice quality level
        force_refresh: Force recreation of the instance
        
    Returns:
        MultiVoiceOrchestrator instance
    """
    global _multi_voice_orchestrator_instance
    
    if _multi_voice_orchestrator_instance is None or force_refresh:
        _multi_voice_orchestrator_instance = MultiVoiceOrchestrator(
            primary_provider=primary_provider,
            fallback_providers=fallback_providers,
            quality_preference=quality_preference
        )
    
    return _multi_voice_orchestrator_instance
