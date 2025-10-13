"""
Message Generator Service
Generates unique, contextual greeting messages for employees
"""

import random
import logging
from datetime import datetime, date
from typing import Optional, Dict, Any, List

# Try to import enhanced templates
try:
    from .enhanced_greeting_templates import get_enhanced_greeting
    ENHANCED_TEMPLATES_AVAILABLE = True
except ImportError:
    ENHANCED_TEMPLATES_AVAILABLE = False

logger = logging.getLogger(__name__)


class MessageGenerator:
    """Generates unique greeting messages"""
    
    # Motivational quotes
    MOTIVATIONAL_QUOTES = [
        "Believe in yourself and all that you are!",
        "Success is not final, failure is not fatal: It is the courage to continue that counts.",
        "The only way to do great work is to love what you do.",
        "Don't watch the clock; do what it does. Keep going!",
        "The future belongs to those who believe in the beauty of their dreams.",
        "Your limitation—it's only your imagination.",
        "Push yourself, because no one else is going to do it for you.",
        "Great things never come from comfort zones.",
        "Dream it. Wish it. Do it!",
        "Success doesn't just find you. You have to go out and get it.",
        "The harder you work for something, the greater you'll feel when you achieve it.",
        "Dream bigger. Do bigger!",
        "Don't stop when you're tired. Stop when you're done.",
        "Wake up with determination. Go to bed with satisfaction.",
        "Do something today that your future self will thank you for.",
        "Little things make big days.",
        "It's going to be hard, but hard does not mean impossible.",
        "Don't wait for opportunity. Create it.",
        "Sometimes we're tested not to show our weaknesses, but to discover our strengths.",
        "The key to success is to focus on goals, not obstacles."
    ]
    
    # Jokes (light, work-appropriate)
    JOKES = [
        "Why don't scientists trust atoms? Because they make up everything!",
        "Why did the scarecrow win an award? He was outstanding in his field!",
        "What do you call a bear with no teeth? A gummy bear!",
        "Why don't eggs tell jokes? They'd crack each other up!",
        "What did one wall say to the other? I'll meet you at the corner!",
        "Why did the coffee file a police report? It got mugged!",
        "What do you call a fake noodle? An impasta!",
        "Why did the bicycle fall over? Because it was two tired!",
        "What do you call cheese that isn't yours? Nacho cheese!",
        "Why can't you hear a pterodactyl go to the bathroom? Because the P is silent!",
        "What did the ocean say to the beach? Nothing, it just waved!",
        "Why did the math book look sad? Because it had too many problems!",
        "What's orange and sounds like a parrot? A carrot!",
        "Why don't skeletons fight each other? They don't have the guts!",
        "What do you call a pile of cats? A meowtain!",
        "Why did the golfer bring two pairs of pants? In case he got a hole in one!",
        "What do you call a boomerang that won't come back? A stick!",
        "Why was the computer cold? It left its Windows open!",
        "What did one hat say to the other? You stay here, I'll go on ahead!",
        "Why did the cookie go to the doctor? Because it felt crumbly!"
    ]
    
    # Daily quotes
    DAILY_QUOTES = [
        "Every day is a new beginning. Take a deep breath and start again.",
        "Today is a perfect day to start living your dreams.",
        "Make today so awesome that yesterday gets jealous!",
        "A little progress each day adds up to big results.",
        "Today's goal: Be better than yesterday.",
        "Smile! It's a brand new day full of opportunities.",
        "Every morning brings new potential, but it's what you do with it that counts.",
        "Start each day with a positive thought and a grateful heart.",
        "Today is your opportunity to build the tomorrow you want.",
        "The sun is a daily reminder that we too can rise again from the darkness.",
        "Each morning we are born again. What we do today matters most.",
        "Today's mantra: I can and I will!",
        "Be the reason someone smiles today.",
        "Today is a gift. That's why it's called the present!",
        "Opportunities are like sunrises. If you wait too long, you miss them.",
        "Start your day with a smile and end it with wine... just kidding, more smiles!",
        "Today is your canvas. Paint something beautiful!",
        "Every day may not be good, but there's something good in every day.",
        "Wake up and be awesome!",
        "Today's challenge: To be so positive that negative people avoid you!"
    ]
    
    def __init__(self):
        """Initialize Message Generator"""
        if ENHANCED_TEMPLATES_AVAILABLE:
            logger.info("✅ Message Generator initialized (Enhanced templates enabled)")
        else:
            logger.info("✅ Message Generator initialized")
    
    def get_time_of_day(self) -> str:
        """
        Get current time of day
        
        Returns:
            'morning', 'afternoon', or 'evening'
        """
        current_hour = datetime.now().hour
        
        if 5 <= current_hour < 12:
            return "morning"
        elif 12 <= current_hour < 17:
            return "afternoon"
        else:
            return "evening"
    
    def get_time_based_greeting(self, name: str) -> str:
        """
        Get time-based greeting
        
        Args:
            name: Employee name
            
        Returns:
            Greeting string
        """
        time_of_day = self.get_time_of_day()
        
        greetings = {
            "morning": [
                f"Good morning {name}! Ready to conquer the day?",
                f"Good morning {name}! Hope you had a great night's sleep!",
                f"Rise and shine {name}! Good morning!",
                f"Good morning {name}! Let's make today amazing!",
                f"Morning {name}! Time to be awesome!"
            ],
            "afternoon": [
                f"Good afternoon {name}! Hope your day is going well!",
                f"Good afternoon {name}! Keep up the great work!",
                f"Afternoon {name}! Hope you're having a productive day!",
                f"Good afternoon {name}! You're doing great!",
                f"Afternoon {name}! Keep that energy going!"
            ],
            "evening": [
                f"Good evening {name}! Hope you had a productive day!",
                f"Good evening {name}! Almost time to wrap up!",
                f"Evening {name}! Great to see you!",
                f"Good evening {name}! Hope your day was wonderful!",
                f"Evening {name}! You're still going strong!"
            ]
        }
        
        return random.choice(greetings[time_of_day])
    
    def get_first_time_greeting(self, name: str) -> str:
        """
        Get first-time welcome greeting
        
        Args:
            name: Employee name
            
        Returns:
            Welcome greeting string
        """
        time_of_day = self.get_time_of_day()
        time_greeting = f"Good {time_of_day}"
        
        welcome_msg = f"Hello {name}, welcome to Stark Digital Media Services Private Limited! Hope you have a great day. {time_greeting}!"
        
        return welcome_msg
    
    def get_birthday_greeting(self, name: str) -> str:
        """
        Get birthday greeting
        
        Args:
            name: Employee name
            
        Returns:
            Birthday greeting string
        """
        birthday_greetings = [
            f"Happy Birthday {name}! Wishing you an amazing year ahead filled with success and happiness!",
            f"Happy Birthday {name}! May all your dreams come true! Have a fantastic day!",
            f"{name}, it's your special day! Happy Birthday! Wishing you joy and success!",
            f"Happy Birthday {name}! Hope your day is as wonderful as you are!",
            f"Wishing you a very Happy Birthday {name}! May this year bring you everything you wish for!",
            f"Happy Birthday {name}! Celebrate big today, you deserve it!",
            f"{name}, Happy Birthday! Here's to another year of achieving great things!",
            f"Happy Birthday {name}! May your day be filled with laughter and joy!"
        ]
        
        return random.choice(birthday_greetings)
    
    def get_motivational_message(self, name: str) -> str:
        """
        Get motivational message
        
        Args:
            name: Employee name
            
        Returns:
            Motivational message string
        """
        quote = random.choice(self.MOTIVATIONAL_QUOTES)
        
        intros = [
            f"Hey {name}, here's some motivation for you: ",
            f"{name}, remember: ",
            f"Keep this in mind {name}: ",
            f"{name}, thought for the day: ",
            f"Here's something inspiring for you {name}: ",
            f"{name}, let me motivate you: "
        ]
        
        return random.choice(intros) + quote
    
    def get_joke(self, name: str) -> str:
        """
        Get a joke
        
        Args:
            name: Employee name
            
        Returns:
            Joke string
        """
        joke = random.choice(self.JOKES)
        
        intros = [
            f"Hey {name}, want to hear a joke? ",
            f"{name}, here's something to make you smile: ",
            f"Time for a laugh {name}! ",
            f"{name}, check this out: ",
            f"Here's a fun one for you {name}: ",
            f"{name}, let me brighten your day: "
        ]
        
        return random.choice(intros) + joke
    
    def get_quote_of_the_day(self, name: str) -> str:
        """
        Get quote of the day
        
        Args:
            name: Employee name
            
        Returns:
            Quote string
        """
        quote = random.choice(self.DAILY_QUOTES)
        
        intros = [
            f"{name}, here's your quote for the day: ",
            f"Daily inspiration for you {name}: ",
            f"{name}, thought for today: ",
            f"Quote of the day for you {name}: ",
            f"{name}, here's something to ponder: "
        ]
        
        return random.choice(intros) + quote
    
    def generate_unique_greeting(self, 
                                  name: str,
                                  is_first_time: bool,
                                  is_birthday: bool,
                                  used_types: set,
                                  greeting_type_hint: str = None) -> tuple[str, str]:
        """
        Generate unique greeting based on context
        
        Args:
            name: Employee name
            is_first_time: Is this first appearance today?
            is_birthday: Is it employee's birthday?
            used_types: Set of greeting types already used today
            greeting_type_hint: Suggested greeting type (from appearance sequence)
            
        Returns:
            Tuple of (greeting_text, greeting_type)
        """
        # Try enhanced templates first (Claude AI's suggestions)
        if ENHANCED_TEMPLATES_AVAILABLE and greeting_type_hint:
            try:
                greeting = get_enhanced_greeting(name, greeting_type_hint)
                return (greeting, greeting_type_hint)
            except:
                pass  # Fall back to standard templates
        
        # Priority 1: First time today - always welcome
        if is_first_time:
            greeting = self.get_first_time_greeting(name)
            return (greeting, "welcome")
        
        # Priority 2: Birthday (if not already greeted with birthday message)
        if is_birthday and "birthday" not in used_types:
            # Try enhanced birthday greeting first
            if ENHANCED_TEMPLATES_AVAILABLE:
                try:
                    greeting = get_enhanced_greeting(name, "birthday")
                    return (greeting, "birthday")
                except:
                    pass
            greeting = self.get_birthday_greeting(name)
            return (greeting, "birthday")
        
        # Priority 3: Use greeting type hint if provided
        if greeting_type_hint and ENHANCED_TEMPLATES_AVAILABLE:
            try:
                greeting = get_enhanced_greeting(name, greeting_type_hint)
                return (greeting, greeting_type_hint)
            except:
                pass  # Fall back to random selection
        
        # Priority 4: Random unique message
        available_types = []
        
        if "time_based" not in used_types:
            available_types.append(("time_based", self.get_time_based_greeting))
        if "motivation" not in used_types:
            available_types.append(("motivation", self.get_motivational_message))
        if "joke" not in used_types:
            available_types.append(("joke", self.get_joke))
        if "quote" not in used_types:
            available_types.append(("quote", self.get_quote_of_the_day))
        
        # If all types used, allow repetition but randomize
        if not available_types:
            available_types = [
                ("motivation", self.get_motivational_message),
                ("joke", self.get_joke),
                ("quote", self.get_quote_of_the_day),
                ("time_based", self.get_time_based_greeting)
            ]
        
        # Select random type
        greeting_type, generator_func = random.choice(available_types)
        greeting = generator_func(name)
        
        return (greeting, greeting_type)


# Singleton instance
_message_generator_instance: Optional[MessageGenerator] = None


def get_message_generator() -> MessageGenerator:
    """Get or create MessageGenerator singleton instance"""
    global _message_generator_instance
    
    if _message_generator_instance is None:
        _message_generator_instance = MessageGenerator()
    
    return _message_generator_instance

