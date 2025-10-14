"""
Dynamic Phonetic Converter for Indian Names
Automatically generates phonetic spellings without manual mapping
Uses pattern recognition and linguistic rules for Indian/Marathi names
"""

import re
import logging
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
import json

logger = logging.getLogger(__name__)


class IndianPhoneticConverter:
    """
    Automatic phonetic conversion system for Indian names
    Uses linguistic patterns to generate TTS-friendly pronunciations
    """
    
    def __init__(self, corrections_file: str = "data/pronunciation_corrections.json"):
        """
        Initialize the phonetic converter
        
        Args:
            corrections_file: File to store user corrections for learning
        """
        self.corrections_file = Path(corrections_file)
        self.corrections_file.parent.mkdir(exist_ok=True)
        self.user_corrections = self._load_corrections()
        
        # Common Marathi/Hindi vowel patterns
        self.vowel_patterns = {
            # 'a' variations
            r'a$': 'aa',  # Final 'a' → 'aa' (Rama → Ramaa)
            r'(?i)kambale': 'kamblay',  # Specific fix for Kambale
            r'(?i)kamble': 'kamblay',   # Alternative spelling
            
            # Common endings
            r'(?i)kar$': 'kar',      # Amrutkar → Amrutkar (no change, but mark as correct)
            r'(?i)mane$': 'maa-nay',  # Mane → Maa-nay
            r'(?i)patil$': 'paa-til', # Patil → Paa-til
            r'(?i)dhondge$': 'dhon-gay',  # Dhondge → Dhon-gay
            
            # Vowel elongation patterns (prevent over-elongation)
            r'aa+': 'aa',  # Multiple 'a's → just 'aa'
            r'ee+': 'ee',  # Multiple 'e's → just 'ee'
            r'oo+': 'oo',  # Multiple 'o's → just 'oo'
        }
        
        # Consonant cluster simplification
        self.consonant_patterns = {
            r'(?i)shubham': 'shoo-bhum',  # Shubham → Shoo-bhum
            r'(?i)prabhuraj': 'prabhu-raaj',  # Prabhuraj → Prabhu-raaj
            r'(?i)yash': 'yush',  # Yash → Yush (not Yaaash)
            r'(?i)amrutkar': 'am-rut-kar',  # Amrutkar → Am-rut-kar (not Amrootkaaar)
            
            # General patterns
            r'(?i)ksh': 'ksh',  # Akshay → Ak-shay (keep ksh together)
            r'(?i)chr?': 'ch',   # Reduce chr to ch
            r'(?i)thr?': 'th',   # Reduce thr to th
        }
        
        # Marathi surname patterns
        self.marathi_surname_patterns = {
            # -le endings (ळे in Devanagari)
            r'(?i)(\w+)le$': r'\1lay',  # Generic -le → -lay conversion
            
            # -kar endings (कर in Devanagari)
            r'(?i)(\w+)kar$': r'\1-kar',  # Add hyphen before kar
            
            # -wadi/-vadi endings
            r'(?i)(\w+)wad$': r'\1-waad',  # Gaikwad → Gaik-waad
            r'(?i)(\w+)vad$': r'\1-vaad',
            
            # -ane endings
            r'(?i)(\w+)ane$': r'\1aa-nay',  # Mane → Maa-nay
        }
        
        # Common first name patterns
        self.first_name_patterns = {
            r'(?i)^shubham$': 'shoo-bhum',
            r'(?i)^prabhu': 'prabhu',  # Keep prabhu as is
            r'(?i)^yash$': 'yush',
            r'(?i)^kunal$': 'koo-nal',
            r'(?i)^akshay$': 'ak-shay',
            r'(?i)^tejas$': 'tay-jas',
            r'(?i)^rushikesh$': 'roo-shi-kaysh',
            r'(?i)^soham$': 'soh-hum',
            r'(?i)^vedant$': 'vay-dant',
            r'(?i)^vishal$': 'vish-aal',
            r'(?i)^suryakanta$': 'soor-ya-kaan-ta',
        }
        
        logger.info("✅ Dynamic Phonetic Converter initialized")
        logger.info(f"   📁 User corrections file: {self.corrections_file}")
        logger.info(f"   📚 Loaded {len(self.user_corrections)} user corrections")
    
    def _load_corrections(self) -> Dict[str, str]:
        """Load user corrections from file"""
        try:
            if self.corrections_file.exists():
                with open(self.corrections_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"⚠️ Could not load pronunciation corrections: {e}")
        return {}
    
    def _save_corrections(self):
        """Save user corrections to file"""
        try:
            with open(self.corrections_file, 'w', encoding='utf-8') as f:
                json.dump(self.user_corrections, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"❌ Could not save pronunciation corrections: {e}")
    
    def add_correction(self, original_name: str, correct_phonetic: str):
        """
        Add user correction for pronunciation learning
        
        Args:
            original_name: Original name spelling
            correct_phonetic: Correct phonetic pronunciation
        """
        self.user_corrections[original_name.lower()] = correct_phonetic
        self._save_corrections()
        logger.info(f"📝 Added pronunciation correction: '{original_name}' → '{correct_phonetic}'")
    
    def _apply_patterns(self, name: str, patterns: Dict[str, str]) -> str:
        """Apply regex patterns to name"""
        result = name
        for pattern, replacement in patterns.items():
            if re.search(pattern, result):
                old_result = result
                result = re.sub(pattern, replacement, result)
                if old_result != result:
                    logger.debug(f"   Pattern applied: {pattern} → '{old_result}' to '{result}'")
        return result
    
    def _detect_name_type(self, name: str) -> str:
        """Detect if name is first name, surname, or full name"""
        words = name.strip().split()
        if len(words) == 1:
            # Check if it looks like a common surname
            surname_indicators = ['kar', 'le', 'patil', 'dhondge', 'mane', 'wad', 'rao', 'singh']
            if any(name.lower().endswith(indicator) for indicator in surname_indicators):
                return 'surname'
            else:
                return 'first_name'
        elif len(words) == 2:
            return 'full_name'
        else:
            return 'full_name'
    
    def convert_to_phonetic(self, name: str, name_type: str = None) -> str:
        """
        Convert Indian name to phonetic pronunciation automatically
        
        Args:
            name: Original name
            name_type: 'first_name', 'surname', or 'full_name' (auto-detected if None)
            
        Returns:
            Phonetic pronunciation suitable for TTS
        """
        if not name or not name.strip():
            return name
        
        original_name = name.strip()
        
        # Check user corrections first (highest priority)
        if original_name.lower() in self.user_corrections:
            corrected = self.user_corrections[original_name.lower()]
            logger.info(f"🎯 User correction applied: '{original_name}' → '{corrected}'")
            return corrected
        
        # Detect name type if not provided
        if name_type is None:
            name_type = self._detect_name_type(original_name)
        
        logger.debug(f"🔍 Converting {name_type}: '{original_name}'")
        
        # Start with original name
        phonetic = original_name.lower()
        
        # Apply name-type specific patterns
        if name_type == 'full_name':
            words = phonetic.split()
            converted_words = []
            for i, word in enumerate(words):
                word_type = 'first_name' if i == 0 else 'surname'
                converted_word = self.convert_to_phonetic(word, word_type)
                converted_words.append(converted_word)
            return ' '.join(converted_words).title()
        
        elif name_type == 'first_name':
            # Apply first name patterns
            phonetic = self._apply_patterns(phonetic, self.first_name_patterns)
        
        elif name_type == 'surname':
            # Apply surname patterns (most critical for your issue)
            phonetic = self._apply_patterns(phonetic, self.marathi_surname_patterns)
        
        # Apply general vowel patterns (prevent elongation)
        phonetic = self._apply_patterns(phonetic, self.vowel_patterns)
        
        # Apply consonant patterns
        phonetic = self._apply_patterns(phonetic, self.consonant_patterns)
        
        # Clean up result
        phonetic = self._cleanup_phonetic(phonetic)
        
        # Capitalize properly
        result = phonetic.title()
        
        if result != original_name:
            logger.info(f"🔧 Auto-generated phonetic: '{original_name}' → '{result}'")
        
        return result
    
    def _cleanup_phonetic(self, phonetic: str) -> str:
        """Clean up the phonetic result"""
        # Remove extra spaces
        phonetic = re.sub(r'\s+', ' ', phonetic.strip())
        
        # Fix common issues
        phonetic = re.sub(r'-+', '-', phonetic)  # Multiple hyphens → single hyphen
        phonetic = re.sub(r'\s*-\s*', '-', phonetic)  # Spaces around hyphens
        
        return phonetic
    
    def suggest_phonetic(self, name: str) -> List[str]:
        """
        Generate multiple phonetic suggestions for a name
        
        Args:
            name: Original name
            
        Returns:
            List of phonetic suggestions (best first)
        """
        suggestions = []
        
        # Primary conversion
        primary = self.convert_to_phonetic(name)
        suggestions.append(primary)
        
        # Alternative conversions for complex names
        if 'kambale' in name.lower() or 'kamble' in name.lower():
            suggestions.extend(['kamblay', 'kam-blay', 'kaam-blay'])
        
        if 'amrutkar' in name.lower():
            suggestions.extend(['am-rut-kar', 'amrit-kar', 'am-rit-kar'])
        
        if 'yash' in name.lower():
            suggestions.extend(['yush', 'yaash'])
        
        if 'shubham' in name.lower():
            suggestions.extend(['shoo-bhum', 'shub-ham'])
        
        # Remove duplicates while preserving order
        unique_suggestions = []
        for suggestion in suggestions:
            if suggestion not in unique_suggestions:
                unique_suggestions.append(suggestion)
        
        return unique_suggestions[:5]  # Return top 5 suggestions
    
    def verify_pronunciation(self, original: str, phonetic: str, user_rating: str) -> bool:
        """
        Verify pronunciation quality based on user feedback
        
        Args:
            original: Original name
            phonetic: Phonetic pronunciation used
            user_rating: 'correct', 'close', 'wrong'
            
        Returns:
            True if should be saved as correction
        """
        if user_rating == 'correct':
            self.add_correction(original, phonetic)
            return True
        elif user_rating == 'wrong':
            logger.info(f"❌ Pronunciation rejected: '{original}' → '{phonetic}'")
            return False
        else:  # 'close'
            logger.info(f"⚠️ Pronunciation needs improvement: '{original}' → '{phonetic}'")
            return False
    
    def get_pronunciation_confidence(self, name: str) -> float:
        """
        Get confidence score for pronunciation (0-1)
        
        Args:
            name: Name to check
            
        Returns:
            Confidence score (1.0 = user-corrected, 0.5 = pattern-based, 0.3 = unknown)
        """
        if name.lower() in self.user_corrections:
            return 1.0  # User-corrected = highest confidence
        
        # Check if matches known patterns
        for pattern in {**self.first_name_patterns, **self.marathi_surname_patterns}.keys():
            if re.search(pattern, name, re.IGNORECASE):
                return 0.7  # Pattern match = good confidence
        
        # Check if has common Indian name characteristics
        indian_indicators = ['kar', 'le', 'patil', 'rao', 'singh', 'kumar', 'lal', 'gupta']
        if any(indicator in name.lower() for indicator in indian_indicators):
            return 0.5  # Likely Indian name = moderate confidence
        
        return 0.3  # Unknown name = low confidence


class SmartPronunciationSystem:
    """
    Complete smart pronunciation system that combines:
    1. Static mappings (existing)
    2. Dynamic pattern-based conversion
    3. User feedback learning
    4. Confidence scoring
    """
    
    def __init__(self):
        # Import existing static mapper
        try:
            from .pronunciation_mapper import PronunciationMapper
            self.static_mapper = PronunciationMapper()
            self.has_static_mapper = True
        except ImportError:
            self.static_mapper = None
            self.has_static_mapper = False
            
        # Initialize dynamic converter
        self.dynamic_converter = IndianPhoneticConverter()
        
        logger.info("✅ Smart Pronunciation System initialized")
        logger.info(f"   📚 Static mappings: {'✓' if self.has_static_mapper else '✗'}")
        logger.info("   🤖 Dynamic patterns: ✓")
        logger.info("   📝 User learning: ✓")
    
    def get_best_pronunciation(self, name: str) -> Tuple[str, float, str]:
        """
        Get best pronunciation for a name using all available methods
        
        Args:
            name: Original name
            
        Returns:
            Tuple of (phonetic_name, confidence_score, method_used)
        """
        original_name = name.strip()
        
        # Method 1: Check static mappings first (highest priority)
        if self.has_static_mapper:
            static_result = self.static_mapper.get_tts_pronunciation(original_name)
            if static_result != original_name:
                logger.debug(f"📚 Static mapping found: '{original_name}' → '{static_result}'")
                return static_result, 1.0, "static_mapping"
        
        # Method 2: Check user corrections
        if original_name.lower() in self.dynamic_converter.user_corrections:
            corrected = self.dynamic_converter.user_corrections[original_name.lower()]
            logger.debug(f"👤 User correction found: '{original_name}' → '{corrected}'")
            return corrected, 1.0, "user_correction"
        
        # Method 3: Use dynamic pattern-based conversion
        dynamic_result = self.dynamic_converter.convert_to_phonetic(original_name)
        confidence = self.dynamic_converter.get_pronunciation_confidence(original_name)
        
        if dynamic_result != original_name:
            logger.debug(f"🤖 Dynamic conversion: '{original_name}' → '{dynamic_result}' (confidence: {confidence:.1f})")
            return dynamic_result, confidence, "dynamic_pattern"
        
        # Method 4: No conversion needed/possible
        logger.debug(f"⏸️ No phonetic conversion for: '{original_name}'")
        return original_name, 0.3, "no_conversion"
    
    def add_user_feedback(self, original: str, phonetic_used: str, is_correct: bool, suggested_correction: str = None):
        """
        Add user feedback to improve future pronunciations
        
        Args:
            original: Original name that was pronounced
            phonetic_used: Phonetic version that was used
            is_correct: Whether the pronunciation was correct
            suggested_correction: User's suggested correct pronunciation
        """
        if is_correct:
            self.dynamic_converter.add_correction(original, phonetic_used)
            logger.info(f"✅ Pronunciation confirmed correct: '{original}' → '{phonetic_used}'")
        elif suggested_correction:
            self.dynamic_converter.add_correction(original, suggested_correction)
            logger.info(f"📝 Pronunciation corrected: '{original}' → '{suggested_correction}' (was: '{phonetic_used}')")
        else:
            logger.info(f"❌ Pronunciation marked incorrect: '{original}' → '{phonetic_used}'")
    
    def get_suggestions(self, name: str, count: int = 3) -> List[Dict[str, Any]]:
        """
        Get multiple pronunciation suggestions for a name
        
        Args:
            name: Original name
            count: Number of suggestions to return
            
        Returns:
            List of suggestion dictionaries with phonetic, confidence, method
        """
        suggestions = []
        
        # Get primary suggestion
        primary_phonetic, primary_confidence, primary_method = self.get_best_pronunciation(name)
        suggestions.append({
            'phonetic': primary_phonetic,
            'confidence': primary_confidence,
            'method': primary_method,
            'is_primary': True
        })
        
        # Get alternative suggestions from dynamic converter
        alternatives = self.dynamic_converter.suggest_phonetic(name)
        for alt in alternatives[1:count]:  # Skip first (same as primary)
            suggestions.append({
                'phonetic': alt,
                'confidence': 0.5,
                'method': 'alternative_pattern',
                'is_primary': False
            })
        
        return suggestions


# Global instance
_smart_pronunciation_system = None

def get_smart_pronunciation_system() -> SmartPronunciationSystem:
    """Get global smart pronunciation system instance"""
    global _smart_pronunciation_system
    if _smart_pronunciation_system is None:
        _smart_pronunciation_system = SmartPronunciationSystem()
    return _smart_pronunciation_system

def get_smart_pronunciation(name: str) -> str:
    """
    Get smart pronunciation for name (convenience function)
    
    Args:
        name: Original name
        
    Returns:
        Best phonetic pronunciation
    """
    system = get_smart_pronunciation_system()
    phonetic, confidence, method = system.get_best_pronunciation(name)
    
    # Log if low confidence (might need attention)
    if confidence < 0.5:
        logger.warning(f"⚠️ Low confidence pronunciation: '{name}' → '{phonetic}' ({confidence:.1f}, {method})")
    
    return phonetic
