"""
JARVIS Notification & Threshold Watcher
Manages desktop notifications, system threshold warnings (low disk < 10% / 15GB,
high CPU / RAM > 90%), and proactive alerts.
"""
from __future__ import annotations

import platform
import subprocess
import threading
import time
from typing import Any, Callable, Dict, List, Optional

_IS_WINDOWS = platform.system() == "Windows"


class NotificationManager:
    _instance: Optional[NotificationManager] = None

    def __init__(self):
        self._toaster = None
        self._watcher_thread: Optional[threading.Thread] = None
        self._running = False
        self._last_alert_times: Dict[str, float] = {}

    @classmethod
    def get_instance(cls) -> NotificationManager:
        if cls._instance is None:
            cls._instance = NotificationManager()
        return cls._instance

    def notify(self, title: str, message: str, duration: int = 5) -> bool:
        """Deliver native Windows toast notification."""
        if _IS_WINDOWS:
            # 1. Try win10toast
            try:
                from win10toast import ToastNotifier
                if not self._toaster:
                    self._toaster = ToastNotifier()
                threading.Thread(
                    target=lambda: self._toaster.show_toast(title, message, duration=duration, threaded=True),
                    daemon=True
                ).start()
                return True
            except Exception:
                pass

            # 2. Try plyer
            try:
                from plyer import notification
                notification.notify(title=title, message=message, timeout=duration)
                return True
            except Exception:
                pass

            # 3. PowerShell toast fallback
            try:
                ps_script = f"""
                [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
                $template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
                $textNodes = $template.GetElementsByTagName('text')
                $textNodes.Item(0).AppendChild($template.CreateTextNode('{title}')) > $null
                $textNodes.Item(1).AppendChild($template.CreateTextNode('{message}')) > $null
                $toast = [Windows.UI.Notifications.ToastNotification]::new($template)
                [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('JARVIS ARMOR').Show($toast)
                """
                subprocess.Popen(["powershell", "-NoProfile", "-Command", ps_script],
                                 creationflags=subprocess.CREATE_NO_WINDOW)
                return True
            except Exception:
                pass

        print(f"[JARVIS NOTIFY] {title}: {message}")
        return False

    def check_system_thresholds(self) -> List[str]:
        """
        Check for low disk space (< 10% or < 15 GB free) and high RAM/CPU (> 90%).
        Returns list of generated warnings.
        """
        import psutil
        warnings = []
        now = time.time()

        # Check CPU & RAM
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory().percent
        if cpu > 90 and (now - self._last_alert_times.get("cpu", 0) > 300):
            warnings.append(f"High CPU utilization: {cpu:.1f}%.")
            self._last_alert_times["cpu"] = now

        if ram > 90 and (now - self._last_alert_times.get("ram", 0) > 300):
            warnings.append(f"High Memory load: {ram:.1f}%.")
            self._last_alert_times["ram"] = now

        # Check storage
        for part in psutil.disk_partitions(all=False):
            try:
                u = psutil.disk_usage(part.mountpoint)
                free_gb = u.free / (1024**3)
                if (u.percent > 90 or free_gb < 15.0) and (now - self._last_alert_times.get(part.mountpoint, 0) > 1800):
                    warnings.append(f"Low storage on drive {part.mountpoint}: only {free_gb:.1f} GB free ({u.percent}% full).")
                    self._last_alert_times[part.mountpoint] = now
            except Exception:
                pass

        return warnings
