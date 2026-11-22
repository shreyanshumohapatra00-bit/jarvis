"""
JARVIS Plugin — Cinematic Sound Activation & Audio Effects Controller
Provides voice control and settings for JARVIS sci-fi acoustic sound effects:
- Sound activation toggle (turn on / off sound effects)
- Sound volume control
- Test trigger specific sound effects (whoosh, chirp, mission_complete, listening_start/stop)
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

PLUGIN = {
    "name": "sound_effects",
    "description": (
        "Controls JARVIS holographic sound effects and sci-fi audio cues. "
        "Allows turning sound effects ON or OFF, setting audio volume, or playing specific sound effects "
        "(deploy whoosh, telemetry chirp, mission complete, listening start/stop). "
        "Trigger with: 'enable sound effects', 'turn on sounds', 'disable sounds', 'set sound volume', 'play mission complete sound'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "enum": ["on", "off", "toggle", "set_volume", "play", "status"],
                "description": "Sound action: 'on', 'off', 'toggle', 'set_volume', 'play', or 'status'",
            },
            "volume": {
                "type": "INTEGER",
                "description": "Sound effects volume percentage (0 to 100)",
            },
            "sound_name": {
                "type": "STRING",
                "enum": ["deploy_whoosh", "telemetry_chirp", "mission_complete", "listening_start", "listening_stop"],
                "description": "Name of the sound effect to preview/play",
            },
        },
        "required": ["action"],
    },
}


def run(parameters: Optional[Dict[str, Any]] = None, player: Any = None, session_memory: Any = None) -> str:
    params = parameters or {}
    action = str(params.get("action", "status")).lower().strip()

    try:
        from modules.sound_manager import SoundManager
        sm = SoundManager.instance()
    except Exception as e:
        return f"Sound subsystem notice: {e}"

    if action in ("on", "enable", "activate"):
        sm.enabled = True
        sm.play_mission_complete()
        return "Holographic sound effects are now ENABLED, sir."

    elif action in ("off", "disable", "deactivate"):
        sm.enabled = False
        return "Holographic sound effects are now DISABLED, sir."

    elif action == "toggle":
        sm.enabled = not sm.enabled
        st = "ENABLED" if sm.enabled else "DISABLED"
        if sm.enabled:
            sm.play_telemetry_chirp()
        return f"Holographic sound effects are now {st}, sir."

    elif action == "set_volume":
        vol = params.get("volume")
        if vol is not None:
            pct = max(0, min(100, int(vol)))
            sm.set_volume_percent(pct)
            sm.play_telemetry_chirp()
            return f"Sound effects volume set to {pct}%, sir."
        return f"Current sound effects volume is {sm.get_volume_percent()}%, sir."

    elif action == "play":
        s_name = str(params.get("sound_name", "mission_complete")).lower().strip()
        if s_name == "deploy_whoosh":
            sm.play_deploy_whoosh()
        elif s_name == "telemetry_chirp":
            sm.play_telemetry_chirp()
        elif s_name == "mission_complete":
            sm.play_mission_complete()
        elif s_name == "listening_start":
            sm.play_listening_start()
        elif s_name == "listening_stop":
            sm.play_listening_stop()
        else:
            sm.play_mission_complete()
        return f"Sound effect '{s_name}' executed, sir."

    elif action == "status":
        st = "ENABLED" if sm.enabled else "DISABLED"
        vol = sm.get_volume_percent()
        return f"Sound Effects System: {st} • Volume: {vol}%"

    return f"Sound action '{action}' processed."
