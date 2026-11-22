"""
Shared WhatsApp automation core for JARVIS plugins.

Windows desktop transport using Microsoft UI Automation through pywinauto.
This module deliberately does not send messages or dial until the caller has
identified the open chat and explicitly invokes press_call().

Install:
    python -m pip install pywinauto pyperclip

Notes:
- Requires the official WhatsApp Desktop app to be installed and signed in.
- WhatsApp UI changes can require selector updates.
- Web transport is intentionally reported as unsupported; this core does not
  pretend that a browser automation path exists.
"""
from __future__ import annotations

import os
import re
import sys
import time
import unicodedata
from dataclasses import dataclass
from typing import Optional

NS = "whatsapp"
class Unsupported(RuntimeError):
    pass

@dataclass
class Chat:
    raw_title: str
    _transport: object = None

    def name(self, fallback: str = "") -> str:
        return self.raw_title.strip() or fallback


def cfg() -> dict:
    """Read plugin settings from environment; safe defaults are conservative."""
    transport = os.getenv("JARVIS_WHATSAPP_TRANSPORT", "auto").strip().lower()
    if transport not in ("auto", "desktop", "web"):
        transport = "auto"
    return {
        "transport": transport,
        "app_name": os.getenv("JARVIS_WHATSAPP_APP_NAME", "WhatsApp").strip() or "WhatsApp",
        "verify_contact": os.getenv("JARVIS_WHATSAPP_VERIFY_CONTACT", "true").strip().lower()
                         not in ("0", "false", "no", "off"),
        "launch_wait": _number("JARVIS_WHATSAPP_LAUNCH_WAIT", 8, 1, 30),
        "search_wait": _number("JARVIS_WHATSAPP_SEARCH_WAIT", 4, 1, 15),
    }


def _number(key: str, default: float, low: float, high: float) -> float:
    try:
        return max(low, min(high, float(os.getenv(key, str(default)))))
    except (TypeError, ValueError):
        return default


def _normalise(value: str) -> str:
    value = unicodedata.normalize("NFKC", str(value or "")).casefold()
    return re.sub(r"[\W_]+", "", value, flags=re.UNICODE)


def names_match(requested: str, actual: str) -> bool:
    a, b = _normalise(requested), _normalise(actual)
    if not a or not b:
        return False
    return a == b or a in b or b in a


def _pywinauto():
    try:
        from pywinauto import Desktop
        from pywinauto.keyboard import send_keys
    except ImportError as exc:
        raise Unsupported(
            "WhatsApp desktop automation needs pywinauto. Install it with: "
            "python -m pip install pywinauto"
        ) from exc
    return Desktop, send_keys


class WindowsDesktop:
    label = "WhatsApp Desktop (Windows)"

    def __init__(self):
        if sys.platform != "win32":
            raise Unsupported("The desktop UI Automation transport currently supports Windows only.")
        self.Desktop, self.send_keys = _pywinauto()
        self.window = None

    @staticmethod
    def usable():
        if sys.platform != "win32":
            return False, "Windows desktop transport is only available on Windows."
        try:
            _pywinauto()
        except Unsupported as exc:
            return False, str(exc)
        return True, "pywinauto is installed."

    def _find_window(self):
        desktop = self.Desktop(backend="uia")
        candidates = desktop.windows()
        matches = []
        for win in candidates:
            try:
                title = (win.window_text() or "").strip()
                if title and "whatsapp" in title.casefold() and win.is_visible():
                    matches.append(win)
            except Exception:
                continue
        if not matches:
            return None
        # Prefer the main WhatsApp window over small auxiliary windows.
        matches.sort(key=lambda w: (w.rectangle().width() * w.rectangle().height()), reverse=True)
        return matches[0]

    def diagnose(self, conf):
        details = []
        win = self._find_window()
        if win is None:
            details.append("  ✗ WhatsApp Desktop window not found. Open WhatsApp and sign in.")
            return False, details
        try:
            self.window = win
            details.append(f"  ✓ Found window: {win.window_text()}")
            details.append("  ✓ Windows UI Automation is responding.")
            return True, details
        except Exception as exc:
            return False, [f"  ✗ Could not inspect WhatsApp: {exc}"]

    def focus(self):
        self.window = self._find_window()
        if self.window is None:
            raise Unsupported("WhatsApp Desktop is not open. Open it and sign in first.")
        try:
            self.window.restore()
        except Exception:
            pass
        self.window.set_focus()
        time.sleep(0.35)

    def _descendants(self):
        if self.window is None:
            self.focus()
        try:
            return self.window.descendants()
        except Exception:
            return []

    def _title_from_window(self) -> str:
        # WhatsApp's title bar commonly contains the selected contact name.
        title = (self.window.window_text() or "").strip()
        title = re.sub(r"\s*[-|]\s*WhatsApp\s*$", "", title, flags=re.I).strip()
        if title.casefold() in ("whatsapp", "whatsapp beta", ""):
            return ""
        return title

    def current_chat(self) -> Optional[Chat]:
        if self.window is None:
            self.focus()
        title = self._title_from_window()
        if title:
            return Chat(title, self)
        # Fallback: inspect visible text controls and look for a plausible
        # conversation header. Avoid guessing from the left chat list.
        texts = []
        for c in self._descendants():
            try:
                if c.is_visible() and c.element_info.control_type in ("Text", "Button"):
                    t = (c.window_text() or "").strip()
                    if t and len(t) < 100:
                        texts.append(t)
            except Exception:
                continue
        # If title cannot be established, return None so the caller refuses
        # to dial rather than choosing an arbitrary contact.
        return None

    def _search_control(self):
        for c in self._descendants():
            try:
                if not c.is_visible():
                    continue
                if c.element_info.control_type == "Edit":
                    name = (c.window_text() or "").casefold()
                    auto = str(getattr(c.element_info, "automation_id", "") or "").casefold()
                    if any(x in name + " " + auto for x in ("search", "filter")):
                        return c
            except Exception:
                pass
        return None

    def open_chat(self, contact: str, conf: dict, before: str = "") -> Optional[Chat]:
        self.focus()
        # First try an exposed search/edit control by UIA.
        search = self._search_control()
        if search is not None:
            try:
                search.click_input()
                search.set_edit_text(contact)
            except Exception:
                search = None
        if search is None:
            # WhatsApp Desktop's search shortcut. Clipboard paste preserves
            # international names and avoids keyboard-layout corruption.
            self.send_keys("^f")
            time.sleep(0.25)
            try:
                import pyperclip
                pyperclip.copy(contact)
                self.send_keys("^v")
            except ImportError:
                self.send_keys(contact, with_spaces=True)
        time.sleep(float(conf.get("search_wait", 4)))
        # Select the top search result. Enter is used only after the search
        # field has been populated with the exact requested text.
        self.send_keys("{ENTER}")
        time.sleep(1.0)
        self.window = self._find_window() or self.window
        chat = self.current_chat()
        if chat and chat.raw_title.casefold() == before.casefold():
            # Search did not demonstrably change the conversation.
            return None
        return chat

    def _buttons(self):
        found = []
        for c in self._descendants():
            try:
                if c.is_visible() and c.element_info.control_type == "Button":
                    found.append(c)
            except Exception:
                pass
        return found

    @staticmethod
    def _matches_button(text: str, kind: str) -> bool:
        s = (text or "").casefold()
        voice = ("voice", "audio", "call", "phone", "appeler", "anrufen",
                 "llamar", "chiamata", "ligar", "gọi", "通話", "音声", "звон")
        video = ("video", "videocall", "videollamada", "videoanruf",
                 "vidéo", "视频", "ビデオ", "видео")
        hang = ("hang up", "end call", "end", "decline", "terminer",
                "beenden", "finalizar", "終了", "заверш")
        terms = video if kind == "video" else voice
        if kind == "hangup":
            return any(x in s for x in hang)
        return any(x in s for x in terms)

    def _invoke(self, control):
        try:
            control.invoke()
            return True
        except Exception:
            try:
                control.click()
                return True
            except Exception:
                return False

    def press_call(self, chat: Chat, call_type: str):
        if chat is None:
            return False, "no-button"
        # Refresh the window and require a visible named control.
        self.window = self._find_window() or self.window
        for button in self._buttons():
            try:
                label = button.window_text()
                aid = str(getattr(button.element_info, "automation_id", "") or "")
                if self._matches_button(label + " " + aid, call_type):
                    return (self._invoke(button), "uia")
            except Exception:
                continue
        return False, "no-button"

    def hangup(self):
        self.window = self._find_window() or self.window
        for button in self._buttons():
            try:
                label = button.window_text()
                aid = str(getattr(button.element_info, "automation_id", "") or "")
                if self._matches_button(label + " " + aid, "hangup"):
                    return self._invoke(button)
            except Exception:
                continue
        return False


class _UnavailableTransport:
    label = "WhatsApp Web"
    @staticmethod
    def usable():
        return False, "This generated core currently supports WhatsApp Desktop only."
    def diagnose(self, conf):
        return False, ["  ✗ WhatsApp Web transport is not implemented in this core."]


def transports_for_diagnosis(conf):
    return [WindowsDesktop, _UnavailableTransport]


def choose(conf):
    requested = conf.get("transport", "auto")
    if requested == "web":
        return None, "WhatsApp Web transport is not implemented; set transport to 'auto' or 'desktop'"
    usable, why = WindowsDesktop.usable()
    if usable:
        return WindowsDesktop, ""
    return None, why


def get(conf):
    cls, why = choose(conf)
    if cls is None:
        return None, why
    try:
        transport = cls()
        return transport, ""
    except Unsupported as exc:
        return None, str(exc)
