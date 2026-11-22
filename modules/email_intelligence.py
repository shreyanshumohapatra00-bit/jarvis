"""
Module 10: Complete Official Gmail Integration
Uses Google OAuth2 and the official Gmail API v1.
Features:
- List unread and important emails
- Search emails by sender, subject, keywords
- Read and summarize emails using Gemini
- Identify urgent emails
- Create drafts
- Send emails ONLY after explicit confirmation
- Spoken readout support
"""
from __future__ import annotations

import base64
from email.mime.text import MIMEText
from typing import Optional, List, Dict, Any
from modules.google_auth import GoogleAuthManager

class EmailIntelligence:
    def __init__(self):
        self.auth_mgr = GoogleAuthManager.get_instance()

    def _get_service(self):
        return self.auth_mgr.get_gmail_service()

    def is_configured(self) -> bool:
        return self.auth_mgr.is_configured()

    def list_emails(self, query: str = "is:unread", max_results: int = 5) -> List[Dict[str, Any]]:
        """List emails matching query (e.g. 'is:unread', 'label:IMPORTANT', 'from:teacher')."""
        service = self._get_service()
        results = service.users().messages().list(userId="me", q=query, maxResults=max_results).execute()
        messages = results.get("messages", [])
        emails = []

        for msg in messages:
            m = service.users().messages().get(userId="me", id=msg["id"], format="metadata",
                                                metadataHeaders=["From", "Subject", "Date"]).execute()
            headers = {h["name"]: h["value"] for h in m.get("payload", {}).get("headers", [])}
            emails.append({
                "id": msg["id"],
                "threadId": m.get("threadId"),
                "snippet": m.get("snippet", ""),
                "from": headers.get("From", "Unknown"),
                "subject": headers.get("Subject", "(No Subject)"),
                "date": headers.get("Date", ""),
            })
        return emails

    def get_email_content(self, message_id: str) -> Dict[str, Any]:
        """Fetch full email content by ID."""
        service = self._get_service()
        msg = service.users().messages().get(userId="me", id=message_id, format="full").execute()
        headers = {h["name"]: h["value"] for h in msg.get("payload", {}).get("headers", [])}
        
        # Extract body
        body = ""
        payload = msg.get("payload", {})
        if "parts" in payload:
            for part in payload["parts"]:
                if part.get("mimeType") == "text/plain":
                    data = part.get("body", {}).get("data", "")
                    if data:
                        body += base64.urlsafe_b64decode(data.encode("ASCII")).decode("utf-8", errors="replace")
        elif "body" in payload and payload["body"].get("data"):
            data = payload["body"]["data"]
            body = base64.urlsafe_b64decode(data.encode("ASCII")).decode("utf-8", errors="replace")

        if not body:
            body = msg.get("snippet", "")

        return {
            "id": message_id,
            "from": headers.get("From", "Unknown"),
            "to": headers.get("To", ""),
            "subject": headers.get("Subject", "(No Subject)"),
            "date": headers.get("Date", ""),
            "body": body.strip(),
            "snippet": msg.get("snippet", "")
        }

    def summarize_emails(self, emails: List[Dict[str, Any]]) -> str:
        """Summarize email batch using Gemini AI."""
        if not emails:
            return "No emails found matching your request."
        
        from core import gemini
        lines = []
        for i, e in enumerate(emails, 1):
            lines.append(f"{i}. From: {e['from']} | Subject: {e['subject']} | Snippet: {e['snippet'][:150]}")
        
        prompt = (
            "You are JARVIS. Summarize these recent emails concisely for Tony Stark. "
            "Highlight any urgent or critical items, sender names, and action items in 2-3 brief sentences:\n\n"
            + "\n".join(lines)
        )
        try:
            summary = gemini.text(prompt, tier=gemini.FAST, timeout_ms=15_000)
            if summary:
                return summary.strip()
        except Exception as e:
            print(f"[EmailIntelligence] Gemini summary fallback: {e}")

        # Fallback if Gemini unavailable
        return f"Found {len(emails)} emails. Latest from {emails[0]['from']} regarding '{emails[0]['subject']}'."

    def find_urgent_emails(self, max_results: int = 5) -> List[Dict[str, Any]]:
        """Filter unread emails for urgent keywords (urgent, asap, emergency, deadline, action required)."""
        query = "is:unread (urgent OR asap OR emergency OR deadline OR important)"
        return self.list_emails(query=query, max_results=max_results)

    def create_draft(self, recipient: str, subject: str, body: str) -> Dict[str, Any]:
        """Create a draft email in Gmail without sending."""
        service = self._get_service()
        message = MIMEText(body)
        message["to"] = recipient
        message["subject"] = subject
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
        draft = service.users().drafts().create(userId="me", body={"message": {"raw": raw}}).execute()
        return {
            "status": "DRAFT_CREATED",
            "draft_id": draft.get("id"),
            "recipient": recipient,
            "subject": subject,
            "body": body
        }

    def send_email_confirmed(self, recipient: str, subject: str, body: str) -> Dict[str, Any]:
        """Directly sends an email via Gmail API (MUST be protected behind user confirmation)."""
        service = self._get_service()
        message = MIMEText(body)
        message["to"] = recipient
        message["subject"] = subject
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
        sent = service.users().messages().send(userId="me", body={"raw": raw}).execute()
        return {
            "status": "SENT",
            "message_id": sent.get("id"),
            "recipient": recipient,
            "subject": subject
        }
