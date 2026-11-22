"""
JARVIS Screen Understanding & Inspection Engine
Uses Windows UI Automation accessibility APIs, mss, and Pillow to inspect active
screen content, extract window hierarchies, and capture targeted regions.
"""
from __future__ import annotations

import platform
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

_IS_WINDOWS = platform.system() == "Windows"


class ScreenUnderstanding:
    _instance: Optional[ScreenUnderstanding] = None

    def __init__(self):
        pass

    @classmethod
    def get_instance(cls) -> ScreenUnderstanding:
        if cls._instance is None:
            cls._instance = ScreenUnderstanding()
        return cls._instance

    def inspect_active_window_elements(self) -> List[Dict[str, Any]]:
        """
        Inspect visible UI controls and text in the active foreground window
        using Windows UI Automation / pywinauto if available.
        """
        if not _IS_WINDOWS:
            return []

        elements: List[Dict[str, Any]] = []
        try:
            from pywinauto import Desktop
            top = Desktop(backend="uia").top_window()
            texts = top.texts()
            elements.append({
                "window_title": top.window_text(),
                "class_name": top.class_name(),
                "texts": [t for t in texts if t.strip()],
            })
        except Exception as e:
            elements.append({"error": str(e)})

        return elements

    def read_screen_summary(self) -> str:
        """Provides a natural language summary of what is currently on the user's screen."""
        from modules.windows_automation import WindowsAutomation
        win = WindowsAutomation.get_instance().get_active_window()
        elems = self.inspect_active_window_elements()
        
        title = win.get("title", "Unknown Window")
        proc = win.get("process_name", "unknown")

        extracted_text = ""
        if elems and "texts" in elems[0]:
            extracted_text = " | ".join(elems[0]["texts"][:10])

        summary = f"Active application: {proc} (Title: '{title}')."
        if extracted_text:
            summary += f" Visible UI elements: {extracted_text}"

        return summary
