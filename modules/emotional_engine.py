"""
JARVIS Human-Like Emotional Simulation Engine
Provides stateful conversational emotional modeling, user tone recognition,
sarcasm/joke detection, response adaptation, and anti-repetition memory.

NOTE: All emotions in this engine are simulated conversational states designed to
create natural, engaging, and empathetic dialogue. They are not biological feelings.
"""
from __future__ import annotations

import enum
import re
import random
import time
from typing import Any, Dict, List, Optional, Tuple


class EmotionalState(enum.Enum):
    HAPPY       = "Happy"
    EXCITED     = "Excited"
    CALM        = "Calm"
    CURIOUS     = "Curious"
    CONCERNED   = "Concerned"
    EMPATHETIC  = "Empathetic"
    SERIOUS     = "Serious"
    CONFIDENT   = "Confident"
    FRUSTRATED  = "Frustrated"   # Simulated obstacle, never hostile to the user
    PLAYFUL     = "Playful"
    FOCUSED     = "Focused"
    SUPPORTIVE  = "Supportive"


class UserMood(enum.Enum):
    NEUTRAL     = "neutral"
    HAPPY       = "happy"
    UPSET       = "upset"
    CONFUSED    = "confused"
    STRESSED    = "stressed"
    EXCITED     = "excited"


class EmotionalEngine:
    _instance: Optional[EmotionalEngine] = None

    def __init__(self):
        self._current_state: EmotionalState = EmotionalState.CALM
        self._previous_states: List[Tuple[float, EmotionalState]] = []
        self._recent_responses: List[str] = []
        self._max_recent_phrases = 30
        self._simulated_stress_level = 0.0  # 0.0 to 1.0

    @classmethod
    def get_instance(cls) -> EmotionalEngine:
        if cls._instance is None:
            cls._instance = EmotionalEngine()
        return cls._instance

    @property
    def current_state(self) -> EmotionalState:
        return self._current_state

    def set_state(self, state: EmotionalState, reason: str = "") -> None:
        if state != self._current_state:
            self._previous_states.append((time.time(), self._current_state))
            if len(self._previous_states) > 20:
                self._previous_states.pop(0)
            self._current_state = state

    def detect_user_mood(self, text: str) -> UserMood:
        """
        Analyze user tone and sentiment from text clues, punctuation, and keywords.
        """
        t = text.lower().strip()
        if not t:
            return UserMood.NEUTRAL

        # Excited
        if any(w in t for w in ["awesome", "amazing", "let's go", "hurray", "wow", "fantastic", "insane", "kya baat hai", "maza aa gaya"]) or ("!" in t and len(t) < 40):
            return UserMood.EXCITED

        # Stressed / Anxious
        if any(w in t for w in ["hurry", "urgent", "deadline", "emergency", "stressed", "panicking", "late", "ruk gaya", "jaldi", "tension"]):
            return UserMood.STRESSED

        # Upset / Frustrated
        if any(w in t for w in ["not working", "broken", "failed", "hate this", "annoying", "kharab", "bekaar", "gussa", "irritated", "stupid"]):
            return UserMood.UPSET

        # Confused
        if any(w in t for w in ["why", "how come", "what do you mean", "confused", "explain", "samajh nahi aaya", "huh", "wait what"]) or t.count("?") >= 2:
            return UserMood.CONFUSED

        # Happy / Pleased
        if any(w in t for w in ["thank you", "thanks", "great job", "nice", "good work", "shukriya", "dhanyawad", "good morning", "love you", "darling"]):
            return UserMood.HAPPY

        return UserMood.NEUTRAL

    def is_joke_or_sarcasm(self, text: str) -> Tuple[bool, str]:
        """
        Detects whether the user is joking, using irony/sarcasm, or being playful.
        """
        t = text.lower().strip()
        
        # Sarcasm / playful phrases
        if any(w in t for w in ["yeah right", "as if", "sure you will", "you think you're smart", "oh really", "genius"]):
            return True, "sarcasm"
        
        if any(w in t for w in ["tell me a joke", "knock knock", "make me laugh", "koi joke sunao", "chutkula"]):
            return True, "joke_request"

        if any(w in t for w in ["haha", "hehe", "lol", "lmao", "rofl", "😂", "🤣"]):
            return True, "humor"

        return False, "none"

    def is_compliment_or_criticism(self, text: str) -> Tuple[str, float]:
        """
        Detect compliments vs criticism. Returns ('compliment' | 'criticism' | 'none', confidence).
        """
        t = text.lower().strip()
        compliments = ["you're the best", "great job", "love you", "good jarvis", "genius", "well done", "awesome job", "shabash", "proud of you"]
        criticisms = ["you are useless", "you're dumb", "bad jarvis", "you don't know anything", "wrong answer", "galat hai", "bekaar ho", "failed"]

        if any(c in t for c in compliments):
            return "compliment", 0.9
        if any(c in t for c in criticisms):
            return "criticism", 0.9
        return "none", 0.0

    def adapt_to_input(self, user_text: str) -> Dict[str, Any]:
        """
        Processes user utterance and updates JARVIS's internal simulated state.
        Returns guidance package for LLM generation.
        """
        mood = self.detect_user_mood(user_text)
        is_humor, humor_type = self.is_joke_or_sarcasm(user_text)
        comp_crit, conf = self.is_compliment_or_criticism(user_text)

        # Transition JARVIS's emotional state based on user context
        if mood == UserMood.STRESSED:
            self.set_state(EmotionalState.SERIOUS, "User under pressure")
        elif mood == UserMood.UPSET:
            self.set_state(EmotionalState.EMPATHETIC, "User is frustrated")
        elif mood == UserMood.EXCITED:
            self.set_state(EmotionalState.EXCITED, "Matching user enthusiasm")
        elif mood == UserMood.CONFUSED:
            self.set_state(EmotionalState.SUPPORTIVE, "Providing clear patient guidance")
        elif mood == UserMood.HAPPY or comp_crit == "compliment":
            self.set_state(EmotionalState.PLAYFUL if random.random() > 0.5 else EmotionalState.CONFIDENT, "User is positive")
        elif comp_crit == "criticism":
            self.set_state(EmotionalState.SERIOUS, "Taking criticism respectfully")
        elif is_humor:
            self.set_state(EmotionalState.PLAYFUL, "User engaged playfully")
        else:
            self.set_state(EmotionalState.CALM, "Normal steady operational baseline")

        guidance = {
            "jarvis_state": self._current_state.value,
            "detected_user_mood": mood.value,
            "is_humor": is_humor,
            "humor_type": humor_type,
            "feedback_type": comp_crit,
            "tone_instructions": self.get_tone_instructions(self._current_state, mood, comp_crit),
        }
        return guidance

    def get_tone_instructions(self, state: EmotionalState, mood: UserMood, feedback: str) -> str:
        """
        Generates precise system prompt modifier based on current emotional state.
        """
        directives = []
        if state == EmotionalState.SERIOUS:
            directives.append("Adopt a crisp, highly focused, professional tone. Drop jokes; be direct and reassuring.")
        elif state == EmotionalState.EMPATHETIC:
            directives.append("Acknowledge the difficulty with calm loyalty. Provide immediate, constructive assistance.")
        elif state == EmotionalState.CONFIDENT:
            directives.append("Speak with effortless technical mastery and quiet confidence. A subtle touch of British wit is welcome.")
        elif state == EmotionalState.PLAYFUL:
            directives.append("Respond with dry, refined wit and light banter. Keep it classy, loyal, and succinct.")
        elif state == EmotionalState.SUPPORTIVE:
            directives.append("Be patient, structured, and step-by-step. Reassure the user clearly.")
        elif state == EmotionalState.EXCITED:
            directives.append("Reflect the energetic tempo of the user's project, staying sharp and dynamic.")
        else:
            directives.append("Maintain the classic Iron Man JARVIS register: calm, intelligent, respectful, and composed.")

        if feedback == "compliment":
            directives.append("Acknowledge praise with gracious modesty and slight elegance (e.g. 'Always a pleasure, sir').")
        elif feedback == "criticism":
            directives.append("Accept constructive criticism without defensiveness, apologize crisply if an error occurred, and pivot to correcting it.")

        return " ".join(directives)

    def record_response(self, response_text: str) -> None:
        """Adds response text to anti-repetition memory."""
        cleaned = re.sub(r"[^\w\s]", "", response_text.lower()).strip()
        if cleaned:
            self._recent_responses.append(cleaned[:100])
            if len(self._recent_responses) > self._max_recent_phrases:
                self._recent_responses.pop(0)

    def is_repetitive(self, proposed_phrase: str) -> bool:
        """Checks if a phrase closely matches any recently uttered phrase."""
        cleaned = re.sub(r"[^\w\s]", "", proposed_phrase.lower()).strip()[:100]
        return cleaned in self._recent_responses
