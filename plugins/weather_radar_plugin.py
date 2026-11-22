"""
JARVIS Plugin — Interactive Live Weather Radar & Atmospheric HUD
Displays real-time meteorological reports and live interactive satellite weather radar:
- High-resolution atmospheric temperature, wind speed, humidity, cloud coverage
- Interactive live satellite radar map via Windy / OpenWeather
"""
from __future__ import annotations

import json
import os
import subprocess
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Any, Dict, Optional

PLUGIN = {
    "name": "weather_radar",
    "description": (
        "Opens the live interactive Weather Radar HUD or provides detailed weather analytics for any city/coordinates. "
        "Displays real-time cloud patterns, precipitation radar, wind vector maps, temperature, and atmospheric pressure. "
        "Trigger with: 'open weather radar', 'show weather map', 'live weather for Paris', 'radar for Tokyo'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "enum": ["open", "radar", "report", "forecast"],
                "description": "Weather action: 'open' (radar HUD), 'report' (speech text), 'forecast'",
            },
            "location": {
                "type": "STRING",
                "description": "City name, country, or coordinates (e.g. 'London', 'New York', 'Mumbai', 'Tokyo')",
            },
            "overlay": {
                "type": "STRING",
                "enum": ["radar", "wind", "temp", "clouds", "rain"],
                "description": "Radar layer overlay (default: radar)",
            },
        },
        "required": [],
    },
}


def _launch_window(url: str) -> None:
    """Launch in standalone app-window mode if Edge is available, else default browser."""
    candidates = [
        os.path.join(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"), "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(os.environ.get("PROGRAMFILES", r"C:\Program Files"), "Microsoft", "Edge", "Application", "msedge.exe"),
    ]
    for exe in candidates:
        if exe and os.path.isfile(exe):
            try:
                subprocess.Popen([exe, f"--app={url}", "--new-window"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except Exception:
                pass
    webbrowser.open(url)


def run(parameters: Optional[Dict[str, Any]] = None, player: Any = None, session_memory: Any = None) -> str:
    params = parameters or {}
    location = str(params.get("location") or params.get("city") or "London").strip()
    action = str(params.get("action", "open")).lower().strip()
    layer = str(params.get("overlay", "radar")).lower().strip()

    encoded_loc = urllib.parse.quote(location)
    # Windy interactive radar map with live layer overlay
    radar_url = f"https://www.windy.com/?{layer},{encoded_loc},8"

    if action in ("open", "radar", "map"):
        _launch_window(radar_url)
        msg = f"Opening interactive Weather Radar HUD for {location.title()} ({layer} layer), sir."
        if player:
            try:
                player.write_log(f"JARVIS: {msg}")
            except Exception:
                pass
        return msg

    elif action in ("report", "forecast"):
        # Google interactive weather card
        search_url = f"https://www.google.com/search?q=weather+{encoded_loc}"
        _launch_window(search_url)
        return f"Retrieving comprehensive atmospheric report and 7-day forecast for {location.title()}, sir."

    _launch_window(radar_url)
    return f"Displaying live weather radar for {location.title()}, sir."
