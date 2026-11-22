"""
Official Google OAuth 2.0 and API Client Service for Gmail & Google Calendar.
Supports:
- Secure OAuth authorization flow
- Token caching in config/token.json
- Graceful handling when credentials.json is missing
- Scopes: Gmail readonly/send/compose/modify + Calendar events
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Any
from modules.env_config import Settings

# Minimum necessary scopes for full JARVIS integration
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/calendar.readonly",
]

class GoogleAuthManager:
    _instance: Optional[GoogleAuthManager] = None

    def __init__(self):
        self.creds = None

    @classmethod
    def get_instance(cls) -> GoogleAuthManager:
        if cls._instance is None:
            cls._instance = GoogleAuthManager()
        return cls._instance

    def is_configured(self) -> bool:
        """Check if credentials.json or token.json exists."""
        return Settings.google_credentials_file().exists() or Settings.google_token_file().exists()

    def get_credentials(self) -> Any:
        """
        Loads cached token or runs user OAuth consent flow if credentials.json exists.
        Returns google.oauth2.credentials.Credentials or raises RuntimeError with clear user instructions.
        """
        try:
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import Request
            from google_auth_oauthlib.flow import InstalledAppFlow
        except ImportError as e:
            raise RuntimeError(
                f"Google OAuth client libraries not installed: {e}. "
                f"Run: pip install -r requirements-integrations.txt"
            )

        token_path = Settings.google_token_file()
        cred_path = Settings.google_credentials_file()

        creds = None
        if token_path.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
            except Exception as e:
                print(f"[GoogleAuth] Token load error: {e}. Re-authenticating...")
                creds = None

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                    # Re-save refreshed token
                    token_path.parent.mkdir(parents=True, exist_ok=True)
                    token_path.write_text(creds.to_json(), encoding="utf-8")
                except Exception as e:
                    print(f"[GoogleAuth] Token refresh failed: {e}. Starting new flow...")
                    creds = None

            if not creds:
                if not cred_path.exists():
                    raise RuntimeError(
                        f"Google credentials file not found at '{cred_path}'. "
                        f"To enable Gmail & Calendar, download OAuth Client ID JSON from "
                        f"Google Cloud Console and save it as '{cred_path}', then configure .env."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(str(cred_path), SCOPES)
                # Run local server flow with auto-port
                creds = flow.run_local_server(port=0)
                token_path.parent.mkdir(parents=True, exist_ok=True)
                token_path.write_text(creds.to_json(), encoding="utf-8")

        self.creds = creds
        return creds

    def get_gmail_service(self):
        try:
            from googleapiclient.discovery import build
            creds = self.get_credentials()
            return build("gmail", "v1", credentials=creds)
        except Exception as e:
            raise RuntimeError(f"Could not initialize Gmail service: {e}")

    def get_calendar_service(self):
        try:
            from googleapiclient.discovery import build
            creds = self.get_credentials()
            return build("calendar", "v3", credentials=creds)
        except Exception as e:
            raise RuntimeError(f"Could not initialize Calendar service: {e}")

    def disconnect_and_revoke(self) -> str:
        """Revokes token and removes stored token.json file."""
        token_path = Settings.google_token_file()
        if not token_path.exists():
            return "No stored Google credentials found to revoke."
        try:
            if self.creds and hasattr(self.creds, "token"):
                import requests
                requests.post(
                    "https://oauth2.googleapis.com/revoke",
                    params={"token": self.creds.token},
                    headers={"content-type": "application/x-www-form-urlencoded"}
                )
            token_path.unlink(missing_ok=True)
            self.creds = None
            return "Google account disconnected successfully. Stored credentials revoked and deleted."
        except Exception as e:
            token_path.unlink(missing_ok=True)
            self.creds = None
            return f"Removed stored token with warning: {e}"
