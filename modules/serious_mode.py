"""
Module 17: SERIOUS MODE Theme/State Switcher & Red Reactive Face/Reactor Tint
"""

class SeriousModeManager:
    def __init__(self, gui_tint_callback=None):
        self.active = False
        self.gui_tint_callback = gui_tint_callback

    def activate(self):
        self.active = True
        config = {
            "mode": "SERIOUS",
            "reactor_color": "#FF0000",      # Pure Bright Red for Reactor / Core
            "face_color": "#8B0000",         # Deep Crimson Red for Face/GUI Avatar
            "status_glow": "RED_ALERT",
            "voice_pitch_shift": "SERIOUS_LOW",
            "focus_level": "MAXIMUM"
        }
        if self.gui_tint_callback:
            self.gui_tint_callback(config)
        return config

    def deactivate(self):
        self.active = False
        config = {
            "mode": "NORMAL",
            "reactor_color": "#00E5FF",      # Original Cyan / Blue Arc Reactor
            "face_color": "#00BFFF",         # Standard Cyan GUI Accent
            "status_glow": "NORMAL_CYAN",
            "voice_pitch_shift": "DEFAULT",
            "focus_level": "BALANCED"
        }
        if self.gui_tint_callback:
            self.gui_tint_callback(config)
        return config
