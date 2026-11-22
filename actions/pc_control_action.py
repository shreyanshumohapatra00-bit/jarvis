"""
JARVIS Action — Complete Windows PC Control
Handles system volume, display brightness, screen lock, screenshots,
process reporting, and file search.
"""
from __future__ import annotations

from typing import Any, Dict
from modules.windows_automation import WindowsAutomation
from modules.pc_controller import PCController


def pc_automation_handler(parameters: Dict[str, Any], player: Any = None) -> str:
    action = str(parameters.get("action", "")).lower().strip()
    value = parameters.get("value")
    win_auto = WindowsAutomation.get_instance()
    pc_ctrl = PCController.get_instance()

    if action in ("volume_set", "set_volume"):
        vol = int(value or 50)
        return win_auto.set_volume(vol)

    elif action in ("volume_up", "increase_volume"):
        return win_auto.change_volume_relative(10)

    elif action in ("volume_down", "decrease_volume"):
        return win_auto.change_volume_relative(-10)

    elif action in ("mute", "toggle_mute"):
        return win_auto.media_control("mute")

    elif action in ("media_play_pause", "play_pause", "toggle_music"):
        return win_auto.media_control("play_pause")

    elif action in ("media_next", "next_track"):
        return win_auto.media_control("next")

    elif action in ("media_prev", "previous_track"):
        return win_auto.media_control("previous")

    elif action in ("set_brightness", "brightness"):
        val = int(value or 75)
        return win_auto.set_brightness(val)

    elif action in ("lock_pc", "lock_computer", "lock_workstation"):
        return win_auto.lock_workstation()

    elif action in ("screenshot", "take_screenshot"):
        return win_auto.take_screenshot()

    elif action in ("system_report", "hardware_status", "performance"):
        return win_auto.format_system_report()

    elif action in ("organize_downloads", "clean_downloads"):
        counts = pc_ctrl.organize_downloads()
        summary = ", ".join([f"{k}: {v}" for k, v in counts.items() if v > 0])
        return f"Downloads organized: {summary or 'No files moved'}."

    elif action in ("search_files", "find_files"):
        query = str(value or parameters.get("query", ""))
        matches = pc_ctrl.search_files(query, max_results=10)
        if not matches:
            return f"No files found matching '{query}'."
        lines = [f"{m['name']} ({m['size_kb']} KB) in {m['path']}" for m in matches[:5]]
        return "Found files:\n" + "\n".join(lines)

    return f"Executed PC automation action: {action}"


TOOL = {
    "name": "pc_control_engine",
    "description": (
        "Controls Windows PC operations directly: adjust volume, control media playback, "
        "manage brightness, lock workstation, take screenshots, check system performance "
        "telemetry, organize downloads, and search files across disk."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "description": "volume_set | volume_up | volume_down | mute | media_play_pause | media_next | media_prev | set_brightness | lock_pc | screenshot | system_report | organize_downloads | search_files",
                "enum": [
                    "volume_set", "volume_up", "volume_down", "mute",
                    "media_play_pause", "media_next", "media_prev",
                    "set_brightness", "lock_pc", "screenshot",
                    "system_report", "organize_downloads", "search_files"
                ],
            },
            "value": {
                "type": "STRING",
                "description": "Optional numeric value (e.g. '80' for volume/brightness) or search term for search_files.",
            },
        },
        "required": ["action"],
    },
    "handler": pc_automation_handler,
}
