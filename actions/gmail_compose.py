"""Gmail helper for J.A.R.V.I.S. that uses the user's existing browser session.

No OAuth, passwords, tokens, or Gmail API access are requested. This action only
opens Gmail's compose page with optional fields prefilled; the user reviews and
sends manually. It cannot read inbox messages or send mail.
"""
from __future__ import annotations
import urllib.parse
import webbrowser


def gmail_compose(parameters: dict) -> str:
    p = parameters or {}
    recipient = str(p.get("recipient", "")).strip()
    subject = str(p.get("subject", "")).strip()
    body = str(p.get("body", "")).strip()
    query = {}
    if recipient:
        query["to"] = recipient
    if subject:
        query["su"] = subject
    if body:
        query["body"] = body
    url = "https://mail.google.com/mail/?view=cm&fs=1"
    if query:
        url += "&" + urllib.parse.urlencode(query)
    try:
        opened = webbrowser.open(url, new=2)
    except Exception as exc:
        return f"Could not open Gmail compose: {exc}"
    if not opened:
        return "Gmail compose URL prepared, but the browser did not confirm opening it."
    return "Opened Gmail compose with the requested fields. Review the recipient and message, then send manually. JARVIS did not send anything."


TOOL = {
    "name": "gmail_compose",
    "description": (
        "Open Gmail in the user's default browser and prefill a compose draft. "
        "Use for drafting an email. Never claim to read inbox messages or send email; "
        "the user reviews and sends manually. No Gmail credentials or API authorization are used."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "recipient": {"type": "STRING", "description": "Optional recipient email address."},
            "subject": {"type": "STRING", "description": "Optional email subject."},
            "body": {"type": "STRING", "description": "Optional email body."},
        },
        "required": [],
    },
    "handler": gmail_compose,
    "tier": "extra",
    "brief": "Open Gmail compose with optional fields prefilled; user sends manually.",
}
