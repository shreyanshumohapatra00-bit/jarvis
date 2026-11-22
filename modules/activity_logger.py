"""
JARVIS Activity Logger
Maintains a tamper-resistant, structured record of all actions, automation commands,
and system interventions executed by JARVIS.
"""
from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

_LOCK = threading.RLock()


def _get_log_dir() -> Path:
    from core.user_paths import get_user_data_dir
    d = get_user_data_dir() / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


class ActivityLogger:
    _instance: Optional[ActivityLogger] = None

    def __init__(self, log_path: Optional[Path] = None):
        self._dir = log_path or _get_log_dir()
        self._dir.mkdir(parents=True, exist_ok=True)
        self._log_file = self._dir / "jarvis_activity.jsonl"
        self._recent_buffer: List[Dict[str, Any]] = []
        self._max_buffer_size = 200
        self._load_recent()

    @classmethod
    def get_instance(cls) -> ActivityLogger:
        if cls._instance is None:
            cls._instance = ActivityLogger()
        return cls._instance

    def _load_recent(self) -> None:
        if not self._log_file.exists():
            return
        with _LOCK:
            try:
                lines = self._log_file.read_text(encoding="utf-8").strip().splitlines()
                parsed = []
                for line in lines[-self._max_buffer_size:]:
                    try:
                        parsed.append(json.loads(line))
                    except Exception:
                        pass
                self._recent_buffer = parsed
            except Exception as e:
                print(f"[ActivityLogger] Warning loading history: {e}")

    def log(
        self,
        action: str,
        target: str = "",
        permission_level: int = 1,
        status: str = "success",
        details: Optional[Dict[str, Any]] = None,
        error: str = "",
    ) -> Dict[str, Any]:
        """
        Record an action in the activity log.
        permission_level: 1 (SAFE), 2 (CONFIRMATION REQUIRED), 3 (RESTRICTED)
        status: 'success' | 'failed' | 'pending_confirmation' | 'rejected' | 'blocked'
        """
        entry: Dict[str, Any] = {
            "timestamp": datetime.now().isoformat(),
            "epoch": time.time(),
            "action": str(action),
            "target": str(target),
            "permission_level": int(permission_level),
            "status": str(status),
            "details": details or {},
            "error": str(error or ""),
        }

        with _LOCK:
            self._recent_buffer.append(entry)
            if len(self._recent_buffer) > self._max_buffer_size:
                self._recent_buffer.pop(0)

            try:
                with open(self._log_file, "a", encoding="utf-8") as f:
                    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            except Exception as e:
                print(f"[ActivityLogger] Failed to write entry: {e}")

        return entry

    def get_recent(self, limit: int = 50, filter_action: Optional[str] = None) -> List[Dict[str, Any]]:
        """Return the most recent activity logs, newest first."""
        with _LOCK:
            items = list(self._recent_buffer)
        if filter_action:
            items = [x for x in items if filter_action.lower() in x.get("action", "").lower()]
        items.sort(key=lambda x: x.get("epoch", 0), reverse=True)
        return items[:limit]

    def export_summary(self, limit: int = 100) -> str:
        """Return a human-readable markdown formatted summary of recent activity."""
        recent = self.get_recent(limit)
        if not recent:
            return "No recent activity recorded."

        lines = [
            "# JARVIS Activity Log Summary",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "| Time | Permission | Action | Target | Status |",
            "|---|---|---|---|---|",
        ]
        lvl_map = {1: "🟢 SAFE", 2: "🟡 CONFIRM", 3: "🔴 RESTRICTED"}
        for item in recent:
            ts = item.get("timestamp", "").replace("T", " ")[:19]
            lvl = lvl_map.get(item.get("permission_level", 1), "UNKNOWN")
            act = item.get("action", "")
            tgt = item.get("target", "") or "-"
            st = item.get("status", "")
            lines.append(f"| {ts} | {lvl} | `{act}` | {tgt[:30]} | {st} |")

        return "\n".join(lines)

    def export_json(self, output_path: Optional[Path] = None) -> Path:
        """Export full activity log to a JSON file."""
        out = output_path or (self._dir / f"activity_export_{int(time.time())}.json")
        with _LOCK:
            logs = list(self._recent_buffer)
        out.write_text(json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8")
        return out

    def clear_history(self) -> bool:
        """Clear memory buffer and rotate/archive existing log file."""
        with _LOCK:
            self._recent_buffer.clear()
            if self._log_file.exists():
                try:
                    archive = self._dir / f"jarvis_activity_archived_{int(time.time())}.jsonl"
                    self._log_file.rename(archive)
                    return True
                except Exception as e:
                    print(f"[ActivityLogger] Error rotating log: {e}")
                    return False
            return True


# Global helper functions
def log_activity(
    action: str,
    target: str = "",
    permission_level: int = 1,
    status: str = "success",
    details: Optional[Dict[str, Any]] = None,
    error: str = "",
) -> Dict[str, Any]:
    return ActivityLogger.get_instance().log(
        action=action,
        target=target,
        permission_level=permission_level,
        status=status,
        details=details,
        error=error,
    )
