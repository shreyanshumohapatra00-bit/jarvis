"""
Module 2: Official WhatsApp Business Cloud API Integration
Uses Meta Graph API to send official WhatsApp notifications, reminder messages,
and emergency alerts.
Features:
- Official cloud API via HTTPS POST
- Template and custom message delivery
- Configured recipient numbers
- Emergency SOS alerts
- Delivery status & error handling
- Secure token storage from .env (no hardcoded secrets)
"""
from __future__ import annotations

import json
from typing import Optional, Dict, Any
import requests
from modules.env_config import Settings

class WhatsAppCloudService:
    _instance: Optional[WhatsAppCloudService] = None

    def __init__(self):
        self.access_token = Settings.whatsapp_access_token()
        self.phone_number_id = Settings.whatsapp_phone_number_id()
        self.api_version = Settings.whatsapp_api_version()
        self.default_recipient = Settings.whatsapp_recipient_phone()
        self.template_name = Settings.whatsapp_template_name()
        self.template_lang = Settings.whatsapp_template_lang()

    @classmethod
    def get_instance(cls) -> WhatsAppCloudService:
        if cls._instance is None:
            cls._instance = WhatsAppCloudService()
        return cls._instance

    def is_configured(self) -> bool:
        return bool(self.access_token and self.phone_number_id)

    def _api_url(self) -> str:
        return f"https://graph.facebook.com/{self.api_version}/{self.phone_number_id}/messages"

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

    def send_template_message(self, recipient_phone: str = "", template_name: str = "", lang_code: str = "") -> Dict[str, Any]:
        """Send an approved WhatsApp Business template message (required for initiating new conversations)."""
        if not self.is_configured():
            raise RuntimeError("WhatsApp Business Cloud API is not configured in .env.")

        target = recipient_phone or self.default_recipient
        if not target:
            raise ValueError("No recipient phone number configured for WhatsApp.")

        # Clean phone number (digits only)
        clean_target = "".join(ch for ch in target if ch.isdigit())

        tpl = template_name or self.template_name
        lang = lang_code or self.template_lang

        payload = {
            "messaging_product": "whatsapp",
            "to": clean_target,
            "type": "template",
            "template": {
                "name": tpl,
                "language": {"code": lang}
            }
        }

        resp = requests.post(self._api_url(), headers=self._headers(), json=payload, timeout=10)
        data = resp.json()
        if resp.status_code >= 400:
            err_msg = data.get("error", {}).get("message", resp.text)
            raise RuntimeError(f"WhatsApp Cloud API error ({resp.status_code}): {err_msg}")

        return data

    def send_text_message(self, message: str, recipient_phone: str = "") -> Dict[str, Any]:
        """Send free-form text message (works within 24h customer service window or sandbox)."""
        if not self.is_configured():
            raise RuntimeError("WhatsApp Business Cloud API is not configured in .env.")

        target = recipient_phone or self.default_recipient
        if not target:
            raise ValueError("No recipient phone number configured for WhatsApp.")

        clean_target = "".join(ch for ch in target if ch.isdigit())

        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": clean_target,
            "type": "text",
            "text": {"preview_url": False, "body": message}
        }

        resp = requests.post(self._api_url(), headers=self._headers(), json=payload, timeout=10)
        data = resp.json()
        if resp.status_code >= 400:
            # Fall back to template if free-form rejected due to 24h window
            err_code = data.get("error", {}).get("code")
            if err_code in (131047, 131026):
                return self.send_template_message(recipient_phone=clean_target)
            err_msg = data.get("error", {}).get("message", resp.text)
            raise RuntimeError(f"WhatsApp Cloud API error ({resp.status_code}): {err_msg}")

        return data

    def send_emergency_alert(self, details: str = "") -> Dict[str, Any]:
        """Sends official emergency alert message to designated emergency contact."""
        target = Settings.emergency_whatsapp_phone() or self.default_recipient
        if not target:
            return {"status": "skipped", "error": "No emergency WhatsApp recipient configured."}

        msg = f"🚨 J.A.R.V.I.S. SMART ARMOR SOS ALERT 🚨\n{details}\nImmediate attention required."
        try:
            return self.send_text_message(message=msg, recipient_phone=target)
        except Exception as e:
            return {"status": "failed", "error": str(e)}
