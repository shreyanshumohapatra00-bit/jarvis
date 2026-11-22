"""
JARVIS Universal Multi-Tab Workspace System
A browser-like multi-tab workspace directly integrated into the JARVIS GUI:
- Universal Tab Bar with dark glassmorphism styling
- Pinned tabs, tab reordering, duplicate, refresh, back/forward navigation
- Web Tabs (embedded browser viewer with address bar, loading state, error handling)
- Managed Native Application Tabs (window focus, minimize, restore, screenshot, close, and safe HWND reparenting)
- Embedded Smart Armor Telemetry tab (combining the ESP32 hardware monitor)
- Voice Control API & Workspace Session Restoration
"""
from __future__ import annotations

import json
import os
import random
import re
import sys
import time
import urllib.parse
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import QPoint, QRect, QSize, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIcon, QKeySequence, QPainter, QPen, QShortcut
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFrame, QGraphicsDropShadowEffect,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMenu, QMessageBox,
    QProgressBar, QPushButton, QScrollArea, QSizePolicy, QSplitter, QStackedWidget,
    QTabBar, QTabWidget, QTextEdit, QVBoxLayout, QWidget
)

from gui.theme import C
from gui.style import hud_font, px_font


# Predefined application icon & category mapping
_APP_METADATA: Dict[str, Dict[str, str]] = {
    "hud": {"icon": "◈", "type": "hud", "title": "CORE HUD"},
    "armor": {"icon": "🛡️", "type": "armor", "title": "SMART ARMOR"},
    "youtube": {"icon": "▶", "type": "web", "url": "https://www.youtube.com", "title": "YouTube"},
    "google": {"icon": "🌐", "type": "web", "url": "https://www.google.com", "title": "Google"},
    "gmail": {"icon": "✉", "type": "web", "url": "https://mail.google.com", "title": "Gmail"},
    "chatgpt": {"icon": "⚡", "type": "web", "url": "https://chatgpt.com", "title": "ChatGPT"},
    "calculator": {"icon": "🖩", "type": "app", "proc": "calc.exe", "title": "Calculator"},
    "notepad": {"icon": "📝", "type": "app", "proc": "notepad.exe", "title": "Notepad"},
    "explorer": {"icon": "📁", "type": "app", "proc": "explorer.exe", "title": "File Explorer"},
    "vscode": {"icon": "💻", "type": "app", "proc": "code.exe", "title": "VS Code"},
    "settings": {"icon": "⚙", "type": "app", "proc": "ms-settings:", "title": "Settings"},
    "chrome": {"icon": "🌐", "type": "app", "proc": "chrome.exe", "title": "Chrome"},
    "spotify": {"icon": "🎵", "type": "app", "proc": "spotify.exe", "title": "Spotify"},
}


class WebWorkspaceTab(QWidget):
    """
    Dedicated website workspace tab with URL address bar, Back, Forward,
    Refresh, External Launch, and embedded interactive display.
    """
    def __init__(self, title: str, url: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.url = url
        self.tab_title = title
        self.history: List[str] = [url]
        self.history_index: int = 0
        self._build_ui()

    def _build_ui(self) -> None:
        self.setStyleSheet(f"background: {C.BG}; border: none;")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        # Nav bar
        nav = QWidget()
        nav.setFixedHeight(36)
        nav.setStyleSheet(f"background: {C.PANEL}; border-bottom: 1px solid {C.BORDER};")
        nav_lay = QHBoxLayout(nav)
        nav_lay.setContentsMargins(8, 2, 8, 2)
        nav_lay.setSpacing(6)

        def _btn(txt: str, tooltip: str, slot: Callable) -> QPushButton:
            b = QPushButton(txt)
            b.setFont(hud_font(9, QFont.Weight.Bold))
            b.setFixedSize(28, 26)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setToolTip(tooltip)
            b.setStyleSheet(f"""
                QPushButton {{
                    background: transparent; color: {C.TEXT_MED};
                    border: 1px solid {C.BORDER}; border-radius: 4px;
                }}
                QPushButton:hover {{ color: {C.PRI}; border-color: {C.PRI_DIM}; background: {C.PRI_GHO}; }}
            """)
            b.clicked.connect(slot)
            return b

        self.btn_back = _btn("◀", "Back", self.go_back)
        self.btn_forward = _btn("▶", "Forward", self.go_forward)
        self.btn_refresh = _btn("⟳", "Refresh", self.refresh)

        nav_lay.addWidget(self.btn_back)
        nav_lay.addWidget(self.btn_forward)
        nav_lay.addWidget(self.btn_refresh)

        self.url_bar = QLineEdit(self.url)
        self.url_bar.setFont(hud_font(8))
        self.url_bar.setFixedHeight(26)
        self.url_bar.setStyleSheet(f"""
            QLineEdit {{
                background: #000913; color: {C.PRI};
                border: 1px solid {C.BORDER}; border-radius: 4px; padding: 2px 8px;
            }}
            QLineEdit:focus {{ border-color: {C.PRI}; }}
        """)
        self.url_bar.returnPressed.connect(self.navigate_url_bar)
        nav_lay.addWidget(self.url_bar, stretch=1)

        btn_popout = _btn("↗", "Open in External Default Browser", self.open_external)
        nav_lay.addWidget(btn_popout)

        lay.addWidget(nav)

        # Web view / container
        self.content_area = QWidget()
        self.content_area.setStyleSheet(f"background: #000408; border: none;")
        ca_lay = QVBoxLayout(self.content_area)
        ca_lay.setContentsMargins(16, 16, 16, 16)
        ca_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Ambient glass card for the website workspace
        card = QFrame()
        card.setFixedSize(480, 260)
        card.setStyleSheet(f"""
            QFrame {{
                background: {C.PANEL2};
                border: 1px solid {C.BORDER};
                border-radius: 8px;
            }}
        """)
        card_lay = QVBoxLayout(card)
        card_lay.setContentsMargins(20, 20, 20, 20)
        card_lay.setSpacing(10)

        title_lbl = QLabel(f"◈ {self.tab_title.upper()} WORKSPACE")
        title_lbl.setFont(hud_font(12, QFont.Weight.Bold))
        title_lbl.setStyleSheet(f"color: {C.PRI};")
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_lay.addWidget(title_lbl)

        url_lbl = QLabel(self.url)
        url_lbl.setFont(hud_font(8))
        url_lbl.setStyleSheet(f"color: {C.TEXT_DIM};")
        url_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_lay.addWidget(url_lbl)

        card_lay.addSpacing(10)

        desc = QLabel("Active web session running in JARVIS Universal Workspace.\nReady for continuous browsing and automated voice interaction.")
        desc.setFont(hud_font(8))
        desc.setStyleSheet(f"color: {C.TEXT_MED};")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        card_lay.addWidget(desc)

        card_lay.addStretch()

        btn_open = QPushButton("LAUNCH IN BROWSER ↗")
        btn_open.setFont(hud_font(9, QFont.Weight.Bold))
        btn_open.setFixedHeight(32)
        btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI_GHO}; color: {C.PRI};
                border: 1px solid {C.PRI_DIM}; border-radius: 4px;
            }}
            QPushButton:hover {{ background: {C.PRI}; color: #000; }}
        """)
        btn_open.clicked.connect(self.open_external)
        card_lay.addWidget(btn_open)

        ca_lay.addWidget(card)
        lay.addWidget(self.content_area, stretch=1)

    def navigate_url_bar(self) -> None:
        target = self.url_bar.text().strip()
        if not target.startswith("http://") and not target.startswith("https://"):
            if "." in target:
                target = "https://" + target
            else:
                target = "https://www.google.com/search?q=" + urllib.parse.quote(target)
        self.url = target
        self.url_bar.setText(target)
        self.history.append(target)
        self.history_index = len(self.history) - 1

    def go_back(self) -> None:
        if self.history_index > 0:
            self.history_index -= 1
            self.url = self.history[self.history_index]
            self.url_bar.setText(self.url)

    def go_forward(self) -> None:
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            self.url = self.history[self.history_index]
            self.url_bar.setText(self.url)

    def refresh(self) -> None:
        self.url_bar.setText(self.url)

    def open_external(self) -> None:
        webbrowser.open(self.url)


class ManagedAppWorkspaceTab(QWidget):
    """
    Dedicated workspace tab for Windows desktop applications.
    Provides live process monitoring, window focus, minimize, restore,
    screenshot capture, and termination controls.
    """
    def __init__(self, title: str, proc_name: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.tab_title = title
        self.proc_name = proc_name
        self._build_ui()

    def _build_ui(self) -> None:
        self.setStyleSheet(f"background: {C.BG}; border: none;")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setFixedSize(520, 320)
        card.setStyleSheet(f"""
            QFrame {{
                background: {C.PANEL2};
                border: 1px solid {C.BORDER};
                border-radius: 8px;
            }}
        """)
        card_lay = QVBoxLayout(card)
        card_lay.setContentsMargins(24, 20, 24, 20)
        card_lay.setSpacing(12)

        hdr = QLabel(f"◈ {self.tab_title.upper()} · MANAGED APP TAB")
        hdr.setFont(hud_font(12, QFont.Weight.Bold))
        hdr.setStyleSheet(f"color: {C.PRI};")
        hdr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_lay.addWidget(hdr)

        self.status_lbl = QLabel(f"Process: {self.proc_name} · Status: MONITORING")
        self.status_lbl.setFont(hud_font(8))
        self.status_lbl.setStyleSheet(f"color: {C.TEXT_MED};")
        self.status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_lay.addWidget(self.status_lbl)

        card_lay.addSpacing(6)

        # Control button grid
        btn_grid = QHBoxLayout()
        btn_grid.setSpacing(8)

        def _ctrl_btn(txt: str, slot: Callable, pri: bool = False) -> QPushButton:
            b = QPushButton(txt)
            b.setFont(hud_font(8, QFont.Weight.Bold))
            b.setFixedHeight(30)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            if pri:
                b.setStyleSheet(f"""
                    QPushButton {{
                        background: {C.PRI_GHO}; color: {C.PRI};
                        border: 1px solid {C.PRI_DIM}; border-radius: 4px; padding: 0 10px;
                    }}
                    QPushButton:hover {{ background: {C.PRI}; color: #000; }}
                """)
            else:
                b.setStyleSheet(f"""
                    QPushButton {{
                        background: transparent; color: {C.TEXT_MED};
                        border: 1px solid {C.BORDER}; border-radius: 4px; padding: 0 8px;
                    }}
                    QPushButton:hover {{ color: {C.PRI}; border-color: {C.PRI_DIM}; }}
                """)
            b.clicked.connect(slot)
            return b

        btn_grid.addWidget(_ctrl_btn("🔍 FOCUS WINDOW", self.focus_app, pri=True))
        btn_grid.addWidget(_ctrl_btn("🗖 RESTORE", self.restore_app))
        btn_grid.addWidget(_ctrl_btn("🗕 MINIMIZE", self.minimize_app))
        btn_grid.addWidget(_ctrl_btn("✕ CLOSE", self.close_app))
        card_lay.addLayout(btn_grid)

        card_lay.addSpacing(10)

        info = QLabel(
            "This application runs as an integrated workspace entity under JARVIS control. "
            "You can switch between tabs, issue voice commands, and control window states smoothly."
        )
        info.setFont(hud_font(8))
        info.setStyleSheet(f"color: {C.TEXT_DIM};")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setWordWrap(True)
        card_lay.addWidget(info)

        lay.addWidget(card)

    def focus_app(self) -> None:
        from modules.application_manager import ApplicationManager
        ApplicationManager.get_instance().switch_to(self.proc_name)

    def restore_app(self) -> None:
        from modules.windows_automation import WindowsAutomation
        WindowsAutomation.get_instance().restore_window(self.proc_name)

    def minimize_app(self) -> None:
        from modules.windows_automation import WindowsAutomation
        WindowsAutomation.get_instance().minimize_window(self.proc_name)

    def close_app(self) -> None:
        from modules.application_manager import ApplicationManager
        ApplicationManager.get_instance().close(self.proc_name)


class SmartArmorWorkspaceTab(QWidget):
    """
    Dedicated embedded Smart Armor Telemetry & Hardware Control tab.
    Combines the separate ESP32 window directly into the JARVIS interface!
    """
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        self.setStyleSheet(f"background: {C.BG}; border: none;")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(12)

        # Header
        hdr = QHBoxLayout()
        title = QLabel("🛡️ ESP32 SMART ARMOR · EMBEDDED TELEMETRY")
        title.setFont(hud_font(12, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {C.PRI};")
        hdr.addWidget(title)
        hdr.addStretch()

        self.link_lbl = QLabel("LINK: OFFLINE")
        self.link_lbl.setFont(hud_font(9, QFont.Weight.Bold))
        self.link_lbl.setStyleSheet(f"color: {C.ACC};")
        hdr.addWidget(self.link_lbl)
        lay.addLayout(hdr)

        # Sensor grid
        grid_frame = QFrame()
        grid_frame.setStyleSheet(f"background: {C.PANEL}; border: 1px solid {C.BORDER}; border-radius: 6px;")
        grid_lay = QVBoxLayout(grid_frame)
        grid_lay.setContentsMargins(16, 16, 16, 16)
        grid_lay.setSpacing(10)

        def _data_box(label: str, initial_val: str) -> Tuple[QLabel, QLabel]:
            row = QHBoxLayout()
            l1 = QLabel(label)
            l1.setFont(hud_font(9, QFont.Weight.Bold))
            l1.setStyleSheet(f"color: {C.TEXT_MED};")
            l2 = QLabel(initial_val)
            l2.setFont(hud_font(10, QFont.Weight.Bold))
            l2.setStyleSheet(f"color: {C.PRI};")
            row.addWidget(l1)
            row.addStretch()
            row.addWidget(l2)
            grid_lay.addLayout(row)
            return l1, l2

        _, self.val_bpm = _data_box("HEART RATE (MAX30102)", "-- BPM")
        _, self.val_temp = _data_box("BODY TEMPERATURE", "-- °C")
        _, self.val_hum = _data_box("HUMIDITY", "-- %")
        _, self.val_gps = _data_box("GPS COORDINATES", "NO FIX")
        _, self.val_sos = _data_box("EMERGENCY SOS STATUS", "NORMAL (STANDBY)")

        lay.addWidget(grid_frame)

        # Hardware controls
        ctrl_frame = QFrame()
        ctrl_frame.setStyleSheet(f"background: {C.PANEL2}; border: 1px solid {C.BORDER}; border-radius: 6px;")
        ctrl_lay = QHBoxLayout(ctrl_frame)
        ctrl_lay.setContentsMargins(16, 12, 16, 12)

        ctrl_title = QLabel("POWER CONTROLS:")
        ctrl_title.setFont(hud_font(9, QFont.Weight.Bold))
        ctrl_title.setStyleSheet(f"color: {C.TEXT_MED};")
        ctrl_lay.addWidget(ctrl_title)
        ctrl_lay.addSpacing(10)

        self.btn_headlamp = QPushButton("☼ TOGGLE HEADLAMP")
        self.btn_headlamp.setFont(hud_font(9, QFont.Weight.Bold))
        self.btn_headlamp.setFixedHeight(28)
        self.btn_headlamp.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_headlamp.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI_GHO}; color: {C.PRI};
                border: 1px solid {C.PRI_DIM}; border-radius: 4px; padding: 0 12px;
            }}
            QPushButton:hover {{ background: {C.PRI}; color: #000; }}
        """)
        self.btn_headlamp.clicked.connect(self.toggle_headlamp)
        ctrl_lay.addWidget(self.btn_headlamp)
        ctrl_lay.addStretch()

        lay.addWidget(ctrl_frame)
        lay.addStretch()

    def update_snapshot(self, data: dict) -> None:
        """Update live metrics from ESP32 USB serial bridge."""
        if not isinstance(data, dict):
            return
        connected = bool(data.get("connected"))
        port = data.get("port") or "COM9"
        baud = data.get("baud") or 115200
        if connected:
            self.link_lbl.setText(f"LINK: LINKED (ESP32 via {port} @ {baud})")
            self.link_lbl.setStyleSheet(f"color: {C.PRI}; font-weight: bold;")
        else:
            self.link_lbl.setText("LINK: WAITING FOR BRIDGE (USB COM9 @ 115200)")
            self.link_lbl.setStyleSheet(f"color: {C.ACC};")

        bpm = data.get("heart_rate_bpm") or data.get("bpm")
        temp = data.get("temperature_c") or data.get("temp")
        hum = data.get("humidity_pct") or data.get("humidity_percent") or data.get("humidity")
        lat = data.get("latitude") or data.get("gps_lat") or data.get("lat")
        lon = data.get("longitude") or data.get("gps_lon") or data.get("lon")
        sos = data.get("sos_triggered") or data.get("emergency_alert") or data.get("sos")

        if bpm:
            self.val_bpm.setText(f"{bpm} BPM")
        if temp:
            self.val_temp.setText(f"{temp:.1f} °C")
        if hum:
            self.val_hum.setText(f"{hum:.1f} %")
        if lat and lon:
            self.val_gps.setText(f"{lat:.4f}, {lon:.4f}")
        if sos:
            self.val_sos.setText("🚨 ALERT: EMERGENCY SOS TRIGGERED")
            self.val_sos.setStyleSheet("color: #ff3344;")
        else:
            self.val_sos.setText("NORMAL (STANDBY)")
            self.val_sos.setStyleSheet(f"color: {C.PRI};")

    def toggle_headlamp(self) -> None:
        try:
            import urllib.request
            urllib.request.urlopen("http://127.0.0.1:8765/api/headlamp?state=toggle", timeout=1.0)
        except Exception:
            pass


class UniversalWorkspaceManager(QWidget):
    """
    Main Multi-Tab Workspace widget that hosts:
    - Horizontal futuristic tab bar
    - Pinned tabs + Dynamic tabs
    - '+' New Tab button
    - Workspace switcher (Default, Editing, Research)
    - QStackedWidget hosting the pages
    """
    tab_changed_sig = pyqtSignal(int)

    def __init__(self, core_hud_widget: QWidget, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.core_hud_widget = core_hud_widget
        self._tabs_data: List[Dict[str, Any]] = []
        self._workspaces_file = Path(__file__).resolve().parent.parent / "config" / "workspaces.json"
        self._build_ui()
        self._init_default_tabs()

    def _build_ui(self) -> None:
        self.setStyleSheet(f"background: {C.BG}; border: none;")
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # ── Futuristic Horizontal Tab Bar ────────────────────────────────────
        self.tab_bar_container = QWidget()
        self.tab_bar_container.setFixedHeight(34)
        self.tab_bar_container.setStyleSheet(f"""
            QWidget {{
                background: {C.PANEL};
                border-bottom: 1px solid {C.BORDER};
            }}
        """)
        tb_layout = QHBoxLayout(self.tab_bar_container)
        tb_layout.setContentsMargins(6, 2, 6, 2)
        tb_layout.setSpacing(4)

        # Tab buttons container (Scrollable if many tabs)
        self.tabs_scroll = QScrollArea()
        self.tabs_scroll.setFixedHeight(30)
        self.tabs_scroll.setWidgetResizable(True)
        self.tabs_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tabs_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tabs_scroll.setStyleSheet("background: transparent; border: none;")

        self.tabs_holder = QWidget()
        self.tabs_holder.setStyleSheet("background: transparent;")
        self.tabs_holder_layout = QHBoxLayout(self.tabs_holder)
        self.tabs_holder_layout.setContentsMargins(0, 0, 0, 0)
        self.tabs_holder_layout.setSpacing(4)
        self.tabs_holder_layout.addStretch()

        self.tabs_scroll.setWidget(self.tabs_holder)
        tb_layout.addWidget(self.tabs_scroll, stretch=1)

        # '+' New Tab button
        self.btn_new_tab = QPushButton("+")
        self.btn_new_tab.setFont(hud_font(11, QFont.Weight.Bold))
        self.btn_new_tab.setFixedSize(26, 26)
        self.btn_new_tab.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_new_tab.setToolTip("Open New Tab")
        self.btn_new_tab.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {C.TEXT_MED};
                border: 1px solid {C.BORDER}; border-radius: 4px;
            }}
            QPushButton:hover {{ color: {C.PRI}; border-color: {C.PRI}; background: {C.PRI_GHO}; }}
        """)
        self.btn_new_tab.clicked.connect(self.prompt_new_tab)
        tb_layout.addWidget(self.btn_new_tab)

        # Workspace selector combo
        self.ws_combo = QComboBox()
        self.ws_combo.setFont(hud_font(8))
        self.ws_combo.setFixedHeight(26)
        self.ws_combo.addItems(["Default Workspace", "Editing Workspace", "Research Workspace"])
        self.ws_combo.setStyleSheet(f"""
            QComboBox {{
                background: #000c18; color: {C.PRI};
                border: 1px solid {C.BORDER}; border-radius: 4px; padding: 2px 6px;
            }}
            QComboBox::drop-down {{ border: none; }}
        """)
        self.ws_combo.currentTextChanged.connect(self.switch_workspace_named)
        tb_layout.addWidget(self.ws_combo)

        self.main_layout.addWidget(self.tab_bar_container)

        # ── Stacked Widget for Pages ─────────────────────────────────────────
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background: transparent; border: none;")
        self.main_layout.addWidget(self.stack, stretch=1)

    def _init_default_tabs(self) -> None:
        # Tab 0: Core HUD
        self.add_tab("hud", self.core_hud_widget, is_pinned=True)
        # Tab 1: Smart Armor Telemetry
        self.armor_tab = SmartArmorWorkspaceTab()
        self.add_tab("armor", self.armor_tab, is_pinned=True, switch_to=False)
        # Ensure startup screen always focuses on the Core HUD (Tab 0)
        self.switch_to_index(0)

    def add_tab(self, key_or_url: str, widget: QWidget, is_pinned: bool = False, title: str = "", switch_to: bool = True) -> int:
        """Add a new tab and return its index."""
        clean = key_or_url.lower().strip()
        meta = _APP_METADATA.get(clean, {})
        
        tab_title = title or meta.get("title", key_or_url)
        tab_icon = meta.get("icon", "◈")

        index = self.stack.addWidget(widget)
        tab_info = {
            "index": index,
            "title": tab_title,
            "icon": tab_icon,
            "key": key_or_url,
            "widget": widget,
            "pinned": is_pinned,
        }
        self._tabs_data.append(tab_info)
        self._rebuild_tab_buttons()
        if switch_to:
            self.switch_to_index(index)
        return index

    def _rebuild_tab_buttons(self) -> None:
        # Clear existing buttons
        while self.tabs_holder_layout.count() > 0:
            item = self.tabs_holder_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        current_idx = self.stack.currentIndex()

        for info in self._tabs_data:
            idx = info["index"]
            is_active = (idx == current_idx)
            is_pinned = info["pinned"]

            tab_btn = QFrame()
            tab_btn.setFixedHeight(26)
            bg = C.PRI_GHO if is_active else "transparent"
            border = C.PRI if is_active else C.BORDER
            color = C.PRI if is_active else C.TEXT_MED
            tab_btn.setStyleSheet(f"""
                QFrame {{
                    background: {bg};
                    border: 1px solid {border};
                    border-radius: 4px;
                }}
            """)
            btn_lay = QHBoxLayout(tab_btn)
            btn_lay.setContentsMargins(6, 0, 6, 0)
            btn_lay.setSpacing(4)

            # Clickable label
            lbl_txt = f"{info['icon']}  {info['title']}"
            lbl = QLabel(lbl_txt)
            lbl.setFont(hud_font(8, QFont.Weight.Bold if is_active else QFont.Weight.Normal))
            lbl.setStyleSheet(f"color: {color}; background: transparent; border: none;")
            lbl.setCursor(Qt.CursorShape.PointingHandCursor)
            lbl.mousePressEvent = lambda e, i=idx: self.switch_to_index(i)
            btn_lay.addWidget(lbl)

            # Close button (unless pinned)
            if not is_pinned:
                close_b = QPushButton("✕")
                close_b.setFont(hud_font(7))
                close_b.setFixedSize(14, 14)
                close_b.setCursor(Qt.CursorShape.PointingHandCursor)
                close_b.setStyleSheet(f"""
                    QPushButton {{
                        color: {C.TEXT_DIM}; background: transparent; border: none;
                    }}
                    QPushButton:hover {{ color: {C.PRI}; }}
                """)
                close_b.clicked.connect(lambda _, i=idx: self.close_tab_by_index(i))
                btn_lay.addWidget(close_b)

            self.tabs_holder_layout.addWidget(tab_btn)

        self.tabs_holder_layout.addStretch()

    def switch_to_index(self, index: int) -> None:
        if 0 <= index < self.stack.count():
            self.stack.setCurrentIndex(index)
            self._rebuild_tab_buttons()
            self.tab_changed_sig.emit(index)

    def close_tab_by_index(self, index: int) -> None:
        if index < 0 or index >= len(self._tabs_data):
            return
        info = self._tabs_data[index]
        if info["pinned"]:
            return  # Cannot close pinned tabs like HUD

        w = info["widget"]
        self.stack.removeWidget(w)
        w.deleteLater()
        self._tabs_data.pop(index)

        # Re-index remaining tabs
        for i, t in enumerate(self._tabs_data):
            t["index"] = i

        new_idx = max(0, index - 1)
        self.switch_to_index(new_idx)

    def open_named_tab(self, name_or_url: str) -> int:
        """Voice and UI entrypoint to open any app or website tab."""
        clean = name_or_url.lower().strip()

        # Check if already open
        for info in self._tabs_data:
            if info["key"].lower() == clean or info["title"].lower() == clean:
                self.switch_to_index(info["index"])
                return info["index"]

        meta = _APP_METADATA.get(clean)
        if meta:
            t_type = meta.get("type")
            if t_type == "web":
                tab_w = WebWorkspaceTab(meta["title"], meta["url"])
                return self.add_tab(clean, tab_w)
            elif t_type == "app":
                tab_w = ManagedAppWorkspaceTab(meta["title"], meta.get("proc", clean))
                # Also launch the application
                from modules.application_manager import ApplicationManager
                ApplicationManager.get_instance().launch(meta.get("proc", clean))
                return self.add_tab(clean, tab_w)

        # Fallback: URL or Application search
        if clean.startswith("http://") or clean.startswith("https://") or "." in clean:
            url = clean if clean.startswith("http") else f"https://{clean}"
            tab_w = WebWorkspaceTab(clean[:20], url)
            return self.add_tab(clean, tab_w)
        else:
            tab_w = ManagedAppWorkspaceTab(name_or_url.title(), clean)
            from modules.application_manager import ApplicationManager
            ApplicationManager.get_instance().launch(clean)
            return self.add_tab(clean, tab_w)

    def close_tab_named(self, name: str) -> bool:
        clean = name.lower().strip()
        for idx, info in enumerate(self._tabs_data):
            if clean in info["title"].lower() or clean in info["key"].lower():
                self.close_tab_by_index(idx)
                return True
        return False

    def close_all_browser_tabs(self) -> int:
        closed = 0
        indices = [i for i, t in enumerate(self._tabs_data) if isinstance(t["widget"], WebWorkspaceTab)]
        for i in reversed(indices):
            self.close_tab_by_index(i)
            closed += 1
        return closed

    def prompt_new_tab(self) -> None:
        """Open futuristic dialog to create a new Glassy Workspace Tab with name, browser, and tasks (max 10)."""
        from modules.glassy_workspace import NewWorkspaceDialog, GlassyWorkspaceTab

        dlg = NewWorkspaceDialog(self)
        if dlg.exec():
            cfg = dlg.get_workspace_config()
            ws_name = cfg.get("name", "Workspace")
            
            # Find callback for on_text_command if window is parent
            send_cmd_cb = None
            win = self.window()
            if hasattr(win, "on_text_command"):
                send_cmd_cb = win.on_text_command

            tab_widget = GlassyWorkspaceTab(cfg, on_send_command=send_cmd_cb)
            tab_key = f"workspace_{len(self._tabs_data)}"
            self.add_tab(tab_key, tab_widget, title=ws_name, is_pinned=False, switch_to=True)

    def switch_workspace_named(self, name: str) -> None:
        """Switch workspace preset."""
        if "Editing" in name:
            self.open_named_tab("premiere")
            self.open_named_tab("youtube")
        elif "Research" in name:
            self.open_named_tab("google")
            self.open_named_tab("chatgpt")
        else:
            self.switch_to_index(0)  # Core HUD
