"""
J.A.R.V.I.S. Morning Briefing Orchestrator
Aggregates:
1. Today's Google Calendar events
2. Important unread email metadata (Gmail) - never reads private content aloud unless requested
3. Today's pending reminders
4. System notifications
5. Weather report (OpenWeatherMap / Open-Meteo)
Supports:
- Spoken briefing through JARVIS voice
- Desktop notification
- Optional WhatsApp briefing
- Optional phone call briefing
"""
from __future__ import annotations

import datetime
from typing import Dict, Any, List
from modules.env_config import Settings
from modules.calendar_manager import CalendarManager
from modules.email_intelligence import EmailIntelligence
from modules.reminder_system import PersistentReminderManager
from modules.whatsapp_cloud import WhatsAppCloudService
from modules.voice_call_manager import VoiceCallManager

class MorningBriefingManager:
    def __init__(self):
        self.cal = CalendarManager()
        self.email = EmailIntelligence()
        self.reminders = PersistentReminderManager.get_instance()
        self.wa = WhatsAppCloudService.get_instance()
        self.call = VoiceCallManager.get_instance()

    def get_weather_summary(self, city: str = "") -> str:
        """Fetch current weather without requiring external paid keys (Open-Meteo fallback)."""
        target_city = city or Settings.default_city()
        api_key = Settings.openweather_api_key()
        if api_key:
            try:
                import requests
                url = f"https://api.openweathermap.org/data/2.5/weather?q={target_city}&appid={api_key}&units=metric"
                r = requests.get(url, timeout=5).json()
                if r.get("cod") == 200:
                    desc = r["weather"][0]["description"]
                    temp = r["main"]["temp"]
                    return f"Weather in {target_city}: {desc}, {temp:.1f}°C."
            except Exception:
                pass

        # Free fallback via Open-Meteo (coordinates for default city or generic)
        try:
            import requests
            # Geocoding search
            geo = requests.get(f"https://geocoding-api.open-meteo.com/v1/search?name={target_city}&count=1", timeout=5).json()
            if geo.get("results"):
                lat = geo["results"][0]["latitude"]
                lon = geo["results"][0]["longitude"]
                w = requests.get(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,weather_code", timeout=5).json()
                temp = w.get("current", {}).get("temperature_2m")
                return f"Weather in {target_city}: {temp}°C."
        except Exception:
            pass

        return f"Weather currently unavailable for {target_city}."

    def build_briefing(self) -> Dict[str, Any]:
        """Compile complete morning briefing elements."""
        now = datetime.datetime.now()
        date_str = now.strftime("%A, %B %d")

        # 1. Calendar
        cal_events = []
        if self.cal.is_configured():
            try:
                cal_events = self.cal.get_today_schedule()
            except Exception as e:
                print(f"[Briefing] Calendar fetch error: {e}")

        # 2. Email metadata (sender + subject only - privacy preserved)
        email_items = []
        if self.email.is_configured():
            try:
                email_items = self.email.list_emails(query="is:unread", max_results=3)
            except Exception as e:
                print(f"[Briefing] Email fetch error: {e}")

        # 3. Reminders
        rem_items = []
        try:
            all_pending = self.reminders.list_reminders(status="pending")
            today_prefix = now.strftime("%Y-%m-%d")
            rem_items = [r for r in all_pending if r["target_time"].startswith(today_prefix)]
        except Exception as e:
            print(f"[Briefing] Reminders fetch error: {e}")

        # 4. Weather
        weather = self.get_weather_summary()

        # Construct spoken text
        parts = [f"Good morning, Sir. Today is {date_str}."]
        parts.append(weather)

        if cal_events:
            parts.append(f"You have {len(cal_events)} events on your calendar today.")
            for e in cal_events[:3]:
                time_str = e["start"].split("T")[-1][:5] if "T" in e["start"] else "All day"
                parts.append(f"{e['summary']} at {time_str}.")
        else:
            parts.append("Your calendar is completely clear today.")

        if email_items:
            parts.append(f"You have {len(email_items)} new unread emails. Senders include: " + ", ".join([e['from'].split('<')[0].strip() for e in email_items]) + ".")
        else:
            parts.append("No unread emails in your inbox.")

        if rem_items:
            parts.append(f"You have {len(rem_items)} scheduled reminders for today.")
        else:
            parts.append("No reminders due today.")

        spoken_text = " ".join(parts)

        return {
            "date": date_str,
            "spoken_text": spoken_text,
            "calendar_count": len(cal_events),
            "email_count": len(email_items),
            "reminders_count": len(rem_items),
            "weather": weather
        }

    def dispatch_briefing(self, player=None):
        """Dispatch briefing via Spoken voice, Desktop Notification, WhatsApp, and/or Phone."""
        data = self.build_briefing()
        text = data["spoken_text"]

        # Desktop notification
        try:
            from plyer import notification
            notification.notify(
                title=f"J.A.R.V.I.S. Morning Briefing — {data['date']}",
                message=f"{data['weather']}\nEvents: {data['calendar_count']} | Unread Emails: {data['email_count']}",
                timeout=20
            )
        except Exception:
            pass

        # WhatsApp notification if enabled
        if Settings.briefing_enable_whatsapp() and self.wa.is_configured():
            try:
                self.wa.send_text_message(f"🌅 *JARVIS Morning Briefing*\n{text}")
            except Exception as e:
                print(f"[Briefing] WhatsApp dispatch failed: {e}")

        # Phone call briefing if enabled
        if Settings.briefing_enable_call() and self.call.is_configured():
            try:
                self.call.initiate_call(message_text=text)
            except Exception as e:
                print(f"[Briefing] Phone dispatch failed: {e}")

        return text
