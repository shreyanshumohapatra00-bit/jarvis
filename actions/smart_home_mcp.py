"""
Smart Home IoT Appliance Automation Controller Action for J.A.R.V.I.S.
Integrates the smart home service and IoT device providers from Jarvis.
"""
from __future__ import annotations
from smart_home.service import SmartHomeService

_smart_home_service = None

def _get_sh():
    global _smart_home_service
    if _smart_home_service is None:
        _smart_home_service = SmartHomeService()
    return _smart_home_service

def smart_home_control(parameters: dict, player=None, speak=None) -> str:
    params = parameters or {}
    cmd = params.get("command", "") or params.get("device_command", "") or params.get("text", "")
    if not cmd:
        return "Please specify a smart home command, e.g. 'turn on living room light' or 'set ac to 22'."
    
    sh = _get_sh()
    try:
        res = sh.execute_command(cmd)
        return res or f"Smart home command executed: {cmd}"
    except Exception as e:
        return f"Smart home automation error: {e}"

TOOL = {
    "name": "smart_home_control",
    "description": (
        "Controls smart home IoT devices: lights, smart plugs, air conditioners, fans, switches, and scenes. "
        "Accepts natural commands: 'turn on bedroom light', 'switch off fan', 'set ac to 24 degrees'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "command": {"type": "STRING", "description": "Natural language smart home command, e.g. 'turn off the fan'"}
        },
        "required": ["command"]
    },
    "handler": smart_home_control,
    "tier": "core",
    "brief": "Control smart home lights, plugs, fans, and appliances."
}
