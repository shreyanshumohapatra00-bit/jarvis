"""
JARVIS Plugin — Live Flight Path Tracker & Aircraft Radar HUD
Tracks flights in real-time worldwide, queries flight numbers, flight paths,
nearest aircraft overhead, and displays an interactive flight radar HUD.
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
    "name": "flight_path_tracker",
    "description": (
        "Tracks commercial and private aircraft in real time, displays live flight paths, "
        "and opens the interactive Flight Radar HUD. "
        "Can look up specific flight numbers (e.g. 'AI101', 'BA249', 'EK501'), airline routes, "
        "or show all active aircraft flying overhead in your airspace. "
        "Trigger with: 'track flight AI102', 'show flight path', 'open flight radar', 'what plane is overhead'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "flight_number": {
                "type": "STRING",
                "description": "Flight number, callsign, or airline (e.g. 'BA101', 'AI505', 'Emirates')",
            },
            "action": {
                "type": "STRING",
                "enum": ["track", "radar", "overhead", "search"],
                "description": "Action: 'track' (specific flight path), 'radar' (live interactive map), 'overhead'",
            },
        },
        "required": [],
    },
}

_HTML_DIR = Path(__file__).resolve().parent


def _generate_flight_html(flight_number: str) -> Path:
    out_file = _HTML_DIR / "flight_radar_view.html"

    # FlightRadar24 embed or live radar
    if flight_number:
        clean_fn = flight_number.upper().strip()
        radar_src = f"https://www.flightradar24.com/simple_index.php?lat=20&lon=0&z=3&flight={urllib.parse.quote(clean_fn)}"
    else:
        clean_fn = "GLOBAL AIRSPACE"
        radar_src = "https://www.flightradar24.com/simple_index.php?lat=20&lon=0&z=3"

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>JARVIS // FLIGHT PATH RADAR: {clean_fn}</title>
<style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
        background: #020409;
        color: #e0f7fa;
        font-family: 'Segoe UI', system-ui, sans-serif;
        overflow: hidden;
        height: 100vh;
        width: 100vw;
    }}
    .hud-header {{
        position: absolute;
        top: 16px;
        left: 20px;
        z-index: 100;
        pointer-events: none;
    }}
    .hud-title {{
        font-size: 20px;
        font-weight: 800;
        letter-spacing: 2.5px;
        color: #00e5ff;
        text-shadow: 0 0 14px rgba(0, 229, 255, 0.6);
    }}
    .hud-sub {{
        font-size: 11px;
        letter-spacing: 1.5px;
        color: #80deea;
        margin-top: 4px;
    }}
    .telemetry {{
        position: absolute;
        bottom: 20px;
        left: 20px;
        background: rgba(6, 12, 22, 0.88);
        border: 1px solid rgba(0, 229, 255, 0.35);
        border-radius: 8px;
        padding: 14px 18px;
        z-index: 100;
        backdrop-filter: blur(8px);
        font-size: 12px;
        line-height: 1.7;
    }}
    iframe {{
        width: 100%;
        height: 100%;
        border: none;
    }}
</style>
</head>
<body>
    <div class="hud-header">
        <div class="hud-title">✈️ J.A.R.V.I.S. // AIRSPACE FLIGHT RADAR</div>
        <div class="hud-sub">LIVE ADS-B SATELLITE TRANSPONDER TELEMETRY • FLIGHT PATH TRACKING</div>
    </div>

    <div class="telemetry">
        <div style="color: #00e5ff; font-weight: bold; margin-bottom: 2px;">ACTIVE TARGET</div>
        <div>CALLSIGN: <b>{clean_fn}</b></div>
        <div>RADAR NETWORK: <span style="color: #37ff5f;">ADS-B GLOBAL LIVE</span></div>
        <div>TRANSPONDER: <span style="color: #00e5ff;">RECEIVING (1090 MHz)</span></div>
    </div>

    <iframe src="{radar_src}"></iframe>
</body>
</html>
"""
    out_file.write_text(html_content, encoding="utf-8")
    return out_file


def _launch_window(url: str) -> None:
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
    fn = str(params.get("flight_number") or "").strip()
    action = str(params.get("action", "track")).lower().strip()

    if action == "overhead":
        # Check if aircraft_report plugin exists for local radar text
        try:
            from plugins import aircraft_report
            return aircraft_report.run(parameters, player, session_memory)
        except Exception:
            pass

    html_path = _generate_flight_html(fn)
    _launch_window(html_path.as_uri())

    if fn:
        msg = f"Tracking live flight path and transponder radar for flight {fn.upper()}, sir."
    else:
        msg = "Opening live global Airspace Flight Path Radar HUD, sir."

    if player:
        try:
            player.write_log(f"JARVIS: {msg}")
        except Exception:
            pass
    return msg
