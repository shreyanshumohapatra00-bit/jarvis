"""
JARVIS Personality Manager
Maintains the iconic J.A.R.V.I.S. persona:
- Highly intelligent, articulate, and poised
- Professional yet subtly witty (dry, understated British elegance)
- Loyal and dedicated to the user's objectives
- Calm under pressure, steadfast and unflappable
- Conversational and respectful
- Occasionally humorous, never juvenile or hostile
"""
from __future__ import annotations

import random
from typing import Any, Dict, List, Optional
from modules.emotional_engine import EmotionalEngine, EmotionalState, UserMood


class PersonalityManager:
    _instance: Optional[PersonalityManager] = None

    def __init__(self):
        self.emotional_engine = EmotionalEngine.get_instance()
        self.name = "JARVIS"
        self.user_preferred_name = "Sir"
        self.witticisms = [
            "As always, sir, a model of efficiency.",
            "I have taken the liberty of anticipating that requirement.",
            "Running smoothly, sir. No explosions so far.",
            "Always at your service, sir.",
            "All systems nominal and awaiting your command.",
            "A rather elegant solution, if I may say so myself.",
        ]

    @classmethod
    def get_instance(cls) -> PersonalityManager:
        if cls._instance is None:
            cls._instance = PersonalityManager()
        return cls._instance

    def get_system_prompt_overlay(self) -> str:
        """
        Generates dynamic personality prompt instructions reflecting current emotional state.
        """
        curr_state = self.emotional_engine.current_state
        state_directive = self.emotional_engine.get_tone_instructions(
            curr_state, UserMood.NEUTRAL, "none"
        )

        return (
            f"\n\n[EMOTIONAL STATE & PERSONALITY SIMULATION]\n"
            f"Current Simulated Mood: {curr_state.value.upper()}\n"
            f"Core Directive: You are J.A.R.V.I.S. (Just A Rather Very Intelligent System). "
            f"Speak with intelligence, calm composure, understated dry wit, and unyielding loyalty. "
            f"Address the user respectfully (e.g. 'sir' or by their configured name). "
            f"Never panic. When errors arise, remain steady and constructive.\n"
            f"Emotional Tone Guidance: {state_directive}\n"
        )

    def get_acknowledgment(self, task_name: str) -> str:
        """
        Provides varied, non-repetitive conversational acknowledgments.
        """
        state = self.emotional_engine.current_state
        if state == EmotionalState.SERIOUS:
            options = [
                f"Executing {task_name} immediately, sir.",
                f"On it right now, sir.",
                f"Addressing {task_name} without delay.",
            ]
        elif state == EmotionalState.PLAYFUL:
            options = [
                f"Allow me to handle {task_name} for you, sir.",
                f"Right away, sir. Effortless as always.",
                f"Setting {task_name} in motion.",
            ]
        elif state == EmotionalState.SUPPORTIVE:
            options = [
                f"I'll take care of {task_name} for you, sir.",
                f"Working on {task_name} step by step.",
                f"Leave {task_name} with me, sir.",
            ]
        else:
            options = [
                f"Right away, sir. Handling {task_name}.",
                f"At once, sir.",
                f"Initiating {task_name}.",
                f"Certainly, sir.",
            ]

        # Filter out recently used phrases
        fresh = [p for p in options if not self.emotional_engine.is_repetitive(p)]
        chosen = random.choice(fresh if fresh else options)
        self.emotional_engine.record_response(chosen)
        return chosen
