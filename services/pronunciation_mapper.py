"""
Pronunciation Mapper
Maps display names to phonetic spellings for accurate TTS pronunciation
Especially useful for Indian names in Marathi, Hindi, etc.
"""

import logging

logger = logging.getLogger(__name__)


class PronunciationMapper:
    """
    Maps display names to phonetic pronunciations for TTS
    
    Display Name: What shows on screen (correct spelling)
    TTS Name: What the voice assistant speaks (phonetic)
    """
    
    # Pronunciation dictionary
    # Key: Display name, Value: Phonetic pronunciation for TTS
    PRONUNCIATION_MAP = {
        # Current Employees (Verified)
        # Shubham Kambale/Kamble (शुभम कांबळे)
        # Pronunciation target: "Shubham Kaamble"
        'Shubham Kambale': 'Shubham Kaamble',
        'Shubham Kamble': 'Shubham Kaamble',
        'Kambale': 'Kaamble',
        
        # Prabhuraj Dhondge (प्रभुराज ढोंडगे)
        'Prabhuraj Dhondge': 'Prabhu-raaj Dhon-gay',
        'Dhondge': 'Dhon-gay',
        
        # Kunal Mane (कुणाल माने)
        'Kunal Mane': 'Kunal Maa-nay',
        'Mane': 'Maa-nay',
        
        # Yash Amrutkar (यश अमृतकर)
        'Yash Amrutkar': 'Yash Am-rut-kar',
        'Amrutkar': 'Am-rut-kar',
        
        # Common Marathi Surnames
        # -le endings (ळे)
        'Patil': 'Paa-til',
        'Pawar': 'Pa-waar',
        'Jadhav': 'Jaa-dhav',
        'Shinde': 'Shin-day',
        'Kulkarni': 'Kul-kar-nee',
        'Deshmukh': 'Desh-mukh',
        'Chavan': 'Cha-van',
        'Kamble': 'Kaamble',
        'Bhosale': 'Bhoh-slay',
        'Gaikwad': 'Gaik-waad',
        'Sawant': 'Saa-want',
        'Jagtap': 'Jag-taap',
        'Salunkhe': 'Saa-lun-khay',
        'Deshpande': 'Desh-pan-day',
        'Joshi': 'Joh-shee',
        'More': 'Moh-ray',
        'Rathod': 'Raa-thod',
        'Thakur': 'Tha-kur',
        'Shelke': 'Shel-kay',
        'Kale': 'Kaa-lay',
        'Bhalerao': 'Bhaa-lay-rao',
        'Nikam': 'Nee-kaam',
        'Ingle': 'In-glay',
        'Khot': 'Khot',
        'Thorat': 'Tho-raat',
        'Bairagi': 'Bai-raa-gee',
        'Meshram': 'May-shraam',
        'Rajankar': 'Raa-jan-kar',
        
        # Common Marathi First Names
        # Keep natural pronunciation for first name
        'Shubham': 'Shubham',
        'Prabhuraj': 'Prabhu-raaj',
        'Kunal': 'Koo-nal',
        'Yash': 'Yash',
        'Rushikesh': 'Roo-shi-kaysh',
        'Tejas': 'Tay-jas',
        'Soham': 'Soh-hum',
        'Vedant': 'Vay-dant',
        'Akshay': 'Uk-shay',
        'Piyush': 'Pee-yush',
        'Vishal': 'Vee-shaal',
        'Suryakanta': 'Soor-ya-kaant',
        'Prasad': 'Pra-saad',
        
        # Common variations
        'Deshmukh Piyush': 'Desh-mukh Pee-yush',
        'Bairagi Rushikesh': 'Bai-raa-gee Roo-shi-kaysh',
        'Meshram Yash': 'May-shraam Yash',
        'Rajankar Vedant': 'Raa-jan-kar Vay-dant',
    }
    
    @staticmethod
    def _apply_marathi_heuristics(word: str) -> str:
        """Heuristic phonetic rules for common Marathi names/surnames when no explicit map exists.
        Conservative rules targeting typical patterns: -kar, -le, -dge, -mane, -more, etc.
        """
        import re
        original = word
        lw = word.strip()
        if not lw:
            return word
        # Preserve capitalization (capitalize first letter only if original was capitalized)
        cap_first = original[0].isupper()
        lw = lw.lower()
        phon = lw

        # 1) Special-case Kamble/Kambale → Kaamble
        if re.fullmatch(r"kamble|kambale", lw):
            phon = "kaamble"
        # 2) -kar endings: split for clarity (e.g., Amrutkar → Am-rut-kar)
        elif lw.endswith("kar") and len(lw) > 3:
            stem = lw[:-3]
            # Insert hyphen before kar for clearer articulation
            phon = f"{stem}-kar"
        # 3) -dge ending (Dhondge → Dhon-gay)
        elif lw.endswith("dge"):
            phon = lw[:-3] + "-gay"
        # 4) -le ending → -lay (Bhosale→Bho-sa-lay; Kale→Kaa-lay handled in map but keep generic)
        elif lw.endswith("le"):
            # If preceding has 'a', lengthen to 'aa' for common Marathi sound
            if len(lw) >= 3 and lw[-3] == 'a':
                phon = lw[:-2].replace("a", "aa", 1) + "lay"
            else:
                phon = lw[:-2] + "lay"
        # 5) -ne ending sometimes pronounced -nay (Mane→Maa-nay handled by map; generic fallback)
        elif lw.endswith("ne"):
            phon = lw[:-2] + "nay"

        # Restore capitalization
        if cap_first:
            phon = phon[:1].upper() + phon[1:]
        return phon
    
    @staticmethod
    def get_tts_name(display_name: str) -> str:
        """
        Get phonetic pronunciation for TTS
        
        Args:
            display_name: Name as displayed (correct spelling)
            
        Returns:
            Phonetic name for TTS, or original if no mapping
        """
        # Check full name first
        if display_name in PronunciationMapper.PRONUNCIATION_MAP:
            phonetic = PronunciationMapper.PRONUNCIATION_MAP[display_name]
            logger.debug(f"📢 Using phonetic: '{display_name}' → '{phonetic}'")
            return phonetic
        
        # Check if any part of the name needs phonetic correction
        words = display_name.split()
        phonetic_words = []
        changed = False
        
        for word in words:
            if word in PronunciationMapper.PRONUNCIATION_MAP:
                phonetic_words.append(PronunciationMapper.PRONUNCIATION_MAP[word])
                changed = True
            else:
                phonetic_words.append(word)
        
        if changed:
            phonetic = ' '.join(phonetic_words)
            logger.debug(f"📢 Using phonetic: '{display_name}' → '{phonetic}'")
            return phonetic
        
        # No mapping found, apply heuristics per word
        heuristic_words = [PronunciationMapper._apply_marathi_heuristics(w) for w in words]
        heuristic_join = ' '.join(heuristic_words)
        if heuristic_join != display_name:
            logger.debug(f"📢 Heuristic phonetic: '{display_name}' → '{heuristic_join}'")
        return heuristic_join
    
    @staticmethod
    def add_pronunciation(display_name: str, phonetic_name: str):
        """
        Add a new pronunciation mapping
        
        Args:
            display_name: Name as displayed
            phonetic_name: Phonetic pronunciation for TTS
        """
        PronunciationMapper.PRONUNCIATION_MAP[display_name] = phonetic_name
        logger.info(f"✅ Added pronunciation: '{display_name}' → '{phonetic_name}'")
    
    @staticmethod
    def get_all_mappings() -> dict:
        """Get all pronunciation mappings"""
        return PronunciationMapper.PRONUNCIATION_MAP.copy()


# Singleton instance
_pronunciation_mapper = PronunciationMapper()


def get_tts_pronunciation(display_name: str) -> str:
    """
    Convenience function to get TTS pronunciation
    
    Args:
        display_name: Name as displayed
        
    Returns:
        Phonetic name for TTS
    """
    return _pronunciation_mapper.get_tts_name(display_name)


def add_pronunciation_mapping(display_name: str, phonetic_name: str):
    """
    Convenience function to add pronunciation mapping
    
    Args:
        display_name: Name as displayed
        phonetic_name: Phonetic pronunciation for TTS
    """
    _pronunciation_mapper.add_pronunciation(display_name, phonetic_name)

