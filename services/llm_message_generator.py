"""
LLM-Powered Smart Message Generator
Uses lightweight LLM (Gemini Flash) to generate unique, contextual greetings
"""

import os
import logging
import json
from datetime import datetime, date
from typing import Optional, Dict, Any
import random

# Try to import Gemini API
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    logging.warning("google-generativeai not available - LLM features disabled")

logger = logging.getLogger(__name__)


class LLMMessageGenerator:
    """
    AI-Powered Message Generator using Gemini Flash
    Generates unique, contextual greetings with personality
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize LLM Message Generator
        
        Args:
            api_key: Gemini API key
        """
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        self.model = None
        self.enabled = False
        
        if GEMINI_AVAILABLE and self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                # Use latest stable Gemini Flash (works with all API versions)
                try:
                    # Try gemini-flash-latest (alias for latest stable Flash)
                    self.model = genai.GenerativeModel('gemini-flash-latest')
                    logger.info("✅ LLM Message Generator initialized (Gemini Flash Latest)")
                except:
                    # Fallback to gemini-2.5-flash
                    try:
                        self.model = genai.GenerativeModel('gemini-2.5-flash')
                        logger.info("✅ LLM Message Generator initialized (Gemini 2.5 Flash)")
                    except:
                        # Final fallback to gemini-pro-latest
                        try:
                            self.model = genai.GenerativeModel('gemini-pro-latest')
                            logger.info("✅ LLM Message Generator initialized (Gemini Pro Latest)")
                        except Exception as e:
                            logger.error(f"❌ Failed to initialize Gemini models: {e}")
                            self.model = None
                            self.enabled = False
                            return
                
                self.enabled = True
            except Exception as e:
                logger.error(f"❌ Failed to initialize Gemini: {e}")
                self.enabled = False
        else:
            logger.warning("⚠️  LLM Message Generator disabled (no API key or library)")
    
    def _create_prompt(self, 
                       name: str,
                       context: Dict[str, Any]) -> str:
        """
        Create a prompt for the LLM
        
        Args:
            name: Employee name
            context: Context dictionary with greeting type, time, etc.
            
        Returns:
            Prompt string
        """
        time_of_day = context.get('time_of_day', 'day')
        greeting_type = context.get('type', 'general')
        is_birthday = context.get('is_birthday', False)
        is_first_time = context.get('is_first_time', False)
        previous_greetings = context.get('previous_greetings', [])
        
        # Extract context details
        is_new_employee = context.get('is_new_employee', False)
        appearance_count = context.get('appearance_count', 0)
        detected_emotion = context.get('detected_emotion', 'neutral')
        
        # Base instruction
        prompt = f"""You are a friendly, energetic Indian female voice assistant greeting employees at Stark Digital Media Services Private Limited.

Generate a unique, warm greeting in Indian English accent style. Keep it natural, conversational, and under 25 words.

Employee: {name}
Time: {time_of_day}
Detected Emotion: {detected_emotion}
"""
        
        # Add context-specific instructions based on greeting type
        if greeting_type == 'welcome_company':
            prompt += f"\nContext: This is {name}'s FIRST TIME EVER at our company! Give a warm welcome mentioning 'Stark Digital Media Services Private Limited'. Make them feel special and welcomed!"
        
        elif greeting_type == 'time_based':
            prompt += f"\nContext: This is {name}'s first appearance today. Give a warm {time_of_day} greeting (Good morning/afternoon/evening). Be energetic and welcoming!"
        
        elif greeting_type == 'positive_thought':
            prompt += f"\nContext: {name} is here for the 2nd time today. Share a positive thought or uplifting quote to inspire them. Be encouraging!"
        
        elif greeting_type == 'work_question':
            prompt += f"\nContext: {name} is here for the 3rd time today. Ask something work-related like 'How's your project going?' or 'Making good progress today?'. Be supportive!"
        
        elif greeting_type == 'joke':
            prompt += f"\nContext: {name} is here for the 4th time today. Tell a light, work-appropriate joke to brighten their day. Make it fun and relatable!"
        
        elif greeting_type == 'motivation':
            prompt += f"\nContext: Motivate {name} with an inspiring message. Be uplifting, energetic, and encouraging!"
        
        elif is_birthday:
            prompt += f"\nContext: It's {name}'s BIRTHDAY! 🎂 Give an enthusiastic birthday wish with energy and warmth."
        
        elif greeting_type == 'appreciation':
            prompt += f"\nContext: Appreciate {name}'s work and dedication. Be genuine and encouraging."
        
        elif greeting_type == 'energy':
            prompt += f"\nContext: Give {name} an energy boost! Be enthusiastic and motivating."
        
        else:
            prompt += f"\nContext: Give a friendly, personalized {time_of_day} greeting."
        
        # Add variety instruction
        if previous_greetings:
            prompt += f"\n\nIMPORTANT: Don't repeat these phrases used before: {', '.join(previous_greetings[-3:])}"
        
        prompt += """

Requirements:
- Use Indian English expressions naturally (like "yaar", "awesome", "fantastic")
- Be warm, energetic, and friendly
- Keep it under 25 words
- No emojis in text output
- Sound natural and conversational
- Make it unique each time

Generate ONLY the greeting text, nothing else:"""
        
        return prompt
    
    def generate_greeting(self,
                         name: str,
                         context: Dict[str, Any]) -> Optional[str]:
        """
        Generate a unique greeting using LLM
        
        Args:
            name: Employee name
            context: Context dictionary
            
        Returns:
            Generated greeting string or None if failed
        """
        if not self.enabled:
            return None
        
        try:
            prompt = self._create_prompt(name, context)
            
            # Generate with temperature for variety
            response = self.model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(
                    temperature=0.9,  # High temperature for creativity
                    top_p=0.95,
                    top_k=40,
                    max_output_tokens=100,
                )
            )
            
            # Handle multi-part responses properly
            try:
                # Try simple text accessor first
                greeting = response.text.strip()
            except ValueError:
                # If it fails, extract text from parts
                if response.candidates and len(response.candidates) > 0:
                    parts = response.candidates[0].content.parts
                    greeting = "".join(part.text for part in parts if hasattr(part, 'text')).strip()
                else:
                    logger.warning("⚠️ LLM response has no candidates")
                    return None
            
            # Remove quotes if present
            greeting = greeting.strip('"').strip("'")
            
            logger.debug(f"🤖 LLM generated: {greeting}")
            return greeting
            
        except Exception as e:
            logger.error(f"❌ LLM generation failed: {e}")
            return None
    
    def generate_birthday_greeting(self, name: str) -> Optional[str]:
        """Generate special birthday greeting"""
        context = {
            'type': 'birthday',
            'is_birthday': True,
            'time_of_day': self._get_time_of_day()
        }
        return self.generate_greeting(name, context)
    
    def generate_welcome_greeting(self, name: str) -> Optional[str]:
        """Generate welcome greeting for first-time today"""
        context = {
            'type': 'welcome',
            'is_first_time': True,
            'time_of_day': self._get_time_of_day()
        }
        return self.generate_greeting(name, context)
    
    def generate_motivational_greeting(self, name: str) -> Optional[str]:
        """Generate motivational greeting"""
        context = {
            'type': 'motivation',
            'time_of_day': self._get_time_of_day()
        }
        return self.generate_greeting(name, context)
    
    def generate_joke_greeting(self, name: str) -> Optional[str]:
        """Generate greeting with a joke"""
        context = {
            'type': 'joke',
            'time_of_day': self._get_time_of_day()
        }
        return self.generate_greeting(name, context)
    
    def _get_time_of_day(self) -> str:
        """Get current time of day"""
        hour = datetime.now().hour
        if 5 <= hour < 12:
            return "morning"
        elif 12 <= hour < 17:
            return "afternoon"
        else:
            return "evening"


# Singleton instance
_llm_generator_instance: Optional[LLMMessageGenerator] = None


def get_llm_message_generator(api_key: Optional[str] = None) -> LLMMessageGenerator:
    """Get or create LLMMessageGenerator singleton instance"""
    global _llm_generator_instance
    
    if _llm_generator_instance is None:
        _llm_generator_instance = LLMMessageGenerator(api_key)
    
    return _llm_generator_instance

