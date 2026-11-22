"""
Module 2: WhatsApp Automation
"""
import urllib.parse
import webbrowser

class WhatsAppAutomation:
    def prepare_message(self, phone: str, text: str) -> str:
        encoded = urllib.parse.quote(text)
        return f"https://web.whatsapp.com/send?phone={phone}&text={encoded}"

    def draft_and_open(self, phone: str, text: str):
        url = self.prepare_message(phone, text)
        webbrowser.open(url)
        return "Opened WhatsApp draft. Awaiting user approval to send."
