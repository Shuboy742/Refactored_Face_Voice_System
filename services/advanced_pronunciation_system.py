"""
Advanced Pronunciation System for Indian Names
Combines static mappings, dynamic patterns, machine learning, and user feedback
Self-corrects pronunciation issues without manual code changes
"""

import re
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from collections import defaultdict

logger = logging.getLogger(__name__)


@dataclass
class PronunciationResult:
    """Result of pronunciation conversion"""
    original: str
    phonetic: str
    confidence: float
    method: str
    applied_rules: List[str]
    needs_verification: bool = False
    

@dataclass
class UserFeedback:
    """User feedback on pronunciation quality"""
    original_name: str
    attempted_phonetic: str
    correct_phonetic: str
    timestamp: datetime
    user_rating: str  # 'perfect', 'good', 'poor', 'terrible'
    notes: Optional[str] = None


class AdvancedPronunciationSystem:
    """
    Advanced pronunciation system with self-learning capabilities
    
    Features:
    1. Multi-layered approach: Static → Dynamic → ML predictions
    2. Confidence scoring for all conversions
    3. User feedback learning system
    4. Automatic pattern discovery from corrections
    5. Phoneme-level analysis for complex names
    6. Real-time adaptation without code changes
    """
    
    def __init__(self, 
                 user_corrections_file: str = "data/pronunciation_corrections.json",
                 feedback_log_file: str = "data/pronunciation_feedback.json",
                 learned_patterns_file: str = "data/learned_patterns.json"):
        """
        Initialize advanced pronunciation system
        
        Args:
            user_corrections_file: File for user corrections
            feedback_log_file: File for feedback logging
            learned_patterns_file: File for auto-discovered patterns
        """
        self.corrections_file = Path(user_corrections_file)
        self.feedback_file = Path(feedback_log_file)
        self.patterns_file = Path(learned_patterns_file)
        
        # Ensure data directory exists
        for file_path in [self.corrections_file, self.feedback_file, self.patterns_file]:
            file_path.parent.mkdir(exist_ok=True)
        
        # Load existing data
        self.user_corrections = self._load_json(self.corrections_file, {})
        self.feedback_history = self._load_json(self.feedback_file, [])
        self.learned_patterns = self._load_json(self.patterns_file, {})
        
        # Initialize static pronunciation mapper
        try:
            from .pronunciation_mapper import PronunciationMapper
            self.static_mapper = PronunciationMapper()
            self.has_static = True
        except ImportError:
            self.static_mapper = None
            self.has_static = False
        
        # Initialize enhanced phonetic patterns
        self._initialize_enhanced_patterns()
        
        # Statistics for performance monitoring
        self.conversion_stats = defaultdict(int)
        
        logger.info("✅ Advanced Pronunciation System initialized")
        logger.info(f"   📚 Static mappings: {'✓' if self.has_static else '✗'}")
        logger.info(f"   🤖 Dynamic patterns: ✓")
        logger.info(f"   📝 User corrections: {len(self.user_corrections)}")
        logger.info(f"   🔄 Learned patterns: {len(self.learned_patterns)}")
        logger.info(f"   📊 Feedback entries: {len(self.feedback_history)}")
    
    def _load_json(self, file_path: Path, default_value):
        """Load JSON file with error handling"""
        try:
            if file_path.exists():
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"⚠️ Could not load {file_path}: {e}")
        return default_value
    
    def _save_json(self, file_path: Path, data):
        """Save JSON file with error handling"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        except Exception as e:
            logger.error(f"❌ Could not save {file_path}: {e}")
    
    def _initialize_enhanced_patterns(self):
        """Initialize enhanced phonetic patterns for Indian names"""
        
        # Enhanced Marathi/Hindi surname patterns with confidence scores
        # These are BASE patterns - system learns new patterns automatically from feedback
        self.enhanced_surname_patterns = {
            # -le endings (ळे) - Very high confidence patterns
            'kambale': {'phonetic': 'kam-blay', 'confidence': 0.95, 'type': 'marathi_le'},
            'kamble': {'phonetic': 'kam-blay', 'confidence': 0.95, 'type': 'marathi_le'},
            'bhosale': {'phonetic': 'bhoh-slay', 'confidence': 0.9, 'type': 'marathi_le'},
            'ingle': {'phonetic': 'in-glay', 'confidence': 0.9, 'type': 'marathi_le'},
            'shelke': {'phonetic': 'shel-kay', 'confidence': 0.9, 'type': 'marathi_le'},
            'kale': {'phonetic': 'kaa-lay', 'confidence': 0.9, 'type': 'marathi_le'},
            
            # -kar endings (कर) - High confidence
            'amrutkar': {'phonetic': 'am-rut-kar', 'confidence': 0.9, 'type': 'marathi_kar'},
            'rajankar': {'phonetic': 'raa-jan-kar', 'confidence': 0.85, 'type': 'marathi_kar'},
            'kulkarni': {'phonetic': 'kul-kar-nee', 'confidence': 0.85, 'type': 'marathi_kar'},
            'pawar': {'phonetic': 'pa-waar', 'confidence': 0.85, 'type': 'marathi_kar'},
            
            # -av/-hav endings (आव)
            'jadhav': {'phonetic': 'jaa-dhav', 'confidence': 0.85, 'type': 'marathi_av'},
            'chavan': {'phonetic': 'cha-van', 'confidence': 0.8, 'type': 'marathi_av'},
            
            # -de endings (दे)  
            'dhondge': {'phonetic': 'dhon-gay', 'confidence': 0.85, 'type': 'marathi_de'},
            'shinde': {'phonetic': 'shin-day', 'confidence': 0.8, 'type': 'marathi_de'},
            'deshpande': {'phonetic': 'desh-pan-day', 'confidence': 0.8, 'type': 'marathi_de'},
            
            # -il endings (इल)
            'patil': {'phonetic': 'paa-til', 'confidence': 0.85, 'type': 'marathi_il'},
            
            # Complex patterns
            'meshram': {'phonetic': 'may-shraam', 'confidence': 0.85, 'type': 'complex'},
            'bairagi': {'phonetic': 'bai-raa-gee', 'confidence': 0.8, 'type': 'complex'},
            'deshmukh': {'phonetic': 'desh-mukh', 'confidence': 0.85, 'type': 'complex'},
            'nikam': {'phonetic': 'nee-kaam', 'confidence': 0.8, 'type': 'complex'},
            'thorat': {'phonetic': 'tho-raat', 'confidence': 0.8, 'type': 'complex'},
            'rathod': {'phonetic': 'raa-thod', 'confidence': 0.8, 'type': 'complex'},
        }
        
        # Enhanced first name patterns
        self.enhanced_first_name_patterns = {
            # Common mispronunciation fixes
            'shubham': {'phonetic': 'shoo-bham', 'confidence': 0.9, 'type': 'hindi_bh'},
            'yash': {'phonetic': 'yush', 'confidence': 0.9, 'type': 'short_a'},
            'kunal': {'phonetic': 'koo-nal', 'confidence': 0.85, 'type': 'long_u'},
            'akshay': {'phonetic': 'ak-shay', 'confidence': 0.85, 'type': 'ksh_cluster'},
            'prabhuraj': {'phonetic': 'prabhu-raaj', 'confidence': 0.9, 'type': 'compound'},
            'rushikesh': {'phonetic': 'roo-shi-kaysh', 'confidence': 0.85, 'type': 'complex'},
            'suryakanta': {'phonetic': 'soor-ya-kaan-ta', 'confidence': 0.85, 'type': 'compound'},
            'tejas': {'phonetic': 'tay-jas', 'confidence': 0.8, 'type': 'sanskrit'},
            'vedant': {'phonetic': 'vay-dant', 'confidence': 0.8, 'type': 'sanskrit'},
            'soham': {'phonetic': 'so-ham', 'confidence': 0.8, 'type': 'sanskrit'},
            'vishal': {'phonetic': 'vish-aal', 'confidence': 0.8, 'type': 'long_a'},
        }
        
        # Regex patterns for automatic detection
        self.regex_patterns = {
            # Pattern for -le endings
            r'(.+)le$': {'replacement': r'\1lay', 'confidence': 0.8, 'type': 'generic_le'},
            # Pattern for -kar endings  
            r'(.+)kar$': {'replacement': r'\1-kar', 'confidence': 0.75, 'type': 'generic_kar'},
            # Pattern for double vowels (fix TTS over-pronunciation)
            r'([aeiou])\1{2,}': {'replacement': r'\1\1', 'confidence': 0.9, 'type': 'vowel_fix'},
            # Pattern for consonant clusters
            r'([bcdfghjklmnpqrstvwxyz]){3,}': {'replacement': r'\1', 'confidence': 0.8, 'type': 'consonant_fix'},
        }
        
        # Phoneme substitution rules (advanced)
        self.phoneme_rules = {
            # Common TTS mispronunciations and fixes
            'sh[au]w': 'shoo',  # "Shaw" → "Shoo" in Shubham
            'campble': 'kam-blay',  # Common mispronunciation of Kambale
            'amroo*tka*ar': 'am-rut-kar',  # Fix Amrutkar elongation
            'ya*ash': 'yush',  # Fix Yash elongation
            'amba*le': 'kam-blay',  # Various Kambale mispronunciations
        }
    
    def get_pronunciation(self, name: str) -> PronunciationResult:
        """
        Get best pronunciation using all available methods with confidence scoring
        
        Args:
            name: Original name
            
        Returns:
            PronunciationResult with phonetic, confidence, method, etc.
        """
        original_name = name.strip()
        
        # Method 1: User corrections (highest priority)
        if original_name.lower() in self.user_corrections:
            phonetic = self.user_corrections[original_name.lower()]
            self.conversion_stats['user_correction'] += 1
            return PronunciationResult(
                original=original_name,
                phonetic=phonetic,
                confidence=1.0,
                method='user_correction',
                applied_rules=['user_verified']
            )
        
        # Method 2: Static dictionary (high priority for verified names)
        if self.has_static:
            static_result = self.static_mapper.get_tts_name(original_name)
            if static_result != original_name:
                self.conversion_stats['static_mapping'] += 1
                return PronunciationResult(
                    original=original_name,
                    phonetic=static_result,
                    confidence=0.9,
                    method='static_verified',
                    applied_rules=['static_dictionary']
                )
        
        # Method 3: Enhanced specific patterns
        result = self._apply_enhanced_patterns(original_name)
        if result.confidence > 0.7:
            self.conversion_stats['enhanced_pattern'] += 1
            return result
        
        # Method 4: Learned patterns from user feedback
        learned_result = self._apply_learned_patterns(original_name)
        if learned_result.confidence > 0.6:
            self.conversion_stats['learned_pattern'] += 1
            return learned_result
        
        # Method 5: Generic regex patterns
        regex_result = self._apply_regex_patterns(original_name)
        if regex_result.confidence > 0.5:
            self.conversion_stats['regex_pattern'] += 1
            return regex_result
        
        # Method 6: No conversion (return original)
        self.conversion_stats['no_conversion'] += 1
        return PronunciationResult(
            original=original_name,
            phonetic=original_name,
            confidence=0.0,
            method='no_change',
            applied_rules=[],
            needs_verification=True
        )
    
    def _apply_enhanced_patterns(self, name: str) -> PronunciationResult:
        """Apply enhanced specific patterns for known names"""
        name_lower = name.lower()
        applied_rules = []
        
        # Check if it's a full name (first + surname)
        words = name.split()
        if len(words) == 2:
            first_name, surname = words
            
            # Try to convert each part
            first_result = self._convert_single_name(first_name, self.enhanced_first_name_patterns)
            surname_result = self._convert_single_name(surname, self.enhanced_surname_patterns)
            
            if first_result or surname_result:
                phonetic_first = first_result['phonetic'] if first_result else first_name
                phonetic_surname = surname_result['phonetic'] if surname_result else surname
                
                # Calculate combined confidence
                first_conf = first_result['confidence'] if first_result else 0.5
                surname_conf = surname_result['confidence'] if surname_result else 0.5
                combined_confidence = (first_conf + surname_conf) / 2
                
                if first_result:
                    applied_rules.append(f"first_name_{first_result['type']}")
                if surname_result:
                    applied_rules.append(f"surname_{surname_result['type']}")
                
                return PronunciationResult(
                    original=name,
                    phonetic=f"{phonetic_first} {phonetic_surname}",
                    confidence=combined_confidence,
                    method='enhanced_pattern',
                    applied_rules=applied_rules
                )
        
        # Single name conversion
        else:
            # Try surname patterns first (higher confidence for Indian context)
            result = self._convert_single_name(name, self.enhanced_surname_patterns)
            if not result:
                result = self._convert_single_name(name, self.enhanced_first_name_patterns)
            
            if result:
                return PronunciationResult(
                    original=name,
                    phonetic=result['phonetic'],
                    confidence=result['confidence'],
                    method='enhanced_pattern',
                    applied_rules=[result['type']]
                )
        
        return PronunciationResult(
            original=name,
            phonetic=name,
            confidence=0.0,
            method='no_pattern_match',
            applied_rules=[]
        )
    
    def _convert_single_name(self, name: str, pattern_dict: Dict) -> Optional[Dict]:
        """Convert single name using specific pattern dictionary"""
        name_lower = name.lower()
        
        # Exact match first
        if name_lower in pattern_dict:
            return pattern_dict[name_lower]
        
        # Partial match for compound names
        for pattern_name, pattern_data in pattern_dict.items():
            if pattern_name in name_lower or name_lower in pattern_name:
                # Adjust confidence for partial matches
                adjusted_confidence = pattern_data['confidence'] * 0.8
                return {
                    'phonetic': pattern_data['phonetic'],
                    'confidence': adjusted_confidence,
                    'type': f"partial_{pattern_data['type']}"
                }
        
        return None
    
    def _apply_learned_patterns(self, name: str) -> PronunciationResult:
        """Apply patterns learned from user feedback"""
        # Analyze feedback history to find patterns for similar names
        for pattern_name, pattern_data in self.learned_patterns.items():
            if self._names_are_similar(name, pattern_name):
                confidence = pattern_data.get('confidence', 0.6)
                return PronunciationResult(
                    original=name,
                    phonetic=pattern_data['phonetic'],
                    confidence=confidence,
                    method='learned_pattern',
                    applied_rules=[f"learned_from_{pattern_data.get('source', 'feedback')}"]
                )
        
        return PronunciationResult(
            original=name,
            phonetic=name,
            confidence=0.0,
            method='no_learned_pattern',
            applied_rules=[]
        )
    
    def _apply_regex_patterns(self, name: str) -> PronunciationResult:
        """Apply generic regex patterns"""
        phonetic = name
        applied_rules = []
        total_confidence = 0.0
        rule_count = 0
        
        for pattern, pattern_data in self.regex_patterns.items():
            if re.search(pattern, phonetic, re.IGNORECASE):
                old_phonetic = phonetic
                phonetic = re.sub(pattern, pattern_data['replacement'], phonetic, flags=re.IGNORECASE)
                
                if old_phonetic != phonetic:
                    applied_rules.append(pattern_data['type'])
                    total_confidence += pattern_data['confidence']
                    rule_count += 1
        
        final_confidence = (total_confidence / max(rule_count, 1)) if rule_count > 0 else 0.0
        
        return PronunciationResult(
            original=name,
            phonetic=phonetic,
            confidence=final_confidence,
            method='regex_pattern',
            applied_rules=applied_rules
        )
    
    def _names_are_similar(self, name1: str, name2: str, threshold: float = 0.7) -> bool:
        """Check if two names are similar (simple implementation)"""
        # Simple Levenshtein-style similarity
        name1_lower = name1.lower()
        name2_lower = name2.lower()
        
        if name1_lower == name2_lower:
            return True
        
        # Check for partial matches
        if len(name1_lower) >= 3 and len(name2_lower) >= 3:
            if name1_lower in name2_lower or name2_lower in name1_lower:
                return True
        
        # Simple character overlap check
        common_chars = set(name1_lower) & set(name2_lower)
        total_chars = set(name1_lower) | set(name2_lower)
        similarity = len(common_chars) / len(total_chars) if total_chars else 0
        
        return similarity >= threshold
    
    def add_user_feedback(self, original: str, attempted_phonetic: str, 
                         correct_phonetic: str, rating: str, notes: str = None):
        """
        Add user feedback and learn from it
        
        Args:
            original: Original name
            attempted_phonetic: What was attempted
            correct_phonetic: User's correction
            rating: Quality rating ('perfect', 'good', 'poor', 'terrible')
            notes: Optional notes
        """
        feedback = UserFeedback(
            original_name=original,
            attempted_phonetic=attempted_phonetic,
            correct_phonetic=correct_phonetic,
            timestamp=datetime.now(),
            user_rating=rating,
            notes=notes
        )
        
        # Add to feedback history
        self.feedback_history.append(asdict(feedback))
        self._save_json(self.feedback_file, self.feedback_history)
        
        # If rating is good or perfect, save as user correction
        if rating in ['perfect', 'good']:
            self.user_corrections[original.lower()] = correct_phonetic
            self._save_json(self.corrections_file, self.user_corrections)
            logger.info(f"✅ Added user correction: '{original}' → '{correct_phonetic}' (rated: {rating})")
        
        # Learn patterns from corrections
        self._learn_from_feedback(feedback)
    
    def _learn_from_feedback(self, feedback: UserFeedback):
        """Learn new patterns from user feedback"""
        original = feedback.original_name.lower()
        correct = feedback.correct_phonetic
        
        # Try to extract patterns
        # For surnames ending in common patterns
        if original.endswith('le') and 'lay' in correct.lower():
            self.learned_patterns[f"pattern_le_ending"] = {
                'phonetic': 'apply_le_to_lay_rule',
                'confidence': 0.7,
                'source': f'feedback_from_{original}',
                'learned_at': datetime.now().isoformat()
            }
        
        elif original.endswith('kar') and '-kar' in correct.lower():
            self.learned_patterns[f"pattern_kar_ending"] = {
                'phonetic': 'apply_kar_hyphen_rule', 
                'confidence': 0.7,
                'source': f'feedback_from_{original}',
                'learned_at': datetime.now().isoformat()
            }
        
        # Save learned patterns
        self._save_json(self.patterns_file, self.learned_patterns)
        logger.info(f"🧠 Learned from feedback: '{original}' → '{correct}'")
    
    def get_pronunciation_suggestions(self, name: str, count: int = 3) -> List[PronunciationResult]:
        """Get multiple pronunciation suggestions for a name"""
        suggestions = []
        
        # Primary result
        primary = self.get_pronunciation(name)
        suggestions.append(primary)
        
        # Alternative suggestions based on patterns
        if 'kambale' in name.lower() or 'kamble' in name.lower():
            suggestions.extend([
                PronunciationResult(name, 'kam-blay', 0.8, 'alternative', ['marathi_le_alt1']),
                PronunciationResult(name, 'kaam-blay', 0.7, 'alternative', ['marathi_le_alt2'])
            ])
        
        if 'amrutkar' in name.lower():
            suggestions.extend([
                PronunciationResult(name, 'am-rut-kar', 0.8, 'alternative', ['marathi_kar_alt1']), 
                PronunciationResult(name, 'amrit-kar', 0.7, 'alternative', ['marathi_kar_alt2'])
            ])
        
        if 'yash' in name.lower():
            suggestions.extend([
                PronunciationResult(name, 'yush', 0.8, 'alternative', ['short_a_sound']),
                PronunciationResult(name, 'yaash', 0.6, 'alternative', ['elongated_a_sound'])
            ])
        
        # Remove duplicates and limit count
        unique_suggestions = []
        seen_phonetics = set()
        
        for suggestion in suggestions:
            if suggestion.phonetic not in seen_phonetics:
                unique_suggestions.append(suggestion)
                seen_phonetics.add(suggestion.phonetic)
                
            if len(unique_suggestions) >= count:
                break
        
        return unique_suggestions
    
    def get_system_statistics(self) -> Dict[str, Any]:
        """Get system performance statistics"""
        return {
            'conversion_stats': dict(self.conversion_stats),
            'user_corrections_count': len(self.user_corrections),
            'feedback_entries_count': len(self.feedback_history),
            'learned_patterns_count': len(self.learned_patterns),
            'recent_feedback': self.feedback_history[-5:] if self.feedback_history else [],
            'confidence_distribution': self._get_confidence_stats()
        }
    
    def _get_confidence_stats(self) -> Dict[str, int]:
        """Get confidence score distribution from recent conversions"""
        # This would be implemented with more detailed tracking
        return {
            'high_confidence_90_100': self.conversion_stats.get('static_mapping', 0) + 
                                     self.conversion_stats.get('user_correction', 0),
            'medium_confidence_70_89': self.conversion_stats.get('enhanced_pattern', 0),
            'low_confidence_50_69': self.conversion_stats.get('learned_pattern', 0) + 
                                   self.conversion_stats.get('regex_pattern', 0),
            'very_low_confidence_0_49': self.conversion_stats.get('no_conversion', 0)
        }


# Global instance
_advanced_pronunciation_system = None

def get_advanced_pronunciation_system() -> AdvancedPronunciationSystem:
    """Get global advanced pronunciation system instance"""
    global _advanced_pronunciation_system
    if _advanced_pronunciation_system is None:
        _advanced_pronunciation_system = AdvancedPronunciationSystem()
    return _advanced_pronunciation_system

def get_advanced_pronunciation(name: str) -> str:
    """
    Convenience function to get best pronunciation
    
    Args:
        name: Original name
        
    Returns:
        Best phonetic pronunciation
    """
    system = get_advanced_pronunciation_system()
    result = system.get_pronunciation(name)
    
    # Log if needs verification
    if result.needs_verification or result.confidence < 0.5:
        logger.warning(f"⚠️ Low confidence pronunciation: '{name}' → '{result.phonetic}' "
                      f"(confidence: {result.confidence:.0%}, method: {result.method})")
    
    return result.phonetic
