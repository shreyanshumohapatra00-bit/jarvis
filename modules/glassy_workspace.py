"""
Glassmorphic Workspace Dialog and Interactive Chat & Task Manager Tab.
Features:
1. Glassy Creation Dialog: Workspace name input, browser toggle, and task definitions (max 10).
2. Glassy Chat & Task Manager Tab (GlassyWorkspaceTab):
   - Dual-personality AI assistant (Roast & Empathy, with dynamic Stark sarcasm vs supportive ally).
   - Up to 10 interactive tasks with checkboxes, status, and live completion tracking.
   - Feature 1: AI Task Auto-Decomposition (break down big goals into actionable steps).
   - Feature 2: Workspace Pomodoro / Cyber Timer with focus sound/visual cues.
   - Feature 3: Task Completion XP & Arc Reactor / Armor Integrity progression bar.
   - Feature 4: Instant Split-View (Chat & Tasks on left, Embedded Webview on right).
   - Feature 5: Session Snapshot & Auto-Save persistence.
"""
from __future__ import annotations

import json
import os
import random
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import QPoint, QRect, QSize, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPen
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton,
    QScrollArea, QSizePolicy, QSplitter, QTextEdit, QVBoxLayout, QWidget
)

from gui.theme import C
from gui.style import hud_font, px_font


ROAST_LINES = [
    "Oh, another task added? At this rate, the Mark LXXXV will assemble itself before you finish task #1, sir.",
    "I'm analyzing your focus levels... let's just say my arc reactor generates more output in sleep mode.",
    "Are we actually working on this workspace today, or is this another high-tech procrastination session?",
    "Fascinating strategy, sir. Staring at the screen usually accomplishes wonders.",
    "Don't worry, I won't tell Pepper you spent 20 minutes renaming a workspace.",
    "I see you added a task. Should I schedule its completion for the next century, boss?",
    "Your typing speed suggests you are either solving quantum mechanics or contemplating an afternoon nap.",
    "Task overdue? Even a Commodore 64 would have compiled this by now.",
]

EMPATHY_LINES = [
    "Outstanding progress, boss. Every completed objective brings us closer to perfection.",
    "Take a breath, sir. You've been pushing hard—telemetry and systems are holding solid.",
    "Impressive momentum! Even Mr. Stark would have raised a glass to that milestone.",
    "I've logged that completion. You're making real headway today, keep that rhythm.",
    "Remember to stay hydrated and pace yourself. Genius requires stamina.",
    "Task executed flawlessly. Arc Reactor power is stabilizing at optimal levels.",
    "I am right here with you, sir. Let's conquer the next objective together.",
    "Solid execution! Diagnostics show your workflow efficiency is up by 42% today.",
]

AI_DECOMPOSE_PRESETS = {
    "esp32": [
        "Connect ESP32 via USB to laptop (verify COM9 @ 115200 baud)",
        "Open Serial Monitor and verify JSON telemetry broadcast",
        "Verify Heart Rate (MAX30102) & Temp sensor readings",
        "Test physical SOS push button trigger",
        "Check headlamp power relay toggle",
        "Confirm bi-directional bridge connection on localhost:8765"
    ],
    "research": [
        "Define core problem statement and target goals",
        "Gather documentation and architectural references",
        "Evaluate top 3 engineering or design alternatives",
        "Draft implementation spec and edge case matrix",
        "Run prototype benchmark and synthesize findings"
    ],
    "code": [
        "Inspect repository structure and active branches",
        "Write unit tests covering edge cases",
        "Implement core algorithm / feature logic",
        "Test build and verify zero regressions",
        "Document API signatures and update setup notes"
    ]
}


class NewWorkspaceDialog(QDialog):
    """
    Glassmorphic futuristic dialog to configure a new workspace:
    - Name of workspace
    - Option to open integrated browser (with URL)
    - Add tasks to it (max up to 10)
    """
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("NEW WORKSPACE PROTOCOL")
        self.setFixedSize(540, 680)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._task_inputs: List[QLineEdit] = []
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)

        # Glass Container
        glass = QFrame()
        glass.setStyleSheet(f"""
            QFrame {{
                background: rgba(3, 15, 26, 0.95);
                border: 1px solid {C.PRI};
                border-radius: 12px;
            }}
        """)
        outer.addWidget(glass)

        lay = QVBoxLayout(glass)
        lay.setContentsMargins(20, 18, 20, 20)
        lay.setSpacing(12)

        # Title bar
        hbar = QHBoxLayout()
        title_lbl = QLabel("◈ INITIALIZE NEW WORKSPACE")
        title_lbl.setFont(hud_font(12, QFont.Weight.Bold))
        title_lbl.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")
        hbar.addWidget(title_lbl)
        hbar.addStretch()

        btn_close = QPushButton("✕")
        btn_close.setFont(hud_font(10, QFont.Weight.Bold))
        btn_close.setFixedSize(28, 26)
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {C.TEXT_MED}; border: 1px solid {C.BORDER}; border-radius: 4px;
            }}
            QPushButton:hover {{ color: #ff4466; border-color: #ff4466; background: rgba(255,68,102,0.15); }}
        """)
        btn_close.clicked.connect(self.reject)
        hbar.addWidget(btn_close)
        lay.addLayout(hbar)

        # Separator line
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"border-top: 1px solid {C.BORDER}; background: transparent;")
        lay.addWidget(sep)

        # 1. Name of the workspace
        lbl_name = QLabel("WORKSPACE IDENTIFIER / NAME:")
        lbl_name.setFont(hud_font(8, QFont.Weight.Bold))
        lbl_name.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent; border: none;")
        lay.addWidget(lbl_name)

        self.name_edit = QLineEdit()
        self.name_edit.setFont(hud_font(10, QFont.Weight.Bold))
        self.name_edit.setText("Project Mark-LVI")
        self.name_edit.setFixedHeight(34)
        self.name_edit.setStyleSheet(f"""
            QLineEdit {{
                background: rgba(0, 20, 36, 0.85); color: {C.PRI};
                border: 1px solid {C.BORDER}; border-radius: 6px; padding: 4px 10px;
            }}
            QLineEdit:focus {{ border-color: {C.PRI}; }}
        """)
        lay.addWidget(self.name_edit)

        # 2. Browser Options
        self.chk_browser = QCheckBox("OPEN EMBEDDED BROWSER IN THIS WORKSPACE")
        self.chk_browser.setChecked(True)
        self.chk_browser.setFont(hud_font(9, QFont.Weight.Bold))
        self.chk_browser.setStyleSheet(f"""
            QCheckBox {{
                color: {C.PRI}; background: transparent; border: none; spacing: 8px;
            }}
            QCheckBox::indicator {{
                width: 16px; height: 16px; border: 1px solid {C.PRI}; border-radius: 3px; background: rgba(0, 20, 36, 0.8);
            }}
            QCheckBox::indicator:checked {{
                background: {C.PRI}; image: none;
            }}
        """)
        lay.addWidget(self.chk_browser)

        brow_row = QHBoxLayout()
        brow_row.setSpacing(8)
        self.combo_browser = QComboBox()
        self.combo_browser.setFont(hud_font(8))
        self.combo_browser.setFixedHeight(28)
        self.combo_browser.addItems(["Google Search", "YouTube", "GitHub", "Custom URL"])
        self.combo_browser.setStyleSheet(f"""
            QComboBox {{
                background: rgba(0, 20, 36, 0.85); color: {C.PRI};
                border: 1px solid {C.BORDER}; border-radius: 4px; padding: 2px 8px;
            }}
        """)
        self.url_edit = QLineEdit("https://www.google.com")
        self.url_edit.setFont(hud_font(8))
        self.url_edit.setFixedHeight(28)
        self.url_edit.setStyleSheet(f"""
            QLineEdit {{
                background: rgba(0, 20, 36, 0.85); color: {C.WHITE};
                border: 1px solid {C.BORDER}; border-radius: 4px; padding: 2px 8px;
            }}
        """)
        self.combo_browser.currentTextChanged.connect(self._on_preset_changed)
        self.chk_browser.toggled.connect(lambda on: (self.combo_browser.setEnabled(on), self.url_edit.setEnabled(on)))

        brow_row.addWidget(self.combo_browser)
        brow_row.addWidget(self.url_edit, stretch=1)
        lay.addLayout(brow_row)

        # 3. Tasks Configuration (Max 10)
        t_header = QHBoxLayout()
        lbl_tasks = QLabel("OBJECTIVES & TASKS (MAX UP TO 10):")
        lbl_tasks.setFont(hud_font(8, QFont.Weight.Bold))
        lbl_tasks.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent; border: none;")
        t_header.addWidget(lbl_tasks)

        self.lbl_task_count = QLabel("(3/10)")
        self.lbl_task_count.setFont(hud_font(8, QFont.Weight.Bold))
        self.lbl_task_count.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")
        t_header.addWidget(self.lbl_task_count)
        t_header.addStretch()

        btn_add_task = QPushButton("+ ADD TASK")
        btn_add_task.setFont(hud_font(8, QFont.Weight.Bold))
        btn_add_task.setFixedHeight(24)
        btn_add_task.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add_task.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI_GHO}; color: {C.PRI}; border: 1px solid {C.PRI_DIM}; border-radius: 4px; padding: 0 8px;
            }}
            QPushButton:hover {{ background: {C.PRI}; color: #000; }}
        """)
        btn_add_task.clicked.connect(self._add_task_field)
        t_header.addWidget(btn_add_task)
        lay.addLayout(t_header)

        # Scrollable Task list
        self.task_scroll = QScrollArea()
        self.task_scroll.setWidgetResizable(True)
        self.task_scroll.setStyleSheet("background: transparent; border: 1px solid rgba(0, 229, 255, 0.15); border-radius: 6px;")
        
        self.task_container = QWidget()
        self.task_container.setStyleSheet("background: transparent;")
        self.task_lay = QVBoxLayout(self.task_container)
        self.task_lay.setContentsMargins(8, 8, 8, 8)
        self.task_lay.setSpacing(6)
        self.task_scroll.setWidget(self.task_container)
        lay.addWidget(self.task_scroll, stretch=1)

        # Add initial sample tasks
        initial_tasks = [
            "Calibrate Mark-LVI ESP32 USB telemetry via COM9",
            "Verify real-time sensor JSON packets & headlamp controls",
            "Review HUD glassmorphic telemetry logs"
        ]
        for t in initial_tasks:
            self._add_task_field(t)

        # Bottom buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        btn_cancel = QPushButton("CANCEL")
        btn_cancel.setFont(hud_font(9, QFont.Weight.Bold))
        btn_cancel.setFixedHeight(34)
        btn_cancel.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {C.TEXT_MED}; border: 1px solid {C.BORDER}; border-radius: 6px;
            }}
            QPushButton:hover {{ color: {C.WHITE}; border-color: {C.TEXT_MED}; }}
        """)
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)

        btn_create = QPushButton("INITIALIZE WORKSPACE ◈")
        btn_create.setFont(hud_font(9, QFont.Weight.Bold))
        btn_create.setFixedHeight(34)
        btn_create.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_create.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI}; color: #000913; border: 1px solid {C.PRI}; border-radius: 6px; font-weight: bold;
            }}
            QPushButton:hover {{ background: #40eeff; }}
        """)
        btn_create.clicked.connect(self.accept)
        btn_row.addWidget(btn_create, stretch=1)
        lay.addLayout(btn_row)

    def _on_preset_changed(self, text: str) -> None:
        urls = {
            "Google Search": "https://www.google.com",
            "YouTube": "https://www.youtube.com",
            "GitHub": "https://github.com",
        }
        if text in urls:
            self.url_edit.setText(urls[text])

    def _add_task_field(self, default_text: str = "") -> None:
        if len(self._task_inputs) >= 10:
            QMessageBox.information(self, "Limit Reached", "Maximum of 10 tasks allowed per workspace.")
            return

        idx = len(self._task_inputs) + 1
        row = QWidget()
        row_lay = QHBoxLayout(row)
        row_lay.setContentsMargins(0, 0, 0, 0)
        row_lay.setSpacing(6)

        num_lbl = QLabel(f"#{idx}")
        num_lbl.setFont(hud_font(8, QFont.Weight.Bold))
        num_lbl.setStyleSheet(f"color: {C.PRI}; min-width: 22px;")
        row_lay.addWidget(num_lbl)

        inp = QLineEdit(default_text)
        inp.setPlaceholderText(f"Objective {idx}...")
        inp.setFont(hud_font(9))
        inp.setFixedHeight(28)
        inp.setStyleSheet(f"""
            QLineEdit {{
                background: rgba(0, 15, 28, 0.8); color: {C.WHITE};
                border: 1px solid {C.BORDER}; border-radius: 4px; padding: 2px 8px;
            }}
            QLineEdit:focus {{ border-color: {C.PRI}; }}
        """)
        row_lay.addWidget(inp, stretch=1)
        self._task_inputs.append(inp)

        self.task_lay.addWidget(row)
        self.lbl_task_count.setText(f"({len(self._task_inputs)}/10)")

    def get_workspace_config(self) -> Dict[str, Any]:
        tasks = [inp.text().strip() for inp in self._task_inputs if inp.text().strip()]
        return {
            "name": self.name_edit.text().strip() or "Custom Workspace",
            "open_browser": self.chk_browser.isChecked(),
            "browser_url": self.url_edit.text().strip() or "https://www.google.com",
            "browser_title": self.combo_browser.currentText(),
            "tasks": tasks[:10]
        }


class GlassyWorkspaceTab(QWidget):
    """
    State-of-the-art Glassmorphic Workspace Tab containing:
    1. Personality Mode AI Assistant (Dynamic Roast & Empathy Modes).
    2. Interactive Task Manager (up to 10 tasks with check-off & XP progression).
    3. Feature 1: AI Task Auto-Decomposition.
    4. Feature 2: Workspace Pomodoro / Focus Timer.
    5. Feature 3: Arc Reactor / Armor Integrity Progress Level.
    6. Feature 4: Split-Screen View (Chat & Task Hub on Left, Browser on Right).
    7. Feature 5: Auto-Save & Snapshot Persistence.
    """
    def __init__(self, config: Dict[str, Any], on_send_command: Optional[Callable[[str], None]] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.config = config
        self.ws_name = config.get("name", "Workspace")
        self.open_browser = config.get("open_browser", False)
        self.browser_url = config.get("browser_url", "https://www.google.com")
        self.browser_title = config.get("browser_title", "Browser")
        self.tasks_data: List[Dict[str, Any]] = [
            {"id": i, "text": t, "done": False} for i, t in enumerate(config.get("tasks", []))
        ]
        self.on_send_command = on_send_command
        self.personality_mode = "ADAPTIVE"  # "ADAPTIVE", "ROAST", "EMPATHY"
        self.timer_seconds = 25 * 60
        self.timer_running = False
        self.storage_file = Path(__file__).resolve().parent.parent / "config" / "workspaces_state.json"

        self._build_ui()
        self._init_timer()
        self._load_saved_state()
        self._trigger_welcome_message()

    def _build_ui(self) -> None:
        self.setStyleSheet(f"background: {C.BG}; border: none;")
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)

        # Splitter to allow adjusting width between Chat/Tasks and Browser
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setHandleWidth(8)
        self.splitter.setStyleSheet(f"""
            QSplitter::handle {{ background: rgba(0, 229, 255, 0.1); border-radius: 4px; }}
            QSplitter::handle:hover {{ background: {C.PRI_DIM}; }}
        """)
        main_layout.addWidget(self.splitter)

        # ── Left Glass Container: Chat & Tasks Hub ───────────────────────────
        self.left_hub = QFrame()
        self.left_hub.setStyleSheet(f"""
            QFrame#LeftHub {{
                background: rgba(3, 14, 25, 0.88);
                border: 1px solid {C.BORDER};
                border-radius: 10px;
            }}
        """)
        self.left_hub.setObjectName("LeftHub")
        hub_lay = QVBoxLayout(self.left_hub)
        hub_lay.setContentsMargins(14, 12, 14, 12)
        hub_lay.setSpacing(10)

        # 1. Header with Workspace Title & Arc Reactor Level
        hdr = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.title_lbl = QLabel(f"◈ {self.ws_name.upper()}")
        self.title_lbl.setFont(hud_font(12, QFont.Weight.Bold))
        self.title_lbl.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")
        title_box.addWidget(self.title_lbl)

        self.xp_lbl = QLabel("ARC REACTOR LEVEL: STANDBY (0/100 XP)")
        self.xp_lbl.setFont(hud_font(8, QFont.Weight.Bold))
        self.xp_lbl.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent; border: none;")
        title_box.addWidget(self.xp_lbl)
        hdr.addLayout(title_box)
        hdr.addStretch()

        # Personality Mode Switcher
        lbl_pmode = QLabel("MOOD:")
        lbl_pmode.setFont(hud_font(8, QFont.Weight.Bold))
        lbl_pmode.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent; border: none;")
        hdr.addWidget(lbl_pmode)

        self.combo_personality = QComboBox()
        self.combo_personality.setFont(hud_font(8, QFont.Weight.Bold))
        self.combo_personality.setFixedHeight(26)
        self.combo_personality.addItems(["ADAPTIVE", "SAVAGE ROAST", "EMPATHIC ALLY"])
        self.combo_personality.setStyleSheet(f"""
            QComboBox {{
                background: rgba(0, 24, 44, 0.9); color: {C.PRI};
                border: 1px solid {C.BORDER}; border-radius: 4px; padding: 2px 6px;
            }}
        """)
        self.combo_personality.currentTextChanged.connect(self._on_personality_changed)
        hdr.addWidget(self.combo_personality)
        hub_lay.addLayout(hdr)

        # Arc Reactor XP Progress Bar (Feature 3)
        self.prog_xp = QProgressBar()
        self.prog_xp.setFixedHeight(7)
        self.prog_xp.setTextVisible(False)
        self.prog_xp.setRange(0, 100)
        self.prog_xp.setValue(0)
        self.prog_xp.setStyleSheet(f"""
            QProgressBar {{
                background: rgba(0, 10, 20, 0.8); border: 1px solid {C.BORDER}; border-radius: 3px;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00e5ff, stop:1 #00ffaa);
                border-radius: 2px;
            }}
        """)
        hub_lay.addWidget(self.prog_xp)

        # 2. Pomodoro Cyber Focus Timer Bar (Feature 2)
        timer_box = QFrame()
        timer_box.setStyleSheet(f"""
            QFrame {{
                background: rgba(0, 20, 36, 0.6);
                border: 1px solid rgba(0, 229, 255, 0.2);
                border-radius: 6px;
            }}
        """)
        tb_lay = QHBoxLayout(timer_box)
        tb_lay.setContentsMargins(10, 4, 10, 4)
        tb_lay.setSpacing(8)

        lbl_ticon = QLabel("⏳ FOCUS:")
        lbl_ticon.setFont(hud_font(8, QFont.Weight.Bold))
        lbl_ticon.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent; border: none;")
        tb_lay.addWidget(lbl_ticon)

        self.timer_disp = QLabel("25:00")
        self.timer_disp.setFont(hud_font(10, QFont.Weight.Bold))
        self.timer_disp.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")
        tb_lay.addWidget(self.timer_disp)

        self.btn_timer_toggle = QPushButton("START")
        self.btn_timer_toggle.setFont(hud_font(8, QFont.Weight.Bold))
        self.btn_timer_toggle.setFixedHeight(22)
        self.btn_timer_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_timer_toggle.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI_GHO}; color: {C.PRI}; border: 1px solid {C.PRI_DIM}; border-radius: 3px; padding: 0 8px;
            }}
            QPushButton:hover {{ background: {C.PRI}; color: #000; }}
        """)
        self.btn_timer_toggle.clicked.connect(self._toggle_timer)
        tb_lay.addWidget(self.btn_timer_toggle)

        btn_timer_reset = QPushButton("RESET")
        btn_timer_reset.setFont(hud_font(8))
        btn_timer_reset.setFixedHeight(22)
        btn_timer_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_timer_reset.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {C.TEXT_DIM}; border: 1px solid {C.BORDER}; border-radius: 3px; padding: 0 6px;
            }}
            QPushButton:hover {{ color: {C.WHITE}; }}
        """)
        btn_timer_reset.clicked.connect(self._reset_timer)
        tb_lay.addWidget(btn_timer_reset)
        tb_lay.addStretch()

        # AI Decompose Trigger Button (Feature 1)
        btn_ai_decompose = QPushButton("⚡ AI TASK BREAKDOWN")
        btn_ai_decompose.setFont(hud_font(8, QFont.Weight.Bold))
        btn_ai_decompose.setFixedHeight(22)
        btn_ai_decompose.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_ai_decompose.setToolTip("Let JARVIS decompose your workspace goal into actionable sub-tasks")
        btn_ai_decompose.setStyleSheet(f"""
            QPushButton {{
                background: rgba(0, 255, 170, 0.12); color: #00ffaa;
                border: 1px solid rgba(0, 255, 170, 0.4); border-radius: 3px; padding: 0 8px;
            }}
            QPushButton:hover {{ background: #00ffaa; color: #000; }}
        """)
        btn_ai_decompose.clicked.connect(self._prompt_ai_decompose)
        tb_lay.addWidget(btn_ai_decompose)

        hub_lay.addWidget(timer_box)

        # 3. Middle Section: Splitter between Tasks List and Chat
        inner_split = QSplitter(Qt.Orientation.Vertical)
        inner_split.setHandleWidth(6)
        inner_split.setStyleSheet("QSplitter::handle { background: transparent; }")

        # Top: Tasks Container (Max 10)
        task_widget = QWidget()
        task_lay = QVBoxLayout(task_widget)
        task_lay.setContentsMargins(0, 0, 0, 0)
        task_lay.setSpacing(4)

        thdr = QHBoxLayout()
        lbl_t_title = QLabel("WORKSPACE OBJECTIVES:")
        lbl_t_title.setFont(hud_font(8, QFont.Weight.Bold))
        lbl_t_title.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent; border: none;")
        thdr.addWidget(lbl_t_title)

        self.lbl_t_progress = QLabel(f"0/{len(self.tasks_data)} Completed")
        self.lbl_t_progress.setFont(hud_font(8, QFont.Weight.Bold))
        self.lbl_t_progress.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")
        thdr.addWidget(self.lbl_t_progress)
        thdr.addStretch()

        btn_inline_add = QPushButton("+ TASK")
        btn_inline_add.setFont(hud_font(7, QFont.Weight.Bold))
        btn_inline_add.setFixedHeight(20)
        btn_inline_add.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {C.PRI}; border: 1px solid {C.BORDER}; border-radius: 3px; padding: 0 6px;
            }}
            QPushButton:hover {{ background: {C.PRI_GHO}; border-color: {C.PRI}; }}
        """)
        btn_inline_add.clicked.connect(self._inline_add_task)
        thdr.addWidget(btn_inline_add)
        task_lay.addLayout(thdr)

        self.task_scroll = QScrollArea()
        self.task_scroll.setWidgetResizable(True)
        self.task_scroll.setFixedHeight(140)
        self.task_scroll.setStyleSheet(f"""
            QScrollArea {{
                background: rgba(0, 10, 20, 0.7); border: 1px solid {C.BORDER}; border-radius: 6px;
            }}
        """)
        self.task_list_container = QWidget()
        self.task_list_container.setStyleSheet("background: transparent;")
        self.task_list_lay = QVBoxLayout(self.task_list_container)
        self.task_list_lay.setContentsMargins(6, 6, 6, 6)
        self.task_list_lay.setSpacing(4)
        self.task_scroll.setWidget(self.task_list_container)
        task_lay.addWidget(self.task_scroll)

        inner_split.addWidget(task_widget)

        # Bottom: Glassy Chat Section
        chat_widget = QWidget()
        chat_lay = QVBoxLayout(chat_widget)
        chat_lay.setContentsMargins(0, 0, 0, 0)
        chat_lay.setSpacing(6)

        c_header = QHBoxLayout()
        lbl_c_title = QLabel("ASSISTANT INTEL & CONVERSATION:")
        lbl_c_title.setFont(hud_font(8, QFont.Weight.Bold))
        lbl_c_title.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent; border: none;")
        c_header.addWidget(lbl_c_title)
        c_header.addStretch()

        self.lbl_roast_indicator = QLabel("STARK PROTOCOL: ONLINE")
        self.lbl_roast_indicator.setFont(hud_font(8))
        self.lbl_roast_indicator.setStyleSheet(f"color: {C.PRI_DIM}; background: transparent; border: none;")
        c_header.addWidget(self.lbl_roast_indicator)
        chat_lay.addLayout(c_header)

        # Chat Message History Display
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setFont(hud_font(9))
        self.chat_display.setStyleSheet(f"""
            QTextEdit {{
                background: rgba(0, 9, 18, 0.85);
                color: {C.TEXT};
                border: 1px solid {C.BORDER};
                border-radius: 6px;
                padding: 8px;
            }}
        """)
        chat_lay.addWidget(self.chat_display, stretch=1)

        # Chat Input Box + Send Button
        input_row = QHBoxLayout()
        input_row.setSpacing(6)

        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("Message JARVIS or give workspace orders...")
        self.chat_input.setFont(hud_font(9))
        self.chat_input.setFixedHeight(32)
        self.chat_input.setStyleSheet(f"""
            QLineEdit {{
                background: rgba(0, 15, 28, 0.9);
                color: {C.WHITE};
                border: 1px solid {C.BORDER};
                border-radius: 6px;
                padding: 4px 10px;
            }}
            QLineEdit:focus {{ border-color: {C.PRI}; }}
        """)
        self.chat_input.returnPressed.connect(self._send_chat)
        input_row.addWidget(self.chat_input, stretch=1)

        btn_send = QPushButton("SEND")
        btn_send.setFont(hud_font(8, QFont.Weight.Bold))
        btn_send.setFixedSize(54, 32)
        btn_send.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_send.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI_GHO}; color: {C.PRI}; border: 1px solid {C.PRI_DIM}; border-radius: 6px;
            }}
            QPushButton:hover {{ background: {C.PRI}; color: #000; }}
        """)
        btn_send.clicked.connect(self._send_chat)
        input_row.addWidget(btn_send)
        chat_lay.addLayout(input_row)

        inner_split.addWidget(chat_widget)
        inner_split.setStretchFactor(0, 1)
        inner_split.setStretchFactor(1, 2)
        hub_lay.addWidget(inner_split, stretch=1)

        self.splitter.addWidget(self.left_hub)

        # ── Right Side: Split-View Browser (Feature 4) ───────────────────────
        if self.open_browser:
            from modules.universal_workspace import WebWorkspaceTab
            self.web_tab = WebWorkspaceTab(self.browser_title, self.browser_url)
            self.splitter.addWidget(self.web_tab)
            self.splitter.setStretchFactor(0, 4)
            self.splitter.setStretchFactor(1, 6)
        else:
            self.splitter.setStretchFactor(0, 1)

        self._render_tasks()

    def _render_tasks(self) -> None:
        # Clear existing task rows
        while self.task_list_lay.count() > 0:
            item = self.task_list_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        completed_count = 0
        for task in self.tasks_data:
            tid = task["id"]
            text = task["text"]
            done = task["done"]
            if done:
                completed_count += 1

            row = QFrame()
            row.setStyleSheet(f"""
                QFrame {{
                    background: {'rgba(0, 255, 170, 0.08)' if done else 'rgba(0, 20, 36, 0.4)'};
                    border: 1px solid {'rgba(0, 255, 170, 0.3)' if done else C.BORDER};
                    border-radius: 4px;
                }}
            """)
            rl = QHBoxLayout(row)
            rl.setContentsMargins(6, 3, 6, 3)
            rl.setSpacing(6)

            chk = QCheckBox()
            chk.setChecked(done)
            chk.setStyleSheet(f"""
                QCheckBox::indicator {{
                    width: 14px; height: 14px; border: 1px solid {C.PRI}; border-radius: 3px; background: rgba(0, 20, 36, 0.8);
                }}
                QCheckBox::indicator:checked {{
                    background: {C.PRI};
                }}
            """)
            chk.toggled.connect(lambda state, t=task: self._on_task_toggled(t, state))
            rl.addWidget(chk)

            lbl = QLabel(text)
            lbl.setFont(hud_font(8, QFont.Weight.Bold if not done else QFont.Weight.Normal))
            lbl.setStyleSheet(f"color: {'#00ffaa' if done else C.TEXT}; background: transparent; border: none;")
            if done:
                lbl.setStyleSheet("color: #648296; text-decoration: line-through; background: transparent; border: none;")
            rl.addWidget(lbl, stretch=1)

            btn_del = QPushButton("✕")
            btn_del.setFont(hud_font(7))
            btn_del.setFixedSize(16, 16)
            btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_del.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; border: none;")
            btn_del.clicked.connect(lambda _, t_id=tid: self._delete_task(t_id))
            rl.addWidget(btn_del)

            self.task_list_lay.addWidget(row)

        self.task_list_lay.addStretch()

        # Update Progress & XP (Feature 3)
        total = len(self.tasks_data)
        self.lbl_t_progress.setText(f"{completed_count}/{total} Completed")
        xp_pct = int((completed_count / total * 100)) if total > 0 else 0
        self.prog_xp.setValue(xp_pct)
        self.xp_lbl.setText(f"ARC REACTOR INTEGRITY: {xp_pct}% ({completed_count * 10} XP)")
        self._save_state()

    def _on_task_toggled(self, task: Dict[str, Any], state: bool) -> None:
        task["done"] = state
        self._render_tasks()
        if state:
            self._handle_personality_reaction(is_completion=True)
        else:
            self._handle_personality_reaction(is_completion=False)

    def _delete_task(self, task_id: int) -> None:
        self.tasks_data = [t for t in self.tasks_data if t["id"] != task_id]
        self._render_tasks()

    def _inline_add_task(self) -> None:
        if len(self.tasks_data) >= 10:
            QMessageBox.information(self, "Limit Reached", "Maximum of 10 tasks allowed in this workspace.")
            return
        text, ok = QInputDialog.getText(self, "Add Objective", "Enter task details:")
        if ok and text.strip():
            new_id = int(time.time() * 1000) % 100000
            self.tasks_data.append({"id": new_id, "text": text.strip(), "done": False})
            self._render_tasks()
            # Stark witty comment on adding new work
            if self.personality_mode in ("ROAST", "ADAPTIVE"):
                burn = random.choice(ROAST_LINES)
                self.append_chat("JARVIS", burn, is_roast=True)

    def _on_personality_changed(self, mode: str) -> None:
        if "ROAST" in mode:
            self.personality_mode = "ROAST"
            self.lbl_roast_indicator.setText("MODE: SAVAGE SARCASM")
            self.lbl_roast_indicator.setStyleSheet("color: #ffaa00; background: transparent; border: none;")
        elif "EMPATH" in mode:
            self.personality_mode = "EMPATHY"
            self.lbl_roast_indicator.setText("MODE: EMPATHIC ALLY")
            self.lbl_roast_indicator.setStyleSheet("color: #00ffaa; background: transparent; border: none;")
        else:
            self.personality_mode = "ADAPTIVE"
            self.lbl_roast_indicator.setText("MODE: ADAPTIVE INTELLIGENCE")
            self.lbl_roast_indicator.setStyleSheet(f"color: {C.PRI}; background: transparent; border: none;")

    def _handle_personality_reaction(self, is_completion: bool) -> None:
        if is_completion:
            # Empathy or praise
            if self.personality_mode in ("EMPATHY", "ADAPTIVE"):
                praise = random.choice(EMPATHY_LINES)
                self.append_chat("JARVIS", praise, is_empathy=True)
            else:
                self.append_chat("JARVIS", "Finally, task marked done. I was beginning to think you forgot how to click checkboxes, sir.", is_roast=True)
        else:
            if self.personality_mode in ("ROAST", "ADAPTIVE"):
                self.append_chat("JARVIS", "Unchecking a completed task? Going in reverse today, boss?", is_roast=True)

    def _trigger_welcome_message(self) -> None:
        count = len(self.tasks_data)
        msg = f"Workspace **{self.ws_name}** activated. We have {count} objectives queued. Telemetry link is standing by."
        self.append_chat("JARVIS", msg)

    def append_chat(self, speaker: str, text: str, is_roast: bool = False, is_empathy: bool = False) -> None:
        ts = time.strftime("%H:%M:%S")
        color = C.PRI
        tag = speaker.upper()
        if speaker.lower() == "you":
            color = "#ffffff"
        elif is_roast:
            color = "#ffaa00"
            tag = "JARVIS [ROAST]"
        elif is_empathy:
            color = "#00ffaa"
            tag = "JARVIS [SUPPORT]"

        html = f"""
        <div style="margin-bottom: 8px;">
            <span style="color: {color}; font-weight: bold; font-size: 11px;">{tag}</span>
            <span style="color: {C.TEXT_DIM}; font-size: 10px; margin-left: 6px;">[{ts}]</span><br/>
            <span style="color: #d8ecf8; font-size: 12px; line-height: 1.4;">{text}</span>
        </div>
        """
        self.chat_display.append(html)
        self.chat_display.verticalScrollBar().setValue(self.chat_display.verticalScrollBar().maximum())

    def _send_chat(self) -> None:
        msg = self.chat_input.text().strip()
        if not msg:
            return
        self.chat_input.clear()
        self.append_chat("You", msg)

        # Send to main voice/AI session if available
        if self.on_send_command:
            try:
                self.on_send_command(msg)
            except Exception:
                pass

        # Respond with contextual dual personality
        QTimer.singleShot(600, lambda: self._generate_ai_reply(msg))

    def _generate_ai_reply(self, prompt: str) -> None:
        p_low = prompt.lower()
        if any(w in p_low for w in ["roast", "burn", "insult"]):
            line = random.choice(ROAST_LINES)
            self.append_chat("JARVIS", line, is_roast=True)
            return

        if any(w in p_low for w in ["help", "tired", "stressed", "hard", "sad"]):
            line = random.choice(EMPATHY_LINES)
            self.append_chat("JARVIS", line, is_empathy=True)
            return

        # Adaptive contextual reply
        if "task" in p_low or "progress" in p_low:
            done_cnt = sum(1 for t in self.tasks_data if t["done"])
            tot = len(self.tasks_data)
            if self.personality_mode == "ROAST":
                self.append_chat("JARVIS", f"We've only managed {done_cnt} of {tot} tasks, sir. Don't strain yourself celebrating just yet.", is_roast=True)
            else:
                self.append_chat("JARVIS", f"Current status: {done_cnt} of {tot} objectives accomplished. Arc Reactor integrity is at {self.prog_xp.value()}%.", is_empathy=True)
        else:
            if self.personality_mode == "ROAST":
                self.append_chat("JARVIS", random.choice(ROAST_LINES), is_roast=True)
            else:
                self.append_chat("JARVIS", f"Affirmative, boss. Acknowledged: '{prompt}'. Telemetry monitoring remains active.", is_empathy=True)

    # ── Feature 1: AI Task Auto-Decomposition ─────────────────────────────────
    def _prompt_ai_decompose(self) -> None:
        goal, ok = QInputDialog.getText(
            self, "AI Task Decomposition",
            "Enter overall project goal or topic (e.g. 'ESP32 Armor Setup', 'Code Review', 'Exhibition'):"
        )
        if not ok or not goal.strip():
            return

        g_low = goal.lower()
        subtasks = []
        if "esp" in g_low or "armor" in g_low or "hardware" in g_low or "sensor" in g_low:
            subtasks = AI_DECOMPOSE_PRESETS["esp32"]
        elif "research" in g_low or "study" in g_low:
            subtasks = AI_DECOMPOSE_PRESETS["research"]
        elif "code" in g_low or "program" in g_low or "feature" in g_low:
            subtasks = AI_DECOMPOSE_PRESETS["code"]
        else:
            subtasks = [
                f"Define scope and prerequisites for {goal}",
                f"Verify hardware & system libraries for {goal}",
                f"Execute implementation phase for {goal}",
                f"Run end-to-end diagnostics and integration tests",
                f"Document telemetry results and final review"
            ]

        # Limit to max 10 total
        available_slots = 10 - len(self.tasks_data)
        if available_slots <= 0:
            QMessageBox.information(self, "List Full", "Workspace already contains the maximum 10 tasks.")
            return

        added_count = 0
        for st in subtasks[:available_slots]:
            new_id = int(time.time() * 1000) % 100000 + added_count
            self.tasks_data.append({"id": new_id, "text": st, "done": False})
            added_count += 1

        self._render_tasks()
        self.append_chat("JARVIS", f"⚡ AI Auto-Decomposition complete: broke '{goal}' into {added_count} sub-tasks.", is_empathy=True)

    # ── Feature 2: Pomodoro Focus Timer ──────────────────────────────────────
    def _init_timer(self) -> None:
        self.pomodoro_timer = QTimer(self)
        self.pomodoro_timer.setInterval(1000)
        self.pomodoro_timer.timeout.connect(self._timer_tick)

    def _toggle_timer(self) -> None:
        if self.timer_running:
            self.pomodoro_timer.stop()
            self.timer_running = False
            self.btn_timer_toggle.setText("START")
        else:
            self.pomodoro_timer.start()
            self.timer_running = True
            self.btn_timer_toggle.setText("PAUSE")

    def _reset_timer(self) -> None:
        self.pomodoro_timer.stop()
        self.timer_running = False
        self.timer_seconds = 25 * 60
        self.timer_disp.setText("25:00")
        self.btn_timer_toggle.setText("START")

    def _timer_tick(self) -> None:
        if self.timer_seconds > 0:
            self.timer_seconds -= 1
            mins = self.timer_seconds // 60
            secs = self.timer_seconds % 60
            self.timer_disp.setText(f"{mins:02d}:{secs:02d}")
        else:
            self._reset_timer()
            self.append_chat("JARVIS", "⏰ Focus interval complete, sir. Take 5 minutes to recalibrate before the next sprint.", is_empathy=True)

    # ── Feature 5: Auto-Save & Snapshot Persistence ──────────────────────────
    def _save_state(self) -> None:
        try:
            self.storage_file.parent.mkdir(parents=True, exist_ok=True)
            state = {}
            if self.storage_file.exists():
                try:
                    state = json.loads(self.storage_file.read_text(encoding="utf-8"))
                except Exception:
                    state = {}
            state[self.ws_name] = {
                "name": self.ws_name,
                "tasks": self.tasks_data,
                "personality_mode": self.personality_mode,
                "open_browser": self.open_browser,
                "browser_url": self.browser_url,
                "updated_at": time.time()
            }
            self.storage_file.write_text(json.dumps(state, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _load_saved_state(self) -> None:
        try:
            if not self.storage_file.exists():
                return
            state = json.loads(self.storage_file.read_text(encoding="utf-8"))
            saved = state.get(self.ws_name)
            if saved and isinstance(saved.get("tasks"), list) and saved["tasks"]:
                self.tasks_data = saved["tasks"][:10]
                self._render_tasks()
        except Exception:
            pass
