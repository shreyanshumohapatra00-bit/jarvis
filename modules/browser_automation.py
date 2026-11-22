"""
Module 6: Advanced Browser Automation
Includes robust selector fallbacks for recipient, subject, and body fields.
"""
import webbrowser

class BrowserAutomation:
    def open_tabs(self, urls):
        for url in urls:
            webbrowser.open_new_tab(url)
        return f"Opened {len(urls)} tabs."

    def search_google(self, query: str):
        webbrowser.open(f"https://www.google.com/search?q={query}")
        return f"Searching Google for: {query}"

    def get_email_field_locators(self):
        """Provides standard fallback locators for Gmail and Webmail automation."""
        return {
            "to": ["input[people-autocomplete-input]", "div[name='to'] input", "textarea[name='to']"],
            "subject": ["input[name='subjectbox']", "input[name='subject']"],
            "body": ["div[aria-label='Message Body']", "div.Am.Al.editable", "textarea[name='body']"]
        }
