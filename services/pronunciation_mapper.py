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
        # Shubham Kambale (शुभम कांबळे)
        # Pronunciation verified: "Kamblay" (कांबळे)
        'Shubham Kambale': 'Shubham Kamblay',
        'Kambale': 'Kamblay',
        
        # Prabhuraj Dhondge (प्रभुराज ढोंडगे)
        'Prabhuraj Dhondge': 'Prabhu-raaj Dhon-gay',
        'Dhondge': 'Dhon-gay',
        
        # Kunal Mane (कुणाल माने)
        'Kunal Mane': 'Kunal Maa-nay',
        'Mane': 'Maa-nay',
        
        # Yash Amrutkar (यश अमृतकर)
        'Yash Amrutkar': 'Yush Am-rut-kar',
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
        'Kamble': 'Kamblay',  # Another common spelling (same pronunciation)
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
        'Shubham': 'Shoo-bhum',
        'Prabhuraj': 'Prabhu-raaj',
        'Kunal': 'Koo-nal',
        'Yash': 'Yush',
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
        'Meshram Yash': 'May-shraam Yush',
        'Rajankar Vedant': 'Raa-jan-kar Vay-dant',
    }
    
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
        
        # No mapping found, use original
        return display_name
    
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

