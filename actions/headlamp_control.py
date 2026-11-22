"""
J.A.R.V.I.S. Smart Armor Headlamp Voice Control Action.
Commands supported:
- "turn on my headlamp"
- "turn off my headlamp"
- "toggle my headlamp"
- "is my headlamp on?"
Sends commands to the local ESP32 bridge at http://127.0.0.1:8765/api/headlamp.
"""
from __future__ import annotations

import json
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

BRIDGE_HEADLAMP_URL = "http://127.0.0.1:8765/api/headlamp"
BRIDGE_SENSOR_URL = "http://127.0.0.1:8765/api/sensors"

def control_headlamp(action: str) -> dict:
    url = f"{BRIDGE_HEADLAMP_URL}?action={action}"
    req = Request(url, headers={"Accept": "application/json"})
    with urlopen(req, timeout=2.0) as resp:
        return json.loads(resp.read().decode("utf-8"))

def headlamp_control(parameters: dict, player=None) -> str:
    p = parameters or {}
    action = str(p.get("action", "toggle")).strip().lower()

    try:
        if action in ("status", "check", "query"):
            req = Request(BRIDGE_SENSOR_URL, headers={"Accept": "application/json"})
            with urlopen(req, timeout=1.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            sensor_data = data.get("data") or {}
            is_on = bool(sensor_data.get("headlamp_state"))
            status_text = "ON" if is_on else "OFF"
            return f"Sir, your armor headlamp is currently {status_text}."

        elif action in ("on", "activate", "turn_on"):
            res = control_headlamp("on")
            st = "ON" if res.get("headlamp_state", True) else "OFF"
            msg = f"Headlamp activated. State: {st}."
            if player and hasattr(player, "write_log"):
                player.write_log(f"JARVIS: {msg}")
            return f"Headlamp turned on, Sir."

        elif action in ("off", "deactivate", "turn_off"):
            res = control_headlamp("off")
            st = "OFF" if not res.get("headlamp_state", False) else "ON"
            msg = f"Headlamp deactivated. State: {st}."
            if player and hasattr(player, "write_log"):
                player.write_log(f"JARVIS: {msg}")
            return f"Headlamp turned off, Sir."

        elif action in ("toggle", "switch"):
            res = control_headlamp("toggle")
            st = "ON" if res.get("headlamp_state") else "OFF"
            return f"Headlamp toggled {st}, Sir."

        return "Supported actions: on, off, toggle, status."

    except Exception as e:
        return f"Could not communicate with the armor headlamp bridge: {e}. Ensure armor_serial_bridge.py is running."


TOOL = {
    "name": "headlamp_control",
    "description": (
        "Controls the physical smart armor headlamp on the ESP32. "
        "Use when user says 'turn on my headlamp', 'turn off my headlamp', "
        "'toggle my headlamp', or 'is my headlamp on?'. "
        "Sends hardware command to ESP32 via local serial bridge."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "enum": ["on", "off", "toggle", "status"],
                "description": "Action: 'on' to illuminate, 'off' to extinguish, 'toggle' to flip, 'status' to check."
            }
        },
        "required": ["action"]
    },
    "handler": headlamp_control,
    "tier": "core",
    "brief": "Control physical smart armor headlamp via local ESP32 bridge."
}
