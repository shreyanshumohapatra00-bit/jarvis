# Gmail compose add-on

Added `actions/gmail_compose.py`, discovered by the existing action loader. It opens Gmail compose in your default browser and can prefill recipient, subject, and body. It does not use Gmail API credentials, request account authorization, read your inbox, or send email. Review and send manually.

## Install
1. Extract this ZIP over a copy of your existing JARVIS folder (keep a backup).
2. Restart JARVIS so its action loader discovers `gmail_compose`.
3. Ask JARVIS to draft an email in Gmail.

This is a browser-compose helper, not full Gmail inbox/API integration. Full read/search/reply functionality requires Google API authorization, which is intentionally not included because you asked not to add account-authentication flows.

The original project files are retained in this archive; only the new action and this note were added.
