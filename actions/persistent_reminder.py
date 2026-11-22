"""
Advanced Persistent Reminder Action for J.A.R.V.I.S.
Preserves existing reminder action while upgrading to SQLite persistence,
recurrence (daily/weekly/monthly), spoken alerts, snoozing, and listing.
"""
from __future__ import annotations

import datetime
from modules.reminder_system import PersistentReminderManager

_mgr = PersistentReminderManager.get_instance()
_mgr.start_background_checker()

def reminder_control(parameters: dict, player=None, speak=None) -> str:
    p = parameters or {}
    action = str(p.get("action", "add")).strip().lower()
    text = str(p.get("text", "")).strip()
    when = str(p.get("when", "")).strip()
    recurrence = str(p.get("recurrence", "none")).strip().lower()
    phone_alert = bool(p.get("phone_alert", False))
    rem_id = p.get("id")

    # Wire speak and player callbacks if available
    if speak:
        _mgr.set_callbacks(speak_cb=speak, ui_cb=(player.write_log if player and hasattr(player, "write_log") else None))

    try:
        if action == "add":
            if not text:
                return "Please tell me what you want to be reminded about, Sir."
            if not when:
                # Default to 1 hour from now
                when = (datetime.datetime.now() + datetime.timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")

            res = _mgr.add_reminder(text=text, target_time=when, recurrence=recurrence, phone_alert=phone_alert)
            if res.get("duplicate"):
                return f"Sir, a reminder for '{text}' at {res['target_time']} is already set."

            rec_desc = f" ({recurrence} recurrence)" if recurrence != "none" else ""
            phone_desc = " with phone alert" if phone_alert else ""
            msg = f"Reminder set: '{text}' at {res['target_time']}{rec_desc}{phone_desc}."
            if player and hasattr(player, "write_log"):
                player.write_log(f"JARVIS: {msg}")
            return msg

        elif action in ("list", "all"):
            reminders = _mgr.list_reminders(status="pending")
            if not reminders:
                return "You have no pending reminders, Sir."
            lines = [f"• ID {r['id']}: {r['text']} at {r['target_time']} (recurrence: {r['recurrence']})" for r in reminders]
            if player and hasattr(player, "show_content"):
                player.show_content("PENDING REMINDERS", "\n".join(lines))
            return f"You have {len(reminders)} pending reminders, Sir: " + "; ".join([r['text'] for r in reminders[:3]])

        elif action in ("cancel", "delete"):
            if not rem_id:
                return "Please provide the reminder ID to cancel."
            ok = _mgr.cancel_reminder(int(rem_id))
            return f"Reminder {rem_id} cancelled." if ok else f"Reminder {rem_id} not found."

        elif action in ("complete", "done"):
            if not rem_id:
                return "Please provide the reminder ID to complete."
            ok = _mgr.complete_reminder(int(rem_id))
            return f"Reminder {rem_id} marked as complete." if ok else f"Reminder {rem_id} not found."

        elif action == "snooze":
            if not rem_id:
                return "Please provide the reminder ID to snooze."
            mins = int(p.get("minutes", 10))
            new_time = _mgr.snooze_reminder(int(rem_id), minutes=mins)
            return f"Reminder {rem_id} snoozed to {new_time}." if new_time else f"Reminder {rem_id} not found."

        return "Supported reminder actions: add, list, cancel, complete, snooze."

    except Exception as e:
        return f"Reminder action failed: {e}"


TOOL = {
    "name": "persistent_reminder",
    "description": (
        "Advanced persistent reminder system backed by SQLite. "
        "Survives restarts and supports recurring alerts. "
        "Actions: 'add' to set a reminder with natural language or ISO time; "
        "'list' to show pending reminders; "
        "'cancel' to remove a reminder by ID; "
        "'snooze' to delay by N minutes; "
        "'complete' to mark done."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "enum": ["add", "list", "cancel", "complete", "snooze"],
                "description": "Action to perform."
            },
            "text": {"type": "STRING", "description": "Reminder message or note."},
            "when": {"type": "STRING", "description": "Target date/time (e.g. 2026-11-07 18:00:00)."},
            "recurrence": {
                "type": "STRING",
                "enum": ["none", "daily", "weekly", "monthly"],
                "description": "Recurrence pattern (default none)."
            },
            "phone_alert": {"type": "BOOLEAN", "description": "Trigger an outbound phone call when due."},
            "id": {"type": "INTEGER", "description": "Reminder ID for cancel/snooze/complete."},
            "minutes": {"type": "INTEGER", "description": "Minutes to snooze (default 10)."}
        },
        "required": ["action"]
    },
    "handler": reminder_control,
    "tier": "core",
    "brief": "Manage persistent SQLite reminders with recurrence and spoken/phone alerts."
}
