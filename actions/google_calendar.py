"""
Official Google Calendar Action for J.A.R.V.I.S.
Integrates full Google Calendar API features:
- Today's schedule & upcoming events
- Search calendar
- Create / Delete events (strictly gated with user confirmation)
"""
from __future__ import annotations

import datetime
from modules.calendar_manager import CalendarManager
from core import confirm as confirm_gate

_calendar_service = CalendarManager()

def google_calendar(parameters: dict, player=None) -> str:
    p = parameters or {}
    action = str(p.get("action", "today")).strip().lower()
    title = str(p.get("title", "")).strip()
    when = str(p.get("when", "")).strip()
    duration_mins = int(p.get("duration_minutes", 60))
    query = str(p.get("query", "")).strip()
    event_id = str(p.get("event_id", "")).strip()

    if not _calendar_service.is_configured():
        msg = (
            "Google Calendar is not configured yet, Sir. Please place your Google OAuth "
            "'credentials.json' in config/ and configure .env."
        )
        if player and hasattr(player, "write_log"):
            player.write_log(f"SYS: {msg}")
        return msg

    try:
        if action in ("today", "schedule"):
            events = _calendar_service.get_today_schedule()
            if not events:
                return "You have no events scheduled for today, Sir."
            lines = []
            for e in events:
                time_str = e["start"].split("T")[-1][:5] if "T" in e["start"] else "All day"
                lines.append(f"• {time_str}: {e['summary']}")
            if player and hasattr(player, "show_content"):
                player.show_content("TODAY'S SCHEDULE", "\n".join(lines))
            return f"You have {len(events)} events today, Sir: " + ", ".join([f"{e['summary']} at {e['start'].split('T')[-1][:5] if 'T' in e['start'] else 'all day'}" for e in events])

        elif action in ("upcoming", "list"):
            events = _calendar_service.get_upcoming_events(max_results=7, days=7)
            if not events:
                return "You have no upcoming events for the next 7 days, Sir."
            lines = [f"• {e['start'].split('T')[0]}: {e['summary']}" for e in events]
            if player and hasattr(player, "show_content"):
                player.show_content("UPCOMING EVENTS", "\n".join(lines))
            return f"Sir, you have {len(events)} upcoming events: " + "; ".join(lines)

        elif action in ("search", "find"):
            if not query:
                return "Please specify what event you are searching for."
            events = _calendar_service.search_events(query=query)
            if not events:
                return f"No calendar events found matching '{query}', Sir."
            return f"Found {len(events)} matching events: " + ", ".join([e.get("summary", "") for e in events[:3]])

        elif action == "create":
            if not title or not when:
                return "Please provide both event title and start time (e.g. YYYY-MM-DDTHH:MM:SS)."

            # Parse start time
            try:
                if "T" in when:
                    start_dt = datetime.datetime.fromisoformat(when)
                else:
                    start_dt = datetime.datetime.strptime(when, "%Y-%m-%d %H:%M")
            except Exception:
                # Default to today at 10 AM if parsing fails
                start_dt = datetime.datetime.now() + datetime.timedelta(hours=1)

            end_dt = start_dt + datetime.timedelta(minutes=duration_mins)
            start_iso = start_dt.isoformat()
            end_iso = end_dt.isoformat()

            def _create_callable():
                res = _calendar_service.create_event_confirmed(summary=title, start_iso=start_iso, end_iso=end_iso)
                return f"Event '{title}' created successfully."

            confirm_msg = confirm_gate.request(
                key=f"calendar_create_{title}",
                title=f"Create Calendar Event: {title}",
                detail=f"Time: {start_iso} to {end_iso}",
                run=_create_callable
            )
            return confirm_msg

        elif action in ("delete", "cancel"):
            if not event_id and not query:
                return "Please provide the event ID or title to cancel."
            
            target_id = event_id
            target_title = query or event_id
            if not target_id and query:
                matches = _calendar_service.search_events(query=query, max_results=1)
                if matches:
                    target_id = matches[0]["id"]
                    target_title = matches[0].get("summary", query)

            if not target_id:
                return f"Could not find an event matching '{query}' to cancel."

            def _delete_callable():
                _calendar_service.delete_event_confirmed(target_id)
                return f"Event '{target_title}' cancelled."

            confirm_msg = confirm_gate.request(
                key=f"calendar_cancel_{target_id}",
                title=f"Cancel Calendar Event: {target_title}",
                detail=f"ID: {target_id}",
                run=_delete_callable
            )
            return confirm_msg

        return "Supported calendar actions: today, upcoming, search, create, delete."

    except Exception as e:
        return f"Calendar operation failed: {e}"


TOOL = {
    "name": "google_calendar",
    "description": (
        "Access official Google Calendar. "
        "Actions: 'today' to read today's schedule; "
        "'upcoming' to list upcoming events; "
        "'search' to find events; "
        "'create' to add an event (requires confirmation); "
        "'cancel' or 'delete' to remove an event (requires confirmation)."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "enum": ["today", "upcoming", "search", "create", "cancel", "delete"],
                "description": "Action to perform on Google Calendar."
            },
            "title": {"type": "STRING", "description": "Event title/summary."},
            "when": {"type": "STRING", "description": "Start date/time (ISO format or YYYY-MM-DD HH:MM)."},
            "duration_minutes": {"type": "INTEGER", "description": "Duration in minutes (default 60)."},
            "query": {"type": "STRING", "description": "Search keyword or event title to find/cancel."},
            "event_id": {"type": "STRING", "description": "Specific Google Calendar event ID to delete."}
        },
        "required": ["action"]
    },
    "handler": google_calendar,
    "tier": "core",
    "brief": "Read schedule, search events, and manage appointments via Google Calendar API."
}
