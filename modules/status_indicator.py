"""
Module 7: Dynamic Bottom Status Icon
"""
class StatusIndicator:
    def __init__(self):
        self.current_state = "IDLE"

    def set_status(self, state: str):
        self.current_state = state
        return f"Status updated: {self.current_state}"
