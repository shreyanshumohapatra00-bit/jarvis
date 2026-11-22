"""
JARVIS Action — Floating Watermark HUD Control
Allows voice control to show, hide, toggle, or locate the Arc-Reactor Floating Watermark HUD.
"""
from __future__ import annotations

from typing import Any, Dict


def watermark_control(parameters: Dict[str, Any], player: Any = None) -> str:
    action = str(parameters.get("action", "show")).lower().strip()

    if player and hasattr(player, "_win") and hasattr(player._win, "_toggle_watermark"):
        win = player._win
        if action in ("show", "enable", "on", "where"):
            if not getattr(win, "_watermark", None) or not win._watermark.isVisible():
                win._toggle_watermark()
            return "The Arc-Reactor Floating Watermark HUD is active and visible on your screen, sir."
        elif action in ("hide", "disable", "off"):
            if getattr(win, "_watermark", None) and win._watermark.isVisible():
                win._toggle_watermark()
            return "Floating Watermark HUD hidden, sir."
        elif action in ("toggle",):
            win._toggle_watermark()
            vis = getattr(win, "_watermark", None) and win._watermark.isVisible()
            return f"Floating Watermark HUD is now {'visible' if vis else 'hidden'}, sir."

    return "Floating Watermark HUD command processed."


TOOL = {
    "name": "watermark_control",
    "description": (
        "Controls the Arc-Reactor Holographic Floating Watermark HUD companion. "
        "Use when user asks 'where is the watermark', 'show the watermark', 'hide the watermark', "
        "or 'toggle the floating HUD'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "description": "show | hide | toggle | where",
                "enum": ["show", "hide", "toggle", "where"],
            },
        },
        "required": ["action"],
    },
    "handler": watermark_control,
}
