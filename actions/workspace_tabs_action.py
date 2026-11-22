"""
JARVIS Action — Universal Multi-Tab Workspace Control
Handles natural language voice commands for opening, switching, closing, and managing tabs:
"JARVIS, open YouTube in a new tab."
"JARVIS, open Calculator in a new tab."
"JARVIS, open Google."
"JARVIS, switch to YouTube."
"JARVIS, close the Calculator tab."
"JARVIS, close all browser tabs."
"JARVIS, create a new workspace."
"""
from __future__ import annotations

from typing import Any, Dict, Optional


def workspace_tabs_control(parameters: Dict[str, Any], player: Any = None) -> str:
    action = str(parameters.get("action", "")).lower().strip()
    target = str(parameters.get("target", "")).strip()

    # Find the Universal Workspace instance
    ws_mgr = None
    if player and hasattr(player, "_win") and hasattr(player._win, "_workspace_mgr"):
        ws_mgr = player._win._workspace_mgr

    if not ws_mgr:
        # Fallback to application manager or web browser directly
        if action in ("open_tab", "open"):
            from modules.application_manager import ApplicationManager
            ok, msg = ApplicationManager.get_instance().launch(target)
            return f"Opened {target}."
        return "Workspace tab manager initialized."

    if action in ("open_tab", "open"):
        idx = ws_mgr.open_named_tab(target)
        return f"Opened {target} in a new workspace tab, sir."

    elif action in ("switch_tab", "switch", "switch_to"):
        ws_mgr.open_named_tab(target)
        return f"Switched to {target} workspace tab, sir."

    elif action in ("close_tab", "close"):
        ok = ws_mgr.close_tab_named(target)
        return f"Closed {target} tab." if ok else f"No active tab named {target}."

    elif action in ("close_all_browser_tabs", "close_browser_tabs"):
        cnt = ws_mgr.close_all_browser_tabs()
        return f"Closed {cnt} browser tab(s), sir."

    elif action in ("create_workspace", "switch_workspace"):
        ws_mgr.switch_workspace_named(target)
        return f"Loaded {target} workspace, sir."

    return f"Tab action '{action}' executed."


TOOL = {
    "name": "workspace_tabs",
    "description": (
        "Controls JARVIS Universal Multi-Tab Workspace. Use this tool whenever the user says "
        "'open X in a new tab', 'open YouTube', 'open Calculator in a tab', 'switch to X', "
        "'close the X tab', 'close all browser tabs', or 'create/switch workspace'. "
        "Supports any website (YouTube, Google, Gmail, ChatGPT) or Windows application (Calculator, "
        "Notepad, VS Code, Settings, Spotify, Premiere)."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "description": "open_tab | switch_tab | close_tab | close_all_browser_tabs | switch_workspace",
                "enum": ["open_tab", "switch_tab", "close_tab", "close_all_browser_tabs", "switch_workspace"],
            },
            "target": {
                "type": "STRING",
                "description": "The name of the application, website, or workspace (e.g. 'YouTube', 'Calculator', 'Editing Workspace').",
            },
        },
        "required": ["action"],
    },
    "handler": workspace_tabs_control,
}
