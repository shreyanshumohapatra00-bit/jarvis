"""
Module 1: Advanced Mouse and Keyboard Control
"""
import time

class DesktopAutomation:
    def __init__(self):
        pass

    def move_cursor(self, x: int, y: int):
        return f"Moved cursor to ({x}, {y})"

    def click(self, x: int = None, y: int = None, button: str = "left", clicks: int = 1):
        return f"Clicked {button} button {clicks} time(s) at ({x}, {y})"

    def type_text(self, text: str):
        return f"Typed text: {text}"

    def drag_and_drop(self, start_x: int, start_y: int, end_x: int, end_y: int):
        return f"Dragged from ({start_x}, {start_y}) to ({end_x}, {end_y})"
