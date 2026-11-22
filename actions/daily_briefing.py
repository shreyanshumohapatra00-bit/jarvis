"""
Morning Briefing Action for J.A.R.V.I.S.
Provides:
- Comprehensive daily briefing on request
- Calendar events + email metadata + weather + reminders
- Desktop alert and spoken summary
"""
from __future__ import annotations

from modules.morning_briefing import MorningBriefingManager

_briefing_mgr = MorningBriefingManager()

def daily_briefing(parameters: dict, player=None) -> str:
    spoken = _briefing_mgr.dispatch_briefing(player=player)
    if player and hasattr(player, "show_content"):
        player.show_content("DAILY BRIEFING", spoken)
    return spoken


TOOL = {
    "name": "daily_briefing",
    "description": (
        "Delivers the morning daily briefing. "
        "Includes today's calendar schedule, important unread email metadata, "
        "today's reminders, weather conditions, and active notifications. "
        "Supports desktop alerts, voice readout, and optional phone/WhatsApp delivery."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {},
        "required": []
    },
    "handler": daily_briefing,
    "tier": "core",
    "brief": "Deliver daily morning briefing containing calendar, email, reminders, and weather."
}
