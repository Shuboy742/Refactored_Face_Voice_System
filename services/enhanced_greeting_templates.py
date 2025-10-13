"""
Enhanced Greeting Templates
High-quality, engaging greetings for fallback when LLM is unavailable
Based on Claude AI's recommendations + custom additions
"""

import random
from typing import Dict, List
from datetime import datetime

# 🌅 Morning Greetings (6 AM - 12 PM)
MORNING_GREETINGS = [
    "Good morning {name}! A new day, a new chance — let's make it count.",
    "Morning sunshine {name}! Even the coffee's jealous of your energy today.",
    "Namaste {name}! Hope today brings you something to smile about.",
    "Good morning {name}! Today's forecast: 100% chance of success.",
    "Rise and shine {name}! Your potential is calling — time to answer!",
    "Good morning {name}! Remember, small steps today create big journeys.",
]

# ☀️ Afternoon Greetings (12 PM - 6 PM)
AFTERNOON_GREETINGS = [
    "Good afternoon {name}! You're doing better than you think — keep going!",
    "Hello {name}! It's the perfect time for a stretch, a sip of water, and a deep breath.",
    "Hey {name}! Remember — even small breaks recharge great minds.",
    "Good afternoon {name}! Let's keep the rhythm — success loves momentum!",
    "Welcome back {name}! Confidence level: 100%. Energy level: Infinite!",
    "Hello {name}! If productivity had a face, it would look just like yours.",
]

# 🌙 Evening Greetings (6 PM - 10 PM)
EVENING_GREETINGS = [
    "Good evening {name}! Time to unwind and celebrate today's wins.",
    "Hey {name}! You made it through another day — that's progress!",
    "Good evening {name}! Relax, recharge, and get ready for an even better tomorrow.",
    "Welcome {name}! You've earned this break — enjoy every moment.",
    "Evening {name}! Even superheroes need rest — you're no exception!",
]

# 🌃 Night Greetings (10 PM - 6 AM)
NIGHT_GREETINGS = [
    "Still here {name}? I think your laptop loves you — it refuses to sleep until you do!",
    "Working late {name}? If you're up, I'm staying up too — that's teamwork!",
    "Hey {name}! Remember: coffee counts as a hug in a mug.",
    "Late night {name}? Your dedication is impressive, but don't forget to rest!",
]

# 💪 Motivational Messages
MOTIVATIONAL_MESSAGES = [
    "{name}, small steps every day create the biggest journeys.",
    "You're doing better than you think {name} — keep going!",
    "{name}, the sun always shines again after a cloudy day — so will you.",
    "If opportunity doesn't knock {name}, build the door yourself.",
    "{name}, you're exactly where you need to be right now — keep trusting the process.",
    "Your ideas matter {name}, your efforts count, your smile inspires.",
]

# 😄 Funny One-Liners & Jokes
FUNNY_JOKES = [
    "{name}, I asked my Wi-Fi for motivation… it said, 'Signal not found!'",
    "Why did the developer go broke {name}? Because he used up all his cache!",
    "If Monday had a face {name}, I'd probably just… smile politely.",
    "Warning {name}! Your smile is contagious. Use responsibly.",
    "{name}, did you know? Elephants are the only animals that can't jump — yet they never forget.",
    "Fun fact {name}: Smiling actually boosts your immune system — so, smile more!",
    "{name}, why don't programmers like nature? It has too many bugs!",
]

# ✨ Positive Affirmations
POSITIVE_AFFIRMATIONS = [
    "{name}, you're calm, confident, and capable — just breathe.",
    "Your ideas matter {name}, your efforts count, your smile inspires.",
    "{name}, you're exactly where you need to be right now.",
    "You look motivated today {name}! Did someone upgrade your determination?",
    "{name}, confidence level: 100%. Energy level: Infinite!",
]

# 🎂 Birthday Greetings
BIRTHDAY_GREETINGS = [
    "🎉 Happy Birthday {name}! Wishing you an amazing year ahead filled with success!",
    "Happy Birthday {name}! 🎂 May this year bring you everything you dream of!",
    "🎈 It's your special day {name}! Have a fantastic birthday celebration!",
    "Happy Birthday {name}! 🎁 Another year wiser, stronger, and more amazing!",
    "🎉 Cheers to you {name}! Hope your birthday is as wonderful as you are!",
]

# 👋 Welcome (New Employee)
WELCOME_NEW_EMPLOYEE = [
    "Welcome to Stark Digital Media Services {name}! We're thrilled to have you on the team!",
    "Hello {name}! Welcome aboard! Exciting things await you here!",
    "Welcome {name}! You're now part of something amazing. Let's create magic together!",
    "Great to have you {name}! Welcome to the Stark Digital Media family!",
]

# 💬 Empathetic Prompts
EMPATHETIC_PROMPTS = [
    "How was your day today {name}? I hope it treated you kindly.",
    "Need a quick motivation boost {name}? You've got this!",
    "{name}, you've been doing great — want to hear something inspiring?",
    "Hey {name}, just checking in — you're doing amazing work!",
]

# 🎯 Work-Related Questions
WORK_QUESTIONS = [
    "{name}, ready to tackle today's challenges? You've got the skills!",
    "What's on your agenda today {name}? Whatever it is, you'll crush it!",
    "{name}, how's the project coming along? Remember, progress is progress!",
    "Working on something exciting {name}? Your focus is impressive!",
]


class EnhancedGreetingTemplates:
    """Enhanced greeting templates with time-awareness and variety"""
    
    @staticmethod
    def get_time_of_day() -> str:
        """Get current time of day category"""
        hour = datetime.now().hour
        
        if 6 <= hour < 12:
            return "morning"
        elif 12 <= hour < 18:
            return "afternoon"
        elif 18 <= hour < 22:
            return "evening"
        else:
            return "night"
    
    @staticmethod
    def get_greeting(name: str, greeting_type: str = "time_based") -> str:
        """
        Get an enhanced greeting template
        
        Args:
            name: Employee name
            greeting_type: Type of greeting (time_based, motivation, joke, etc.)
            
        Returns:
            Formatted greeting string
        """
        time_of_day = EnhancedGreetingTemplates.get_time_of_day()
        
        templates = {
            "time_based": {
                "morning": MORNING_GREETINGS,
                "afternoon": AFTERNOON_GREETINGS,
                "evening": EVENING_GREETINGS,
                "night": NIGHT_GREETINGS,
            },
            "motivation": MOTIVATIONAL_MESSAGES,
            "joke": FUNNY_JOKES,
            "positive_thought": POSITIVE_AFFIRMATIONS,
            "work_question": WORK_QUESTIONS,
            "birthday": BIRTHDAY_GREETINGS,
            "welcome_company": WELCOME_NEW_EMPLOYEE,
            "empathetic": EMPATHETIC_PROMPTS,
        }
        
        # Get appropriate template list
        if greeting_type == "time_based":
            template_list = templates["time_based"][time_of_day]
        else:
            template_list = templates.get(greeting_type, MOTIVATIONAL_MESSAGES)
        
        # Select random template and format with name
        template = random.choice(template_list)
        return template.format(name=name)
    
    @staticmethod
    def get_all_types() -> List[str]:
        """Get list of all available greeting types"""
        return [
            "time_based",
            "motivation",
            "joke",
            "positive_thought",
            "work_question",
            "birthday",
            "welcome_company",
            "empathetic"
        ]


# Singleton instance for easy access
_enhanced_templates_instance = EnhancedGreetingTemplates()


def get_enhanced_greeting(name: str, greeting_type: str = "time_based") -> str:
    """
    Get an enhanced greeting (convenience function)
    
    Args:
        name: Employee name
        greeting_type: Type of greeting
        
    Returns:
        Formatted greeting string
    """
    return _enhanced_templates_instance.get_greeting(name, greeting_type)

