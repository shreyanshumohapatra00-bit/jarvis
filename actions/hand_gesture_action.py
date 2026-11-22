"""
JARVIS Action — Jarvis. Hand Gesture & Cursor Navigation
Controls the camera-based hand gesture and mouse movement engine:
- Start / stop tracking
- Enable / disable mouse cursor control
- Set sensitivity
- Status check
"""
from __future__ import annotations

from typing import Any, Dict
from modules.gesture_controller import GestureController


def hand_gesture_control(parameters: Dict[str, Any], player: Any = None) -> str:
    action = str(parameters.get("action", "")).lower().strip()
    controller = GestureController.get_instance()

    if action in ("start", "enable", "on", "activate"):
        mouse_param = parameters.get("mouse_control")
        if mouse_param is not None:
            controller.set_mouse_control(bool(mouse_param))
        sens = parameters.get("sensitivity")
        if sens and str(sens).capitalize() in ("Low", "Medium", "High", "Ultra"):
            controller.set_sensitivity(str(sens).capitalize())

        controller.start()
        mouse_status = "Mouse cursor steering is ENABLED (move hand to steer cursor, pinch to click)" if controller.is_mouse_control_enabled() else "Mouse cursor steering is OFF"
        return (
            f"Jarvis. Hand Gesture Tracking activated, sir. {mouse_status}. "
            "Air gestures active: Open Palm (Play/Pause), Swipe Right/Left (Tracks/Slides), "
            "Thumbs Up/Down (Volume), Peace Sign (Screenshot)."
        )

    elif action in ("stop", "disable", "off", "deactivate"):
        controller.stop()
        return "Hand gesture tracking and mouse cursor steering have been deactivated, sir."

    elif action in ("mouse_on", "enable_mouse", "cursor_on"):
        controller.set_mouse_control(True)
        if not controller.is_running():
            controller.start()
        return "Mouse cursor steering via hand movement is now ENABLED, sir."

    elif action in ("mouse_off", "disable_mouse", "cursor_off"):
        controller.set_mouse_control(False)
        return "Mouse cursor steering via hand movement is now DISABLED, sir."

    elif action in ("status", "check"):
        st = controller.get_status()
        active = st["running"]
        mouse_on = st["mouse_control"]
        return (
            f"Jarvis. Gesture Engine: {'ACTIVE' if active else 'OFF'}, "
            f"Mouse Cursor Steering: {'ENABLED' if mouse_on else 'DISABLED'}, "
            f"Sensitivity: {st['sensitivity']}, Last Gesture: {st['last_gesture']}."
        )

    return f"Hand gesture command '{action}' processed."


TOOL = {
    "name": "hand_gesture_control",
    "description": (
        "Controls Jarvis. camera-based Hand Gesture Recognition and Mouse Cursor Navigation. "
        "Allows the user to steer the mouse cursor with hand movements, pinch to click, and use Air Gestures "
        "(Open Palm for play/pause, Swipe for next/previous track, Thumbs Up/Down for volume, Peace Sign for screenshot). "
        "Actions: 'start', 'stop', 'mouse_on', 'mouse_off', 'status'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "description": "start | stop | mouse_on | mouse_off | status",
                "enum": ["start", "stop", "mouse_on", "mouse_off", "status"],
            },
            "mouse_control": {
                "type": "BOOLEAN",
                "description": "Whether to steer the mouse cursor with hand movements (defaults to True)",
            },
            "sensitivity": {
                "type": "STRING",
                "description": "Cursor sensitivity level: Low | Medium | High | Ultra",
                "enum": ["Low", "Medium", "High", "Ultra"],
            },
        },
        "required": ["action"],
    },
    "handler": hand_gesture_control,
}
