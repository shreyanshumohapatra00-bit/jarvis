"""
JARVIS Conversation & Emotional Memory Manager
Provides persistent structured memory storage for:
- User preferences
- Frequently used applications
- Important projects (e.g. cricket edits, ESP32 smart armor)
- Previous conversations and summaries
- Common commands
- Preferred communication style

Includes full CRUD controls: view, edit, export, delete.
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


def _get_base_dir() -> Path:
    from core.user_paths import get_user_data_dir
    return get_user_data_dir()


class ConversationMemory:
    _instance: Optional[ConversationMemory] = None

    def __init__(self, file_path: Optional[Path] = None):
        if file_path:
            self._file = file_path
        else:
            base = Path(__file__).resolve().parent.parent
            self._file = base / "memory" / "long_term.json"
        self._ensure_storage()

    @classmethod
    def get_instance(cls) -> ConversationMemory:
        if cls._instance is None:
            cls._instance = ConversationMemory()
        return cls._instance

    def _ensure_storage(self) -> None:
        if not self._file.exists():
            self._file.parent.mkdir(parents=True, exist_ok=True)
            initial = {
                "identity": {"name": {"value": "Sir", "updated": "2026-11-01"}},
                "preferences": {},
                "frequent_apps": {},
                "projects": {},
                "common_commands": {},
                "communication_style": {"value": "concise, witty, respectful", "updated": "2026-11-01"},
                "relationships": {},
                "wishes": {},
                "notes": {},
                "sessions": []
            }
            self._write_raw(initial)

    def _read_raw(self) -> Dict[str, Any]:
        with _LOCK:
            try:
                if self._file.exists():
                    return json.loads(self._file.read_text(encoding="utf-8"))
            except Exception as e:
                print(f"[ConversationMemory] Error reading: {e}")
        return {}

    def _write_raw(self, data: Dict[str, Any]) -> bool:
        with _LOCK:
            try:
                self._file.parent.mkdir(parents=True, exist_ok=True)
                self._file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
                return True
            except Exception as e:
                print(f"[ConversationMemory] Error saving: {e}")
                return False

    def get_all_memories(self) -> Dict[str, Any]:
        """View all stored memories grouped by category."""
        return self._read_raw()

    def get_category(self, category: str) -> Dict[str, Any]:
        data = self._read_raw()
        return data.get(category, {})

    def get_memory(self, category: str, key: str) -> Optional[Any]:
        cat = self.get_category(category)
        entry = cat.get(key)
        if isinstance(entry, dict) and "value" in entry:
            return entry["value"]
        return entry

    def set_memory(self, category: str, key: str, value: Any) -> bool:
        """Add or update a memory item."""
        with _LOCK:
            data = self._read_raw()
            if category not in data:
                data[category] = {}
            
            entry = {
                "value": value,
                "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            data[category][key] = entry
            return self._write_raw(data)

    def delete_memory(self, category: str, key: str) -> bool:
        """Delete a specific memory item."""
        with _LOCK:
            data = self._read_raw()
            if category in data and key in data[category]:
                del data[category][key]
                return self._write_raw(data)
            return False

    def clear_category(self, category: str) -> bool:
        """Clear an entire memory category."""
        with _LOCK:
            data = self._read_raw()
            if category in data:
                data[category] = {}
                return self._write_raw(data)
            return False

    def record_frequent_app(self, app_name: str) -> None:
        """Increment usage count for an application."""
        with _LOCK:
            data = self._read_raw()
            apps = data.setdefault("frequent_apps", {})
            curr = apps.get(app_name, {}).get("count", 0) if isinstance(apps.get(app_name), dict) else 0
            apps[app_name] = {
                "count": curr + 1,
                "last_used": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            self._write_raw(data)

    def record_command(self, command_text: str) -> None:
        """Log common command frequency."""
        cmd = command_text.strip().lower()
        if not cmd:
            return
        with _LOCK:
            data = self._read_raw()
            cmds = data.setdefault("common_commands", {})
            curr = cmds.get(cmd, {}).get("count", 0) if isinstance(cmds.get(cmd), dict) else 0
            cmds[cmd] = {
                "count": curr + 1,
                "last_run": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            self._write_raw(data)

    def export_memories(self, export_path: Optional[Path] = None, format: str = "json") -> Path:
        """Export stored memories to JSON or Markdown."""
        data = self._read_raw()
        target_dir = self._file.parent
        target_dir.mkdir(parents=True, exist_ok=True)
        ts = int(time.time())

        if format.lower() == "markdown":
            p = export_path or (target_dir / f"jarvis_memory_export_{ts}.md")
            lines = [
                "# JARVIS Stored Memory Backup",
                f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                "",
            ]
            for cat, items in data.items():
                lines.append(f"## {cat.replace('_', ' ').title()}")
                if isinstance(items, dict):
                    for k, v in items.items():
                        val = v.get("value", v) if isinstance(v, dict) else v
                        lines.append(f"- **{k}**: {val}")
                elif isinstance(items, list):
                    for item in items:
                        lines.append(f"- {json.dumps(item, ensure_ascii=False)}")
                lines.append("")
            p.write_text("\n".join(lines), encoding="utf-8")
            return p
        else:
            p = export_path or (target_dir / f"jarvis_memory_export_{ts}.json")
            p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            return p

    def get_user_preferences(self) -> Dict[str, Any]:
        """Convenience method returning user preferences dictionary."""
        return self.get_category("preferences")

    def set_user_preference(self, key: str, value: Any) -> None:
        """Convenience method setting a user preference."""
        self.set_memory("preferences", key, value)
