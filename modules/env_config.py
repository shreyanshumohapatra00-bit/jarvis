"""
J.A.R.V.I.S. Unified Settings and Credentials Manager
Loads configurations securely from .env and environment variables with safe defaults.
Never logs or exposes tokens, secrets, or keys.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent.parent

# Attempt to load .env file if python-dotenv is available, else parse manually
def _load_env():
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    try:
        from dotenv import load_dotenv
        load_dotenv(dotenv_path=env_path)
    except ImportError:
        # Minimal fallback parser for .env
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip("'\"")
                    if key and key not in os.environ:
                        os.environ[key] = val
        except Exception:
            pass

_load_env()

class Settings:
    @staticmethod
    def get(key: str, default: str = "") -> str:
        return os.environ.get(key, default).strip()

    @staticmethod
    def get_bool(key: str, default: bool = False) -> bool:
        val = os.environ.get(key, str(default)).strip().lower()
        return val in ("true", "1", "yes", "on")

    # Google credentials
    @classmethod
    def google_credentials_file(cls) -> Path:
        val = cls.get("GOOGLE_CREDENTIALS_FILE", "config/credentials.json")
        p = Path(val)
        return p if p.is_absolute() else (BASE_DIR / p)

    @classmethod
    def google_token_file(cls) -> Path:
        val = cls.get("GOOGLE_TOKEN_FILE", "config/token.json")
        p = Path(val)
        return p if p.is_absolute() else (BASE_DIR / p)

    # Telephony Provider (callmebot / webhook / twilio)
    @classmethod
    def telephony_provider(cls) -> str:
        return cls.get("TELEPHONY_PROVIDER", "callmebot").lower()

    # Free Phone Call alternative (CallMeBot Telegram/WhatsApp/Signal Voice Call Gateway)
    @classmethod
    def callmebot_phone(cls) -> str:
        return cls.get("CALLMEBOT_PHONE") or cls.authorized_phone_number()

    @classmethod
    def callmebot_apikey(cls) -> str:
        return cls.get("CALLMEBOT_API_KEY")

    # Generic Webhook Call Trigger (Home Assistant, IFTTT, MacroDroid, VoIP SIP gateway)
    @classmethod
    def custom_call_webhook_url(cls) -> str:
        return cls.get("CUSTOM_CALL_WEBHOOK_URL")

    # Twilio Telephony (Optional paid fallback)
    @classmethod
    def twilio_account_sid(cls) -> str:
        return cls.get("TWILIO_ACCOUNT_SID")

    @classmethod
    def twilio_auth_token(cls) -> str:
        return cls.get("TWILIO_AUTH_TOKEN")

    @classmethod
    def twilio_from_number(cls) -> str:
        return cls.get("TWILIO_FROM_NUMBER")

    @classmethod
    def authorized_phone_number(cls) -> str:
        return cls.get("AUTHORIZED_PHONE_NUMBER")

    # WhatsApp Cloud API
    @classmethod
    def whatsapp_access_token(cls) -> str:
        return cls.get("WHATSAPP_CLOUD_ACCESS_TOKEN")

    @classmethod
    def whatsapp_phone_number_id(cls) -> str:
        return cls.get("WHATSAPP_PHONE_NUMBER_ID")

    @classmethod
    def whatsapp_recipient_phone(cls) -> str:
        return cls.get("WHATSAPP_RECIPIENT_PHONE")

    @classmethod
    def whatsapp_api_version(cls) -> str:
        return cls.get("WHATSAPP_API_VERSION", "v20.0")

    @classmethod
    def whatsapp_template_name(cls) -> str:
        return cls.get("WHATSAPP_TEMPLATE_NAME", "hello_world")

    @classmethod
    def whatsapp_template_lang(cls) -> str:
        return cls.get("WHATSAPP_TEMPLATE_LANG", "en_US")

    # ESP32 Smart Armor
    @classmethod
    def esp32_serial_port(cls) -> str:
        return cls.get("ESP32_SERIAL_PORT", "com9")

    @classmethod
    def esp32_baud_rate(cls) -> int:
        try:
            return int(cls.get("ESP32_BAUD_RATE", "115200"))
        except ValueError:
            return 115200

    @classmethod
    def esp32_bridge_url(cls) -> str:
        return cls.get("ESP32_BRIDGE_URL", "http://127.0.0.1:8765/api/sensors")

    @classmethod
    def emergency_contact_phone(cls) -> str:
        return cls.get("EMERGENCY_CONTACT_PHONE") or cls.authorized_phone_number()

    @classmethod
    def emergency_whatsapp_phone(cls) -> str:
        return cls.get("EMERGENCY_WHATSAPP_PHONE") or cls.whatsapp_recipient_phone()

    @classmethod
    def openweather_api_key(cls) -> str:
        return cls.get("OPENWEATHER_API_KEY")

    @classmethod
    def default_city(cls) -> str:
        return cls.get("DEFAULT_CITY", "Bhubaneswar")

    @classmethod
    def briefing_enable_whatsapp(cls) -> bool:
        return cls.get_bool("BRIEFING_ENABLE_WHATSAPP", False)

    @classmethod
    def briefing_enable_call(cls) -> bool:
        return cls.get_bool("BRIEFING_ENABLE_CALL", False)

    @classmethod
    def mcp_servers(cls) -> str:
        return cls.get("MCP_SERVERS", "")
