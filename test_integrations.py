"""
Comprehensive Integration Test Suite for Upgraded J.A.R.V.I.S. ARMOR
Tests all systems in mock / unauthenticated mode to verify graceful behavior.
"""
from __future__ import annotations

import sys
import os
import unittest
from pathlib import Path

# Set up path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

class TestJarvisIntegrations(unittest.TestCase):

    def test_01_env_config_and_settings(self):
        from modules.env_config import Settings
        self.assertIsNotNone(Settings.esp32_serial_port())
        self.assertEqual(Settings.esp32_baud_rate(), 115200)
        self.assertFalse(Settings.get_bool("NON_EXISTENT_VAR", False))

    def test_02_google_auth_missing_creds_graceful(self):
        from modules.google_auth import GoogleAuthManager
        auth = GoogleAuthManager.get_instance()
        # Ensure it raises a friendly, helpful error when credentials.json is not present
        if not auth.is_configured():
            with self.assertRaises(RuntimeError) as ctx:
                auth.get_credentials()
            self.assertIn("Google credentials file not found", str(ctx.exception))

    def test_03_gmail_action_unconfigured_graceful(self):
        from actions.gmail_control import gmail_control
        res = gmail_control({"action": "check"})
        self.assertIn("Gmail is not configured yet", res)

    def test_04_calendar_action_unconfigured_graceful(self):
        from actions.google_calendar import google_calendar
        res = google_calendar({"action": "today"})
        self.assertIn("Google Calendar is not configured yet", res)

    def test_05_persistent_reminder_sqlite(self):
        from modules.reminder_system import PersistentReminderManager
        mgr = PersistentReminderManager.get_instance()
        
        # Test adding reminder
        test_text = "Test Cricket Practice"
        test_time = "2026-12-01 18:00:00"
        res = mgr.add_reminder(text=test_text, target_time=test_time, recurrence="daily")
        self.assertIsNotNone(res.get("id"))
        rem_id = res["id"]

        # Test duplicate prevention
        dup = mgr.add_reminder(text=test_text, target_time=test_time, recurrence="daily")
        self.assertTrue(dup.get("duplicate"))

        # Test list
        items = mgr.list_reminders(status="pending")
        self.assertTrue(any(r["id"] == rem_id for r in items))

        # Test cancel
        cancelled = mgr.cancel_reminder(rem_id)
        self.assertTrue(cancelled)

    def test_06_phone_calling_unconfigured_graceful(self):
        from modules.voice_call_manager import VoiceCallManager
        mgr = VoiceCallManager.get_instance()
        if not mgr.is_configured():
            with self.assertRaises(RuntimeError) as ctx:
                mgr.initiate_call(to_number="+1234567890", message_text="Test")
            self.assertTrue(
                "CallMeBot" in str(ctx.exception) or 
                "Twilio" in str(ctx.exception) or 
                "telephony provider" in str(ctx.exception).lower()
            )

    def test_07_whatsapp_cloud_unconfigured_graceful(self):
        from modules.whatsapp_cloud import WhatsAppCloudService
        wa = WhatsAppCloudService.get_instance()
        if not wa.is_configured():
            with self.assertRaises(RuntimeError) as ctx:
                wa.send_text_message("Test message", "+1234567890")
            self.assertIn("WhatsApp Business Cloud API is not configured", str(ctx.exception))

    def test_08_headlamp_control_action_structure(self):
        from actions.headlamp_control import headlamp_control
        # Call status when bridge is offline - should return helpful message without crash
        res = headlamp_control({"action": "status"})
        self.assertTrue(isinstance(res, str))

    def test_09_morning_briefing_synthesis(self):
        from modules.morning_briefing import MorningBriefingManager
        briefing = MorningBriefingManager()
        data = briefing.build_briefing()
        self.assertIn("spoken_text", data)
        self.assertIn("Good morning", data["spoken_text"])

    def test_10_plugin_and_action_discovery(self):
        from core.action_loader import discover_actions
        from core.plugin_loader import discover_plugins

        actions = discover_actions(BASE_DIR / "actions")
        self.assertTrue(actions.has("headlamp_control"))
        self.assertTrue(actions.has("gmail_control"))
        self.assertTrue(actions.has("google_calendar"))
        self.assertTrue(actions.has("persistent_reminder"))
        self.assertTrue(actions.has("daily_briefing"))

        plugins = discover_plugins(BASE_DIR / "plugins", core_tool_names=actions.names())
        self.assertTrue(plugins.has("phone_calling"))
        self.assertTrue(plugins.has("water_reminder"))

if __name__ == "__main__":
    unittest.main()
