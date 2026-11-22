"""
Module 11: Advanced Persistent SQLite Reminder System
Requirements:
- Natural-language reminders & ISO time parsing
- One-time and recurring reminders (daily, weekly, monthly, custom)
- Persistent SQLite database (survives restarts)
- Desktop notifications & spoken notifications
- Optional phone-call / WhatsApp reminder delivery
- Prevents duplicate alerts via event tracking
- List, snooze, complete, cancel reminders
"""
from __future__ import annotations

import sqlite3
import threading
import time
import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "reminders.db"

class PersistentReminderManager:
    _instance: Optional[PersistentReminderManager] = None

    def __init__(self):
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._worker_thread = None
        self._speak_callback = None
        self._ui_callback = None
        self._call_callback = None
        self._init_db()

    @classmethod
    def get_instance(cls) -> PersistentReminderManager:
        if cls._instance is None:
            cls._instance = PersistentReminderManager()
        return cls._instance

    def _init_db(self):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    target_time TEXT NOT NULL,
                    recurrence TEXT DEFAULT 'none',
                    phone_alert INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'pending',
                    last_triggered TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            conn.commit()

    def set_callbacks(self, speak_cb=None, ui_cb=None, call_cb=None):
        self._speak_callback = speak_cb
        self._ui_callback = ui_cb
        self._call_callback = call_cb

    def add_reminder(self, text: str, target_time: str, recurrence: str = "none", phone_alert: bool = False) -> Dict[str, Any]:
        """
        Add a reminder.
        target_time: ISO string e.g. '2026-11-07 18:00:00' or '2026-11-07T18:00:00'
        recurrence: 'none', 'daily', 'weekly', 'monthly'
        """
        # Normalize target_time
        try:
            if "T" in target_time:
                dt = datetime.datetime.fromisoformat(target_time)
            else:
                dt = datetime.datetime.strptime(target_time, "%Y-%m-%d %H:%M:%S")
        except Exception:
            try:
                dt = datetime.datetime.strptime(target_time, "%Y-%m-%d %H:%M")
            except Exception:
                # If just time given, assume today
                dt = datetime.datetime.now() + datetime.timedelta(hours=1)

        norm_time = dt.strftime("%Y-%m-%d %H:%M:%S")
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self._lock:
            with sqlite3.connect(DB_PATH) as conn:
                cursor = conn.cursor()
                # Duplicate check: same text and target_time
                cursor.execute("SELECT id FROM reminders WHERE text=? AND target_time=? AND status='pending'", (text, norm_time))
                row = cursor.fetchone()
                if row:
                    return {"id": row[0], "text": text, "target_time": norm_time, "duplicate": True}

                cursor.execute("""
                    INSERT INTO reminders (text, target_time, recurrence, phone_alert, status, created_at)
                    VALUES (?, ?, ?, ?, 'pending', ?)
                """, (text, norm_time, recurrence.lower(), 1 if phone_alert else 0, now_str))
                conn.commit()
                rem_id = cursor.lastrowid

        return {"id": rem_id, "text": text, "target_time": norm_time, "recurrence": recurrence, "duplicate": False}

    def list_reminders(self, status: str = "pending") -> List[Dict[str, Any]]:
        with self._lock:
            with sqlite3.connect(DB_PATH) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM reminders WHERE status=? ORDER BY target_time ASC", (status,))
                rows = cursor.fetchall()
                return [dict(r) for r in rows]

    def complete_reminder(self, reminder_id: int) -> bool:
        with self._lock:
            with sqlite3.connect(DB_PATH) as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE reminders SET status='completed' WHERE id=?", (reminder_id,))
                conn.commit()
                return cursor.rowcount > 0

    def cancel_reminder(self, reminder_id: int) -> bool:
        with self._lock:
            with sqlite3.connect(DB_PATH) as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE reminders SET status='cancelled' WHERE id=?", (reminder_id,))
                conn.commit()
                return cursor.rowcount > 0

    def snooze_reminder(self, reminder_id: int, minutes: int = 10) -> Optional[str]:
        with self._lock:
            with sqlite3.connect(DB_PATH) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT target_time FROM reminders WHERE id=?", (reminder_id,))
                row = cursor.fetchone()
                if not row:
                    return None
                new_dt = datetime.datetime.now() + datetime.timedelta(minutes=minutes)
                new_time = new_dt.strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute("UPDATE reminders SET target_time=?, status='pending' WHERE id=?", (new_time, reminder_id))
                conn.commit()
                return new_time

    def start_background_checker(self):
        with self._lock:
            if self._worker_thread and self._worker_thread.is_alive():
                return
            self._stop_event.clear()
            self._worker_thread = threading.Thread(target=self._check_loop, name="JARVIS-Reminders", daemon=True)
            self._worker_thread.start()

    def stop_background_checker(self):
        self._stop_event.set()

    def _check_loop(self):
        while not self._stop_event.is_set():
            try:
                self._process_due_reminders()
            except Exception as e:
                print(f"[ReminderEngine] Check loop error: {e}")
            self._stop_event.wait(5.0)

    def _process_due_reminders(self):
        now = datetime.datetime.now()
        now_str = now.strftime("%Y-%m-%d %H:%M:%S")

        due_items = []
        with self._lock:
            with sqlite3.connect(DB_PATH) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM reminders WHERE status='pending' AND target_time <= ?", (now_str,))
                rows = cursor.fetchall()
                due_items = [dict(r) for r in rows]

        for item in due_items:
            self._trigger_reminder(item)

    def _trigger_reminder(self, item: Dict[str, Any]):
        rem_id = item["id"]
        text = item["text"]
        rec = item.get("recurrence", "none")
        phone = bool(item.get("phone_alert"))
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        print(f"[JARVIS Reminder] ⏰ REMINDER DUE: '{text}' (ID: {rem_id})")

        # 1. Desktop Notification
        try:
            from plyer import notification
            notification.notify(title="J.A.R.V.I.S. Reminder", message=text, timeout=15)
        except Exception:
            pass

        # 2. Spoken voice announcement
        if self._speak_callback:
            try:
                self._speak_callback(f"Sir, reminder: {text}")
            except Exception as e:
                print(f"[ReminderEngine] Speak callback error: {e}")

        # 3. Log to UI
        if self._ui_callback:
            try:
                self._ui_callback(f"⏰ REMINDER: {text}")
            except Exception:
                pass

        # 4. Optional Phone Call alert
        if phone and self._call_callback:
            try:
                self._call_callback(f"Hello, this is Jarvis with a scheduled reminder: {text}")
            except Exception as e:
                print(f"[ReminderEngine] Phone alert error: {e}")

        # Update status or reschedule if recurring
        with self._lock:
            with sqlite3.connect(DB_PATH) as conn:
                cursor = conn.cursor()
                if rec == "daily":
                    nxt = datetime.datetime.now() + datetime.timedelta(days=1)
                    nxt_str = nxt.strftime("%Y-%m-%d %H:%M:%S")
                    cursor.execute("UPDATE reminders SET target_time=?, last_triggered=? WHERE id=?", (nxt_str, now_str, rem_id))
                elif rec == "weekly":
                    nxt = datetime.datetime.now() + datetime.timedelta(weeks=1)
                    nxt_str = nxt.strftime("%Y-%m-%d %H:%M:%S")
                    cursor.execute("UPDATE reminders SET target_time=?, last_triggered=? WHERE id=?", (nxt_str, now_str, rem_id))
                elif rec == "monthly":
                    nxt = datetime.datetime.now() + datetime.timedelta(days=30)
                    nxt_str = nxt.strftime("%Y-%m-%d %H:%M:%S")
                    cursor.execute("UPDATE reminders SET target_time=?, last_triggered=? WHERE id=?", (nxt_str, now_str, rem_id))
                else:
                    cursor.execute("UPDATE reminders SET status='completed', last_triggered=? WHERE id=?", (now_str, rem_id))
                conn.commit()
