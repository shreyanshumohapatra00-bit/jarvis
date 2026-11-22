"""
Official WhatsApp Cloud Action for J.A.R.V.I.S.
Allows JARVIS to send official WhatsApp alerts and messages via Meta Cloud API.
Requires user confirmation before sending outbound messages.
"""
from __future__ import annotations

from modules.whatsapp_cloud import WhatsAppCloudService
from core import confirm as confirm_gate

_wa_service = WhatsAppCloudService.get_instance()

def whatsapp_cloud(parameters: dict, player=None) -> str:
    p = parameters or {}
    message = str(p.get("message", "")).strip()
    recipient = str(p.get("recipient", "")).strip()
    action = str(p.get("action", "send")).strip().lower()

    if not _wa_service.is_configured():
        msg = (
            "WhatsApp Cloud API is not configured, Sir. Please provide your "
            "WHATSAPP_CLOUD_ACCESS_TOKEN and WHATSAPP_PHONE_NUMBER_ID in the .env file."
        )
        if player and hasattr(player, "write_log"):
            player.write_log(f"SYS: {msg}")
        return msg

    target = recipient or _wa_service.default_recipient
    if not target:
        return "Please specify a recipient phone number (international format)."

    if not message:
        return "Please specify the message to send via WhatsApp."

    def _send_callable():
        res = _wa_service.send_text_message(message=message, recipient_phone=target)
        return f"WhatsApp message sent to {target}."

    confirm_msg = confirm_gate.request(
        key=f"wa_send_{target}",
        title=f"Send WhatsApp to {target}",
        detail=f"Message: {message[:140]}",
        run=_send_callable
    )
    return confirm_msg


TOOL = {
    "name": "whatsapp_cloud",
    "description": (
        "Send official WhatsApp message or notification via WhatsApp Business Cloud API. "
        "Requires explicit user confirmation before dispatching. "
        "Do NOT confuse with WhatsApp Desktop window control or WhatsApp voice calls."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "message": {"type": "STRING", "description": "Text message content to send."},
            "recipient": {"type": "STRING", "description": "Optional phone number in international format."}
        },
        "required": ["message"]
    },
    "handler": whatsapp_cloud,
    "tier": "core",
    "brief": "Send official WhatsApp messages using WhatsApp Business Cloud API."
}
