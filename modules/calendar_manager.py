"""
Module 8: Official Google Calendar Integration
Uses Google OAuth2 and official Google Calendar API v3.
Features:
- Today's schedule
- Upcoming events
- Event search
- Available time slots
- Create, update, cancel events (with mandatory confirmation)
- Spoken schedule summaries
"""
from __future__ import annotations

import datetime
from typing import Optional, List, Dict, Any
from modules.google_auth import GoogleAuthManager

class CalendarManager:
    def __init__(self):
        self.auth_mgr = GoogleAuthManager.get_instance()

    def _get_service(self):
        return self.auth_mgr.get_calendar_service()

    def is_configured(self) -> bool:
        return self.auth_mgr.is_configured()

    def get_upcoming_events(self, max_results: int = 10, days: int = 7) -> List[Dict[str, Any]]:
        """Fetch upcoming calendar events for the next N days."""
        service = self._get_service()
        now = datetime.datetime.utcnow().isoformat() + "Z"
        end_time = (datetime.datetime.utcnow() + datetime.timedelta(days=days)).isoformat() + "Z"

        events_result = service.events().list(
            calendarId="primary",
            timeMin=now,
            timeMax=end_time,
            maxResults=max_results,
            singleEvents=True,
            orderBy="startTime"
        ).execute()

        items = events_result.get("items", [])
        events = []
        for item in items:
            start = item["start"].get("dateTime", item["start"].get("date"))
            end = item["end"].get("dateTime", item["end"].get("date"))
            events.append({
                "id": item["id"],
                "summary": item.get("summary", "(No Title)"),
                "description": item.get("description", ""),
                "location": item.get("location", ""),
                "start": start,
                "end": end,
            })
        return events

    def get_today_schedule(self) -> List[Dict[str, Any]]:
        """Fetch events for today from 00:00 to 23:59 local time."""
        service = self._get_service()
        today_start = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + datetime.timedelta(days=1)

        events_result = service.events().list(
            calendarId="primary",
            timeMin=today_start.astimezone(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
            timeMax=today_end.astimezone(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
            singleEvents=True,
            orderBy="startTime"
        ).execute()

        items = events_result.get("items", [])
        events = []
        for item in items:
            start = item["start"].get("dateTime", item["start"].get("date"))
            end = item["end"].get("dateTime", item["end"].get("date"))
            events.append({
                "id": item["id"],
                "summary": item.get("summary", "(No Title)"),
                "start": start,
                "end": end,
                "location": item.get("location", "")
            })
        return events

    def search_events(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Search calendar events matching query text."""
        service = self._get_service()
        events_result = service.events().list(
            calendarId="primary",
            q=query,
            maxResults=max_results,
            singleEvents=True,
            orderBy="startTime"
        ).execute()
        return events_result.get("items", [])

    def create_event_confirmed(self, summary: str, start_iso: str, end_iso: str, description: str = "", location: str = "") -> Dict[str, Any]:
        """Creates a Google Calendar event. MUST be behind confirmation."""
        service = self._get_service()
        body = {
            "summary": summary,
            "description": description,
            "location": location,
            "start": {"dateTime": start_iso},
            "end": {"dateTime": end_iso},
        }
        event = service.events().insert(calendarId="primary", body=body).execute()
        return event

    def delete_event_confirmed(self, event_id: str) -> bool:
        """Deletes a Google Calendar event. MUST be behind confirmation."""
        service = self._get_service()
        service.events().delete(calendarId="primary", eventId=event_id).execute()
        return True
