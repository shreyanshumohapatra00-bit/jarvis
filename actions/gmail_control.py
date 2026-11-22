"""
Official Gmail Action for J.A.R.V.I.S.
Integrates full Gmail API features into the JARVIS command system:
- Read latest email / search email history
- Check inbox & unread emails
- Summarize emails via Gemini
- Find emails from specific senders or urgent emails
- Create drafts
- Send email with mandatory confirmation
"""
from __future__ import annotations

from modules.email_intelligence import EmailIntelligence
from core import confirm as confirm_gate

_email_service = EmailIntelligence()

def gmail_control(parameters: dict, player=None) -> str:
    p = parameters or {}
    action = str(p.get("action", "check")).strip().lower()
    query = str(p.get("query", "")).strip()
    recipient = str(p.get("recipient", "")).strip()
    subject = str(p.get("subject", "")).strip()
    body = str(p.get("body", "")).strip()

    if not _email_service.is_configured():
        msg = (
            "Gmail is not configured yet, Sir. To enable official Gmail access, "
            "place your Google OAuth 'credentials.json' in the config folder and configure your .env file."
        )
        if player and hasattr(player, "write_log"):
            player.write_log(f"SYS: {msg}")
        return msg

    try:
        if action in ("check", "list", "unread"):
            search_query = query if query else "is:unread"
            emails = _email_service.list_emails(query=search_query, max_results=5)
            if not emails:
                return "You have no unread emails right now, Sir."
            summary = _email_service.summarize_emails(emails)
            if player and hasattr(player, "show_content"):
                lines = [f"• From: {e['from']}\n  Subject: {e['subject']}\n  Date: {e['date']}" for e in emails]
                player.show_content("GMAIL INBOX", "\n\n".join(lines))
            return f"Sir, here is a summary of your emails: {summary}"

        elif action in ("read", "latest"):
            search_query = query if query else "is:unread"
            emails = _email_service.list_emails(query=search_query, max_results=1)
            if not emails:
                # Fallback to absolute latest
                emails = _email_service.list_emails(query="", max_results=1)
            if not emails:
                return "No emails found in your mailbox, Sir."
            full_email = _email_service.get_email_content(emails[0]["id"])
            sender = full_email["from"].split("<")[0].strip()
            subj = full_email["subject"]
            content = full_email["body"][:400]
            if player and hasattr(player, "show_content"):
                player.show_content(f"EMAIL: {subj}", f"From: {full_email['from']}\nDate: {full_email['date']}\n\n{full_email['body']}")
            return f"Latest email from {sender} regarding '{subj}': {content}"

        elif action == "summarize":
            search_query = query if query else "is:unread"
            emails = _email_service.list_emails(query=search_query, max_results=5)
            return _email_service.summarize_emails(emails)

        elif action == "urgent":
            urgent = _email_service.find_urgent_emails(max_results=5)
            if not urgent:
                return "No urgent emails detected in your inbox, Sir."
            summary = _email_service.summarize_emails(urgent)
            return f"Urgent email alert: {summary}"

        elif action in ("search", "find"):
            if not query:
                return "Please provide a search query or sender name."
            emails = _email_service.list_emails(query=query, max_results=5)
            if not emails:
                return f"No emails found matching '{query}', Sir."
            return _email_service.summarize_emails(emails)

        elif action in ("draft", "create_draft"):
            if not recipient or not body:
                return "Please provide both recipient and email body to create a draft."
            subj = subject or "Message from Tony Stark"
            res = _email_service.create_draft(recipient, subj, body)
            return f"Draft saved in Gmail for {recipient} with subject '{subj}'."

        elif action == "send":
            if not recipient or not body:
                return "Please provide recipient and body before sending."
            subj = subject or "Message from Tony Stark"

            # Mandatory confirmation gate
            def _send_callable():
                return _email_service.send_email_confirmed(recipient, subj, body)

            confirm_msg = confirm_gate.request(
                key=f"send_email_{recipient}",
                title=f"Send Email to {recipient}",
                detail=f"Subject: {subj}\n\nBody: {body[:150]}...",
                run=_send_callable
            )
            return confirm_msg

        return "Supported actions: check, read, summarize, urgent, search, draft, send."

    except Exception as e:
        return f"Gmail operation failed: {e}"


TOOL = {
    "name": "gmail_control",
    "description": (
        "Access official Gmail inbox using Google API. "
        "Actions: 'check' or 'unread' to list unread messages; "
        "'read' to read latest email aloud; "
        "'summarize' to get an AI summary of emails; "
        "'urgent' to find high-priority messages; "
        "'search' or 'find' with query (e.g. 'from:teacher'); "
        "'draft' to save an email draft; "
        "'send' to send an email (requires user confirmation)."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "enum": ["check", "unread", "read", "summarize", "urgent", "search", "draft", "send"],
                "description": "Action to perform on Gmail."
            },
            "query": {
                "type": "STRING",
                "description": "Optional search query or sender name."
            },
            "recipient": {
                "type": "STRING",
                "description": "Recipient email address for drafts or sending."
            },
            "subject": {
                "type": "STRING",
                "description": "Email subject."
            },
            "body": {
                "type": "STRING",
                "description": "Email message body."
            }
        },
        "required": ["action"]
    },
    "handler": gmail_control,
    "tier": "core",
    "brief": "Read, search, summarize, draft, and send emails via official Gmail API."
}
