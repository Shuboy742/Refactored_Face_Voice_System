"""
Marathi Name Translator
Converts English names to Marathi Devanagari for accurate TTS pronunciation
"""

import logging
from typing import Optional, Dict, Tuple
import os

logger = logging.getLogger(__name__)

# Try to import Google Translate
try:
    from googletrans import Translator
    GOOGLETRANS_AVAILABLE = True
except ImportError:
    GOOGLETRANS_AVAILABLE = False
    logger.warning("googletrans not available - install with: pip install googletrans==4.0.0-rc1")

# Try to import deep-translator as fallback
try:
    from deep_translator import GoogleTranslator
    DEEP_TRANSLATOR_AVAILABLE = True
except ImportError:
    DEEP_TRANSLATOR_AVAILABLE = False


class MarathiNameTranslator:
    """
    Translates Indian names to Marathi Devanagari script for accurate pronunciation
    
    Features:
    - Transliterates names to Devanagari (not translation)
    - Caches translations for performance
    - Fallback to phonetic spelling if translation fails
    - Only translates names/surnames, not entire greetings
    """
    
    def __init__(self, cache_file: str = "data/name_devanagari_cache.json", 
                 learned_file: str = "data/learned_devanagari_mappings.json"):
        """
        Initialize Marathi name translator
        
        Args:
            cache_file: File to cache Devanagari translations
            learned_file: File to store learned Devanagari mappings from feedback
        """
        from pathlib import Path
        import json
        
        self.cache_file = Path(cache_file)
        self.cache_file.parent.mkdir(exist_ok=True)
        
        self.learned_file = Path(learned_file)
        self.learned_file.parent.mkdir(exist_ok=True)
        
        # Load cache
        self.translation_cache = {}
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    self.translation_cache = json.load(f)
            except Exception as e:
                logger.warning(f"Could not load translation cache: {e}")
        
        # Load learned mappings (user feedback)
        self.learned_devanagari = {}
        if self.learned_file.exists():
            try:
                with open(self.learned_file, 'r', encoding='utf-8') as f:
                    self.learned_devanagari = json.load(f)
                logger.info(f"📚 Loaded {len(self.learned_devanagari)} learned Devanagari mappings")
            except Exception as e:
                logger.warning(f"Could not load learned mappings: {e}")
        
        # Initialize translator
        self.translator = None
        if GOOGLETRANS_AVAILABLE:
            try:
                self.translator = Translator()
                self.translator_type = "googletrans"
                logger.info("✅ Marathi Name Translator initialized (googletrans)")
            except Exception as e:
                logger.warning(f"googletrans initialization failed: {e}")
        
        elif DEEP_TRANSLATOR_AVAILABLE:
            try:
                self.translator = GoogleTranslator(source='en', target='mr')
                self.translator_type = "deep_translator"
                logger.info("✅ Marathi Name Translator initialized (deep_translator)")
            except Exception as e:
                logger.warning(f"deep_translator initialization failed: {e}")
        
        if not self.translator:
            logger.warning("⚠️ No translation library available - using phonetic fallback only")
            self.translator_type = "none"
        
        # Static Devanagari mappings for common names (high confidence)
        self.devanagari_map = {
            # First names
            'shubham': 'शुभम',
            'yash': 'यश',
            'prabhuraj': 'प्रभुराज',
            'prabhu': 'प्रभु',
            'kunal': 'कुणाल',
            'akshay': 'अक्षय',
            'rushikesh': 'ऋषिकेश',
            'tejas': 'तेजस',
            'soham': 'सोहम',
            'vedant': 'वेदांत',
            'vishal': 'विशाल',
            'amit': 'अमित',
            'rahul': 'राहुल',
            'priya': 'प्रिया',
            'neha': 'नेहा',
            
            # Surnames (Marathi)
            'kambale': 'कांबळे',
            'kamble': 'कांबळे',
            'amrutkar': 'अमृतकर',
            'dhondge': 'ढोंडगे',
            'patil': 'पाटील',
            'jadhav': 'जाधव',
            'chavan': 'चव्हाण',
            'shinde': 'शिंदे',
            'kulkarni': 'कुलकर्णी',
            'deshmukh': 'देशमुख',
            'pawar': 'पवार',
            'mane': 'माने',
            'bhosale': 'भोसले',
            'gaikwad': 'गायकवाड',
            'shelke': 'शेळके',
            'meshram': 'मेश्राम',
            'bairagi': 'बैरागी',
            'rajankar': 'राजनकर',
            'nikam': 'निकम',
            'thorat': 'थोरात',
            'rathod': 'राठोड',
            'sawant': 'सावंत',
            'salunkhe': 'सालुंखे',
            'deshpande': 'देशपांडे',
            'joshi': 'जोशी',
            'more': 'मोरे',
        }
        
        logger.info(f"   📚 Cached {len(self.translation_cache)} translations")
        logger.info(f"   📖 {len(self.devanagari_map)} static Devanagari mappings")
        logger.info(f"   🧠 {len(self.learned_devanagari)} learned Devanagari mappings (dynamic)")
    
    def _save_cache(self):
        """Save translation cache to file"""
        import json
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.translation_cache, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Could not save translation cache: {e}")
    
    def _save_learned(self):
        """Save learned Devanagari mappings to file"""
        import json
        try:
            with open(self.learned_file, 'w', encoding='utf-8') as f:
                json.dump(self.learned_devanagari, f, indent=2, ensure_ascii=False)
            logger.debug(f"💾 Saved {len(self.learned_devanagari)} learned mappings")
        except Exception as e:
            logger.error(f"Could not save learned mappings: {e}")
    
    def translate_to_devanagari(self, name: str) -> Tuple[str, str, float]:
        """
        Translate name to Marathi Devanagari
        
        Priority order (highest to lowest):
        1. Learned mappings (from user feedback) - 100% confidence
        2. Static mappings (pre-configured) - 100% confidence
        3. Translation cache (API results) - 90% confidence
        4. Online API translation - 80% confidence
        
        Args:
            name: English name
            
        Returns:
            Tuple of (devanagari_name, method, confidence)
        """
        if not name or not name.strip():
            return name, "no_translation", 0.0
        
        name_lower = name.lower().strip()
        
        # 1. Check learned mappings first (user feedback has highest priority)
        if name_lower in self.learned_devanagari:
            devanagari = self.learned_devanagari[name_lower]
            logger.debug(f"🧠 Learned mapping: '{name}' → '{devanagari}'")
            return devanagari, "learned", 1.0
        
        # 2. Check static map (pre-configured common names)
        if name_lower in self.devanagari_map:
            devanagari = self.devanagari_map[name_lower]
            logger.debug(f"📖 Static mapping: '{name}' → '{devanagari}'")
            return devanagari, "static_map", 1.0
        
        # 3. Check cache (previous API translations)
        if name_lower in self.translation_cache:
            devanagari = self.translation_cache[name_lower]
            logger.debug(f"💾 Cached: '{name}' → '{devanagari}'")
            return devanagari, "cached", 0.9
        
        # Try online translation
        if self.translator:
            try:
                if self.translator_type == "googletrans":
                    result = self.translator.translate(name, src='en', dest='mr')
                    devanagari = result.text
                    
                elif self.translator_type == "deep_translator":
                    devanagari = self.translator.translate(name)
                
                else:
                    devanagari = name  # Fallback
                
                # Save to cache
                self.translation_cache[name_lower] = devanagari
                self._save_cache()
                
                logger.info(f"🌐 Translated: '{name}' → '{devanagari}' (Marathi)")
                return devanagari, "api_translation", 0.8
                
            except Exception as e:
                logger.warning(f"Translation failed for '{name}': {e}")
        
        # Fallback: return original
        logger.debug(f"⏸️ No translation: '{name}' (using original)")
        return name, "no_translation", 0.0
    
    def learn_devanagari_mapping(self, english_name: str, devanagari_name: str) -> bool:
        """
        Learn a new Devanagari mapping from user feedback (DYNAMIC LEARNING)
        
        This allows the system to automatically learn new name translations without code changes.
        
        Args:
            english_name: English name (e.g., "Gholap")
            devanagari_name: Correct Devanagari translation (e.g., "घोळप")
            
        Returns:
            True if learned successfully, False otherwise
        """
        if not english_name or not devanagari_name:
            logger.warning("Cannot learn empty mapping")
            return False
        
        english_lower = english_name.lower().strip()
        devanagari_clean = devanagari_name.strip()
        
        # Check if it's actually Devanagari (contains Devanagari characters)
        is_devanagari = any('\u0900' <= char <= '\u097F' for char in devanagari_clean)
        
        if not is_devanagari:
            logger.warning(f"'{devanagari_name}' doesn't appear to be Devanagari script")
            # Allow anyway - might be phonetic correction
        
        # Save to learned mappings
        self.learned_devanagari[english_lower] = devanagari_clean
        self._save_learned()
        
        logger.info(f"🧠 LEARNED NEW MAPPING: '{english_name}' → '{devanagari_clean}' (dynamic)")
        logger.info(f"   Total learned mappings: {len(self.learned_devanagari)}")
        
        return True
    
    def translate_full_name(self, full_name: str, use_devanagari: bool = True) -> Tuple[str, Dict]:
        """
        Translate full name (first name + surname) to Devanagari
        
        Args:
            full_name: Full name (e.g., "Shubham Kambale")
            use_devanagari: Whether to use Devanagari or phonetic
            
        Returns:
            Tuple of (translated_name, metadata)
        """
        if not use_devanagari:
            return full_name, {"method": "disabled", "confidence": 0.0}
        
        words = full_name.strip().split()
        
        if len(words) == 0:
            return full_name, {"method": "empty", "confidence": 0.0}
        
        # Translate each word
        translated_words = []
        methods = []
        confidences = []
        
        for word in words:
            devanagari, method, confidence = self.translate_to_devanagari(word)
            translated_words.append(devanagari)
            methods.append(method)
            confidences.append(confidence)
        
        # Join translated words
        translated_name = " ".join(translated_words)
        
        # Calculate average confidence
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        
        metadata = {
            "original": full_name,
            "devanagari": translated_name,
            "methods": methods,
            "confidence": avg_confidence,
            "word_count": len(words)
        }
        
        if translated_name != full_name:
            logger.info(f"📝 Full name: '{full_name}' → '{translated_name}' (Devanagari)")
        
        return translated_name, metadata


# Global instance
_marathi_translator = None

def get_marathi_translator() -> MarathiNameTranslator:
    """Get global Marathi translator instance"""
    global _marathi_translator
    if _marathi_translator is None:
        _marathi_translator = MarathiNameTranslator()
    return _marathi_translator

def translate_name_to_marathi(name: str) -> str:
    """
    Convenience function to translate name to Marathi Devanagari
    
    Args:
        name: English name
        
    Returns:
        Marathi Devanagari name
    """
    translator = get_marathi_translator()
    devanagari, metadata = translator.translate_full_name(name)
    
    # Log if low confidence
    if metadata['confidence'] < 0.5:
        logger.warning(f"⚠️ Low confidence Devanagari: '{name}' → '{devanagari}' ({metadata['confidence']:.0%})")
    
    return devanagari

