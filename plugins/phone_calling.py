"""
JARVIS Plugin: Real Phone Calling via Twilio.
Enables real voice calls to the user's authorized phone number.
Requires explicit user confirmation before initiating outbound calls.
"""
from __future__ import annotations

from modules.voice_call_manager import VoiceCallManager
from core import confirm as confirm_gate

_call_mgr = VoiceCallManager.get_instance()

PLUGIN = {
    "name": "phone_calling",
    "description": (
        "Initiate a REAL outbound phone call or voice alert to the user's phone. "
        "Supports Free CallMeBot gateway, custom webhooks, or Twilio. "
        "Use for: 'call my phone', 'make a phone call to me', 'ring my phone'. "
        "Requires confirmation before dialing. Do NOT confuse with WhatsApp text chat or desktop notifications."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "message": {
                "type": "STRING",
                "description": "Spoken message to be read aloud when the user answers the phone call."
            },
            "phone_number": {
                "type": "STRING",
                "description": "Optional destination phone number (defaults to authorized number from .env)."
            }
        },
        "required": []
    }
}

def run(parameters: dict, player=None, session_memory=None) -> str:
    message = str(parameters.get("message", "This is Jarvis calling your phone with an authorized notification.")).strip()
    phone = str(parameters.get("phone_number", "")).strip()

    if not _call_mgr.is_configured():
        msg = (
            "Phone calling is not configured yet, Sir. You can use the free CallMeBot gateway "
            "or set your credentials in the .env file."
        )
        if player and hasattr(player, "write_log"):
            player.write_log(f"SYS: {msg}")
        return msg

    target = phone or _call_mgr.default_to_number or "your registered phone"

    def _dial_callable():
        res = _call_mgr.initiate_call(to_number=phone, message_text=message)
        return f"Phone call initiated to {target} (SID: {res.get('sid')})."

    confirm_msg = confirm_gate.request(
        key=f"phone_call_{target}",
        title=f"Call Phone: {target}",
        detail=f"Message: {message}",
        run=_dial_callable
    )
    return confirm_msg
