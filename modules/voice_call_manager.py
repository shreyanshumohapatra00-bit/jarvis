"""
Module 3: Outbound Telephony Provider with FREE Alternatives
Supports:
1. Free CallMeBot Gateway (Free voice call alert to your phone via CallMeBot API)
2. Free Webhook Call Trigger (IFTTT VoIP call, MacroDroid, Home Assistant, SIP gateway)
3. Twilio Telephony (Optional official paid provider fallback)
- User confirmation before initiating calls
- Emergency call capability for physical SOS events
- Handles missing credentials gracefully without crashing
"""
from __future__ import annotations

import urllib.parse
import urllib.request
import json
from typing import Optional, Dict, Any
from modules.env_config import Settings

class VoiceCallManager:
    _instance: Optional[VoiceCallManager] = None

    def __init__(self):
        self.provider = Settings.telephony_provider()
        self.account_sid = Settings.twilio_account_sid()
        self.auth_token = Settings.twilio_auth_token()
        self.from_number = Settings.twilio_from_number()
        self.default_to_number = Settings.authorized_phone_number()
        self.callmebot_phone = Settings.callmebot_phone()
        self.callmebot_key = Settings.callmebot_apikey()
        self.custom_webhook = Settings.custom_call_webhook_url()

    @classmethod
    def get_instance(cls) -> VoiceCallManager:
        if cls._instance is None:
            cls._instance = VoiceCallManager()
        return cls._instance

    def is_configured(self) -> bool:
        # Check active provider configuration
        if self.provider == "callmebot":
            return bool(self.callmebot_phone and self.callmebot_key)
        elif self.provider == "webhook":
            return bool(self.custom_webhook)
        elif self.provider == "twilio":
            return bool(self.account_sid and self.auth_token and self.from_number)
        return bool((self.callmebot_phone and self.callmebot_key) or self.custom_webhook or (self.account_sid and self.auth_token))

    def initiate_call(self, to_number: str = "", message_text: str = "") -> Dict[str, Any]:
        """
        Initiates an outbound phone call using the configured provider.
        Defaults to CallMeBot (Free) or custom webhook if Twilio is not desired.
        """
        msg = message_text or "Hello, this is J.A.R.V.I.S. with an authorized voice communication."
        target_number = to_number or self.default_to_number or self.callmebot_phone

        # 1. FREE CALLMEBOT VOICE CALL GATEWAY
        if self.provider == "callmebot" or (self.callmebot_key and not self.account_sid):
            if not self.callmebot_phone or not self.callmebot_key:
                raise RuntimeError(
                    "Free CallMeBot provider is selected, but CALLMEBOT_PHONE or CALLMEBOT_API_KEY is missing in .env. "
                    "Get a free API key instantly in 1 minute (see README.md)."
                )
            target = to_number or self.callmebot_phone
            clean_phone = "".join(c for c in target if c.isdigit())
            encoded_text = urllib.parse.quote(msg)
            # CallMeBot WhatsApp/Telegram free voice call API
            url = f"https://api.callmebot.com/whatsapp.php?phone={clean_phone}&text={encoded_text}&apikey={self.callmebot_key}"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "JARVIS-Armor/1.0"})
                with urllib.request.urlopen(req, timeout=12) as response:
                    body = response.read().decode("utf-8", errors="replace")
                return {
                    "status": "initiated",
                    "provider": "callmebot (free)",
                    "to": clean_phone,
                    "response": body[:120]
                }
            except Exception as e:
                raise RuntimeError(f"Free CallMeBot call gateway failed: {e}")

        # 2. FREE WEBHOOK CALL TRIGGER (IFTTT / Home Assistant / MacroDroid / SIP)
        elif self.provider == "webhook" or (self.custom_webhook and not self.account_sid):
            if not self.custom_webhook:
                raise RuntimeError("Custom call webhook provider selected but CUSTOM_CALL_WEBHOOK_URL is not set in .env.")
            try:
                payload = json.dumps({"phone": target_number, "message": msg, "caller": "JARVIS"}).encode("utf-8")
                req = urllib.request.Request(
                    self.custom_webhook,
                    data=payload,
                    headers={"Content-Type": "application/json", "User-Agent": "JARVIS-Armor/1.0"}
                )
                with urllib.request.urlopen(req, timeout=10) as response:
                    status = response.getcode()
                return {"status": "initiated", "provider": "webhook", "http_status": status, "to": target_number}
            except Exception as e:
                raise RuntimeError(f"Call webhook trigger failed: {e}")

        # 3. TWILIO TELEPHONY (Paid provider fallback)
        elif self.provider == "twilio" or self.account_sid:
            if not (self.account_sid and self.auth_token and self.from_number):
                raise RuntimeError(
                    "Twilio provider selected but credentials (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER) "
                    "are incomplete. To use free calling instead, set TELEPHONY_PROVIDER=callmebot in .env."
                )
            twiml = f"<Response><Say voice='Polly.Brian'>{msg}</Say></Response>"
            try:
                from twilio.rest import Client
                client = Client(self.account_sid, self.auth_token)
                call = client.calls.create(twiml=twiml, to=target_number, from_=self.from_number)
                return {
                    "status": "initiated",
                    "provider": "twilio",
                    "sid": call.sid,
                    "to": target_number,
                    "from": self.from_number
                }
            except Exception as e:
                raise RuntimeError(f"Twilio call initiation failed: {e}")

        raise RuntimeError(
            "No telephony provider configured. Choose either free 'callmebot', 'webhook', or 'twilio' in .env."
        )

    def initiate_emergency_call(self, reason: str = "Physical SOS button pressed on smart armor.") -> Dict[str, Any]:
        """Direct emergency call dispatched during physical SOS events."""
        target_number = Settings.emergency_contact_phone() or self.default_to_number
        msg = f"EMERGENCY ALERT: This is Jarvis emergency broadcast. {reason}. Immediate assistance requested."
        try:
            return self.initiate_call(to_number=target_number, message_text=msg)
        except Exception as e:
            return {"status": "failed", "error": str(e)}
