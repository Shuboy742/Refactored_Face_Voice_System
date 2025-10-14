"""
Dynamic Pronunciation Engine
Automatically converts Indian/Marathi names to phonetic pronunciations
Uses linguistic rules instead of static dictionaries for scalability
"""

import re
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class NameAnalysis:
    """Analysis of a name's phonetic characteristics"""
    original_name: str
    phonetic_name: str
    language_pattern: str
    confidence: float
    applied_rules: List[str]


class DynamicPronunciationEngine:
    """
    Dynamic phonetic conversion engine for Indian/Marathi names
    Uses linguistic rules instead of static dictionaries
    """
    
    def __init__(self):
        """Initialize the dynamic pronunciation engine"""
        self.logger = logging.getLogger(__name__)
        
        # Marathi/Hindi phonetic rules
        self.marathi_patterns = {
            # Common endings that need phonetic adjustment
            'le_endings': {
                'pattern': r'(.+)le$',
                'replacement': r'\1lay',
                'examples': ['Kamble → Kamblay', 'Bhosale → Bhosalay'],
                'confidence': 0.9
            },
            'kar_endings': {
                'pattern': r'(.+)kar$',
                'replacement': r'\1-kar',
                'examples': ['Amrutkar → Amrut-kar', 'Rajankar → Rajan-kar'],
                'confidence': 0.85
            },
            'av_endings': {
                'pattern': r'(.+)av$',
                'replacement': r'\1aav',
                'examples': ['Jadhav → Jadhaav', 'Chavan → Chavaav'],
                'confidence': 0.8
            },
            'de_endings': {
                'pattern': r'(.+)de$',
                'replacement': r'\1-day',
                'examples': ['Shinde → Shin-day', 'Deshpande → Deshpan-day'],
                'confidence': 0.8
            },
            'il_endings': {
                'pattern': r'(.+)il$',
                'replacement': r'\1eel',
                'examples': ['Patil → Pateel', 'Khandagale → Khandagalay'],
                'confidence': 0.75
            },
            'an_endings': {
                'pattern': r'(.+)an$',
                'replacement': r'\1aan',
                'examples': ['Raman → Ramaan', 'Gagan → Gagaan'],
                'confidence': 0.7
            }
        }
        
        # Vowel pronunciation adjustments for Indian names
        self.vowel_adjustments = {
            # Common vowel mispronunciations in TTS
            'a_elongation': {
                'pattern': r'([bcdfghjklmnpqrstvwxyz])a([bcdfghjklmnpqrstvwxyz])',
                'replacement': r'\1aa\2',
                'confidence': 0.6,
                'examples': ['Prabhu → Praabhu', 'Kiran → Keeraan']
            },
            'u_sounds': {
                'pattern': r'(.+)u([bcdfghjklmnpqrstvwxyz])',
                'replacement': r'\1oo\2',
                'confidence': 0.7,
                'examples': ['Kunal → Koomal', 'Suresh → Sooresh']
            },
            'i_sounds': {
                'pattern': r'(.+)i([bcdfghjklmnpqrstvwxyz])',
                'replacement': r'\1ee\2',
                'confidence': 0.6,
                'examples': ['Nitin → Weetin', 'Kiran → Keeraan']
            }
        }
        
        # Common Indian first name patterns
        self.first_name_patterns = {
            'bh_sounds': {
                'pattern': r'^(.*)bh(.*)$',
                'replacement': r'\1bh\2',
                'confidence': 0.8,
                'note': 'Keep bh sounds as is'
            },
            'sh_sounds': {
                'pattern': r'^(.*)sh(.*)$',
                'replacement': r'\1sh\2',
                'confidence': 0.8,
                'note': 'Keep sh sounds as is'
            }
        }
        
        # Syllable stress patterns for Indian names
        self.stress_patterns = {
            'two_syllable': {
                'pattern': r'^([bcdfghjklmnpqrstvwxyz]*[aeiou]+)([bcdfghjklmnpqrstvwxyz]*[aeiou]+[bcdfghjklmnpqrstvwxyz]*)$',
                'add_hyphen': True,
                'confidence': 0.7
            },
            'three_syllable': {
                'pattern': r'^([bcdfghjklmnpqrstvwxyz]*[aeiou]+)([bcdfghjklmnpqrstvwxyz]*[aeiou]+)([bcdfghjklmnpqrstvwxyz]*[aeiou]+[bcdfghjklmnpqrstvwxyz]*)$',
                'add_hyphen': True,
                'confidence': 0.8
            }
        }
        
        # Known problematic TTS patterns to fix
        self.tts_fixes = {
            'double_vowels': {
                'pattern': r'([aeiou])\1{2,}',  # aaa, iii, ooo, etc.
                'replacement': r'\1\1',  # Reduce to double vowel
                'confidence': 0.9
            },
            'consonant_clusters': {
                'pattern': r'([bcdfghjklmnpqrstvwxyz]){3,}',  # bbb, kkk, etc.
                'replacement': r'\1',  # Reduce to single consonant
                'confidence': 0.9
            },
            'silent_letters': {
                'pattern': r'([bcdfghjklmnpqrstvwxyz])h([bcdfghjklmnpqrstvwxyz])',
                'replacement': r'\1\2',  # Remove h in consonant clusters
                'confidence': 0.6,
                'exceptions': ['bh', 'ch', 'dh', 'gh', 'kh', 'ph', 'sh', 'th']
            }
        }
        
        logger.info("✅ Dynamic Pronunciation Engine initialized")
        logger.info(f"   📝 {len(self.marathi_patterns)} Marathi patterns")
        logger.info(f"   🔤 {len(self.vowel_adjustments)} vowel adjustments")
        logger.info(f"   🎯 {len(self.tts_fixes)} TTS fixes")
    
    def analyze_name(self, name: str) -> NameAnalysis:
        """
        Analyze a name and determine phonetic conversion approach
        
        Args:
            name: Original name to analyze
            
        Returns:
            NameAnalysis object with conversion details
        """
        name_clean = name.strip()
        phonetic_name = name_clean
        applied_rules = []
        total_confidence = 0.0
        rule_count = 0
        language_pattern = "unknown"
        
        logger.debug(f"🔍 Analyzing name: '{name_clean}'")
        
        # Step 1: Apply Marathi surname patterns
        for rule_name, rule_data in self.marathi_patterns.items():
            if re.search(rule_data['pattern'], name_clean.lower()):
                old_phonetic = phonetic_name
                phonetic_name = re.sub(rule_data['pattern'], rule_data['replacement'], phonetic_name, flags=re.IGNORECASE)
                if old_phonetic != phonetic_name:
                    applied_rules.append(f"marathi_{rule_name}")
                    total_confidence += rule_data['confidence']
                    rule_count += 1
                    language_pattern = "marathi"
                    logger.debug(f"   Applied {rule_name}: '{old_phonetic}' → '{phonetic_name}'")
                break  # Apply only one surname pattern
        
        # Step 2: Apply vowel adjustments (more conservative)
        for rule_name, rule_data in self.vowel_adjustments.items():
            # Only apply vowel adjustments if we haven't identified it as Marathi with high confidence
            if language_pattern == "unknown" or total_confidence / max(rule_count, 1) < 0.8:
                if re.search(rule_data['pattern'], phonetic_name.lower()):
                    old_phonetic = phonetic_name
                    phonetic_name = re.sub(rule_data['pattern'], rule_data['replacement'], phonetic_name, flags=re.IGNORECASE)
                    if old_phonetic != phonetic_name:
                        applied_rules.append(f"vowel_{rule_name}")
                        total_confidence += rule_data['confidence'] * 0.5  # Lower weight for vowel rules
                        rule_count += 1
                        logger.debug(f"   Applied {rule_name}: '{old_phonetic}' → '{phonetic_name}'")
                        # Only apply one vowel rule to avoid over-processing
                        break
        
        # Step 3: Apply TTS-specific fixes
        for rule_name, rule_data in self.tts_fixes.items():
            if re.search(rule_data['pattern'], phonetic_name):
                old_phonetic = phonetic_name
                # Special handling for silent letters with exceptions
                if rule_name == 'silent_letters':
                    # Don't remove h from bh, ch, dh, gh, kh, ph, sh, th
                    exceptions = rule_data.get('exceptions', [])
                    temp_name = phonetic_name
                    for exc in exceptions:
                        temp_name = temp_name.replace(exc, f"__{exc}__")  # Temporary placeholder
                    temp_name = re.sub(rule_data['pattern'], rule_data['replacement'], temp_name)
                    phonetic_name = temp_name.replace("__", "")  # Restore exceptions
                else:
                    phonetic_name = re.sub(rule_data['pattern'], rule_data['replacement'], phonetic_name)
                
                if old_phonetic != phonetic_name:
                    applied_rules.append(f"tts_{rule_name}")
                    total_confidence += rule_data['confidence'] * 0.3  # Lower weight for TTS fixes
                    rule_count += 1
                    logger.debug(f"   Applied {rule_name}: '{old_phonetic}' → '{phonetic_name}'")
        
        # Step 4: Add syllable breaks for complex names (3+ syllables)
        syllable_count = len(re.findall(r'[aeiou]', phonetic_name.lower()))
        if syllable_count >= 3 and '-' not in phonetic_name:
            # Add hyphens for better TTS pronunciation
            if len(phonetic_name) > 8:  # Only for longer names
                # Simple syllable breaking (after vowel+consonant patterns)
                syllable_broken = re.sub(r'([aeiou])([bcdfghjklmnpqrstvwxyz][aeiou])', r'\1-\2', phonetic_name)
                if syllable_broken != phonetic_name:
                    phonetic_name = syllable_broken
                    applied_rules.append("syllable_break")
                    total_confidence += 0.6
                    rule_count += 1
                    logger.debug(f"   Added syllable breaks: '{name_clean}' → '{phonetic_name}'")
        
        # Calculate final confidence
        final_confidence = (total_confidence / max(rule_count, 1)) if rule_count > 0 else 0.0
        
        # If no changes made, assign low confidence
        if phonetic_name == name_clean:
            final_confidence = 0.1
            applied_rules.append("no_changes")
        
        analysis = NameAnalysis(
            original_name=name_clean,
            phonetic_name=phonetic_name,
            language_pattern=language_pattern,
            confidence=final_confidence,
            applied_rules=applied_rules
        )
        
        logger.debug(f"📊 Analysis complete: '{name_clean}' → '{phonetic_name}' (confidence: {final_confidence:.2f})")
        
        return analysis
    
    def get_phonetic_pronunciation(self, name: str, min_confidence: float = 0.3) -> Tuple[str, float]:
        """
        Get phonetic pronunciation for a name with confidence score
        
        Args:
            name: Original name
            min_confidence: Minimum confidence to apply changes
            
        Returns:
            Tuple of (phonetic_name, confidence)
        """
        analysis = self.analyze_name(name)
        
        # Only apply changes if confidence is above threshold
        if analysis.confidence >= min_confidence:
            logger.info(f"📢 Dynamic phonetic: '{name}' → '{analysis.phonetic_name}' (confidence: {analysis.confidence:.2f})")
            logger.debug(f"   Applied rules: {', '.join(analysis.applied_rules)}")
            return analysis.phonetic_name, analysis.confidence
        else:
            logger.debug(f"📢 Low confidence ({analysis.confidence:.2f}), keeping original: '{name}'")
            return name, 0.0
    
    def batch_convert_names(self, names: List[str], min_confidence: float = 0.3) -> Dict[str, Dict]:
        """
        Convert multiple names and return analysis
        
        Args:
            names: List of names to convert
            min_confidence: Minimum confidence for conversion
            
        Returns:
            Dictionary with conversion results
        """
        results = {}
        
        for name in names:
            analysis = self.analyze_name(name)
            
            results[name] = {
                'phonetic': analysis.phonetic_name if analysis.confidence >= min_confidence else name,
                'confidence': analysis.confidence,
                'language_pattern': analysis.language_pattern,
                'applied_rules': analysis.applied_rules,
                'changed': analysis.phonetic_name != name and analysis.confidence >= min_confidence
            }
        
        return results
    
    def learn_from_correction(self, original: str, correct_pronunciation: str):
        """
        Learn from pronunciation corrections (future enhancement)
        
        Args:
            original: Original name
            correct_pronunciation: Corrected pronunciation
        """
        # TODO: Implement learning system that improves rules based on corrections
        logger.info(f"📚 Learning opportunity: '{original}' should be '{correct_pronunciation}'")
        # This could update rule weights or add new patterns
    
    def get_pronunciation_explanation(self, name: str) -> str:
        """
        Get explanation of why a name was converted
        
        Args:
            name: Name to explain
            
        Returns:
            Human-readable explanation
        """
        analysis = self.analyze_name(name)
        
        if analysis.confidence < 0.3:
            return f"Name '{name}' kept as original (low confidence conversion)"
        
        explanation = f"Name '{analysis.original_name}' converted to '{analysis.phonetic_name}'"
        explanation += f" (confidence: {analysis.confidence:.0%})"
        
        if analysis.applied_rules:
            rule_explanations = {
                'marathi_le_endings': "Marathi -le ending converted to -lay sound",
                'marathi_kar_endings': "Added hyphen before -kar for clarity",
                'marathi_av_endings': "Extended -av to -aav for proper pronunciation",
                'marathi_de_endings': "Converted -de to -day sound",
                'vowel_a_elongation': "Extended 'a' sounds for Indian pronunciation",
                'syllable_break': "Added hyphens for clearer syllable pronunciation",
                'tts_double_vowels': "Fixed excessive vowel repetition",
                'tts_consonant_clusters': "Simplified consonant clusters"
            }
            
            rules_applied = [rule_explanations.get(rule, rule) for rule in analysis.applied_rules]
            explanation += f"\nRules applied: {', '.join(rules_applied)}"
        
        return explanation


class HybridPronunciationSystem:
    """
    Combines static dictionary (verified names) with dynamic engine (new names)
    """
    
    def __init__(self):
        """Initialize hybrid pronunciation system"""
        self.dynamic_engine = DynamicPronunciationEngine()
        
        # Import existing static mappings
        try:
            from .pronunciation_mapper import PronunciationMapper
            self.static_mapper = PronunciationMapper()
            self.has_static = True
            logger.info("✅ Hybrid Pronunciation System initialized")
            logger.info("   📚 Static dictionary: Available (verified pronunciations)")
            logger.info("   🤖 Dynamic engine: Available (rule-based conversions)")
        except ImportError:
            self.static_mapper = None
            self.has_static = False
            logger.info("✅ Dynamic-only Pronunciation System initialized")
            logger.info("   🤖 Dynamic engine: Available (rule-based conversions)")
    
    def get_pronunciation(self, name: str) -> Tuple[str, str, float]:
        """
        Get pronunciation using hybrid approach: static first, then dynamic
        
        Args:
            name: Original name
            
        Returns:
            Tuple of (phonetic_name, method_used, confidence)
        """
        # Method 1: Try static dictionary first (verified pronunciations)
        if self.has_static:
            static_result = self.static_mapper.get_tts_pronunciation(name)
            if static_result != name:
                logger.info(f"📚 Static dictionary: '{name}' → '{static_result}' (verified)")
                return static_result, "static_verified", 1.0
        
        # Method 2: Use dynamic engine for unknown names
        phonetic_name, confidence = self.dynamic_engine.get_phonetic_pronunciation(name, min_confidence=0.3)
        
        if confidence > 0:
            return phonetic_name, "dynamic_rules", confidence
        else:
            logger.debug(f"📢 No conversion applied: '{name}' (keeping original)")
            return name, "no_change", 0.0
    
    def get_detailed_analysis(self, name: str) -> Dict:
        """Get detailed analysis of pronunciation conversion"""
        phonetic, method, confidence = self.get_pronunciation(name)
        
        result = {
            'original': name,
            'phonetic': phonetic,
            'method': method,
            'confidence': confidence,
            'changed': phonetic != name
        }
        
        if method == "dynamic_rules":
            analysis = self.dynamic_engine.analyze_name(name)
            result['language_pattern'] = analysis.language_pattern
            result['applied_rules'] = analysis.applied_rules
            result['explanation'] = self.dynamic_engine.get_pronunciation_explanation(name)
        
        return result


# Global hybrid system instance
_hybrid_pronunciation_system = None

def get_hybrid_pronunciation_system() -> HybridPronunciationSystem:
    """Get global hybrid pronunciation system instance"""
    global _hybrid_pronunciation_system
    if _hybrid_pronunciation_system is None:
        _hybrid_pronunciation_system = HybridPronunciationSystem()
    return _hybrid_pronunciation_system

def get_dynamic_pronunciation(name: str) -> str:
    """
    Convenience function to get phonetic pronunciation
    
    Args:
        name: Original name
        
    Returns:
        Phonetic pronunciation
    """
    system = get_hybrid_pronunciation_system()
    phonetic, method, confidence = system.get_pronunciation(name)
    return phonetic
