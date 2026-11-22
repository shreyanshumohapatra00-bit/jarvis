"""
Module 5 & 19: ESP32 Headlamp, Camera, SOS & USB Management
Upgraded to support real serial / local bridge headlamp switching,
status query, and independent physical SOS button handling.
"""
from __future__ import annotations

import json
from urllib.request import Request, urlopen
from typing import Optional, Callable

BRIDGE_URL = "http://127.0.0.1:8765"

class ESP32Controller:
    def __init__(self, port="com9", baud_rate=115200, sos_callback: Optional[Callable] = None):
        self.port = port
        self.baud_rate = baud_rate
        self.sos_callback = sos_callback
        self.is_connected = False

    def get_status(self) -> dict:
        try:
            req = Request(f"{BRIDGE_URL}/api/sensors", headers={"Accept": "application/json"})
            with urlopen(req, timeout=1.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            self.is_connected = bool(data.get("connected"))
            return data.get("data") or {}
        except Exception:
            self.is_connected = False
            return {}

    def set_headlamp(self, turn_on: bool) -> str:
        action = "on" if turn_on else "off"
        try:
            req = Request(f"{BRIDGE_URL}/api/headlamp?action={action}", headers={"Accept": "application/json"})
            with urlopen(req, timeout=2.0) as resp:
                res = json.loads(resp.read().decode("utf-8"))
            st = "ON" if res.get("headlamp_state") else "OFF"
            return f"Headlamp state set to {st}"
        except Exception as e:
            return f"Headlamp command failed: {e}"

    def toggle_headlamp(self) -> str:
        try:
            req = Request(f"{BRIDGE_URL}/api/headlamp?action=toggle", headers={"Accept": "application/json"})
            with urlopen(req, timeout=2.0) as resp:
                res = json.loads(resp.read().decode("utf-8"))
            st = "ON" if res.get("headlamp_state") else "OFF"
            return f"Headlamp toggled to {st}"
        except Exception as e:
            return f"Headlamp toggle failed: {e}"
