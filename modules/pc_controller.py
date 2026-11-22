"""
JARVIS PC Controller
Coordinates safe file management, mouse & keyboard automation, download folder organization,
duplicate file detection, and shortcut execution.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pyautogui
import pyperclip

from modules.permission_manager import PermissionManager, PermissionLevel
from modules.activity_logger import log_activity
from modules.windows_automation import WindowsAutomation

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.05


class PCController:
    _instance: Optional[PCController] = None

    def __init__(self):
        self.perm_mgr = PermissionManager.get_instance()
        self.win_auto = WindowsAutomation.get_instance()

    @classmethod
    def get_instance(cls) -> PCController:
        if cls._instance is None:
            cls._instance = PCController()
        return cls._instance

    def get_system_performance(self) -> Dict[str, Any]:
        """Retrieve complete system performance statistics (CPU, RAM, GPU, Disks)."""
        return self.win_auto.get_system_report()

    # -------------------------------------------------------------------------
    # 1. KEYBOARD AND MOUSE AUTOMATION
    # -------------------------------------------------------------------------
    def type_text(self, text: str, via_clipboard: bool = True) -> str:
        """Types text safely via clipboard paste (supports multilingual & emojis)."""
        if via_clipboard:
            old = pyperclip.paste()
            pyperclip.copy(text)
            pyautogui.hotkey("ctrl", "v")
            time.sleep(0.05)
            pyperclip.copy(old)
        else:
            pyautogui.write(text, interval=0.01)
        log_activity("type_text", target=f"{len(text)} chars", permission_level=1)
        return f"Typed {len(text)} characters."

    def execute_shortcut(self, keys: List[str] | str) -> str:
        """Executes hotkeys like ['ctrl', 'c'], 'win+d', 'alt+tab'."""
        if isinstance(keys, str):
            k_list = [k.strip().lower() for k in keys.replace("+", " ").split()]
        else:
            k_list = [k.strip().lower() for k in keys]

        pyautogui.hotkey(*k_list)
        log_activity("execute_shortcut", target="+".join(k_list), permission_level=1)
        return f"Executed shortcut: {'+'.join(k_list)}"

    def click(self, x: Optional[int] = None, y: Optional[int] = None, button: str = "left", clicks: int = 1) -> str:
        """Clicks at (x, y) or at current cursor position."""
        if x is not None and y is not None:
            pyautogui.click(x=x, y=y, button=button, clicks=clicks)
            return f"Clicked {button} at ({x}, {y}) {clicks} time(s)."
        else:
            pyautogui.click(button=button, clicks=clicks)
            return f"Clicked {button} {clicks} time(s) at current position."

    def scroll(self, amount: int) -> str:
        """Scrolls up (positive) or down (negative)."""
        pyautogui.scroll(amount)
        return f"Scrolled {'up' if amount > 0 else 'down'} by {abs(amount)}."

    # -------------------------------------------------------------------------
    # 2. FILE MANAGEMENT
    # -------------------------------------------------------------------------
    def search_files(
        self,
        name_query: str,
        extension: Optional[str] = None,
        search_root: Optional[str] = None,
        max_results: int = 20,
    ) -> List[Dict[str, Any]]:
        """Fast file search across user folders by name and extension."""
        roots = [Path(search_root)] if search_root else [
            Path.home() / "Desktop",
            Path.home() / "Downloads",
            Path.home() / "Documents",
            Path.home() / "Videos",
        ]
        results = []
        q = name_query.lower().strip()
        ext = extension.lower().strip().lstrip(".") if extension else None

        for r in roots:
            if not r.exists():
                continue
            for root, _, files in os.walk(r):
                for f in files:
                    if q in f.lower():
                        if ext is None or f.lower().endswith(f".{ext}"):
                            p = Path(root) / f
                            try:
                                stat = p.stat()
                                results.append({
                                    "name": f,
                                    "path": str(p),
                                    "size_kb": round(stat.st_size / 1024, 1),
                                    "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(stat.st_mtime)),
                                    "mtime": stat.st_mtime,
                                })
                            except Exception:
                                pass
                            if len(results) >= max_results:
                                break
                if len(results) >= max_results:
                    break
        # Sort by newest first
        results.sort(key=lambda x: x.get("mtime", 0), reverse=True)
        return results

    def find_latest_edit(self, keyword: str = "cricket") -> Optional[Dict[str, Any]]:
        """Finds the most recent video/edit file matching a keyword."""
        matches = self.search_files(keyword, max_results=30)
        video_exts = (".mp4", ".mov", ".mkv", ".avi", ".prproj", ".aep")
        video_matches = [m for m in matches if any(m["name"].lower().endswith(e) for e in video_exts)]
        return video_matches[0] if video_matches else (matches[0] if matches else None)

    def organize_downloads(self, custom_path: Optional[str] = None) -> Dict[str, int]:
        """
        Organizes the Downloads folder into clean category directories:
        Images, Videos, Documents, Audio, Archives, Installers, Code.
        Requires Level 2 Confirmation.
        """
        target_dir = Path(custom_path) if custom_path else (Path.home() / "Downloads")
        if not target_dir.exists():
            return {}

        categories = {
            "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg"},
            "Videos": {".mp4", ".mkv", ".mov", ".avi", ".flv", ".webm"},
            "Documents": {".pdf", ".docx", ".doc", ".txt", ".xlsx", ".pptx", ".csv"},
            "Audio": {".mp3", ".wav", ".aac", ".flac", ".m4a"},
            "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
            "Installers": {".exe", ".msi", ".dmg"},
            "Code": {".py", ".js", ".html", ".css", ".json", ".cpp", ".c", ".java"},
        }

        counts: Dict[str, int] = {cat: 0 for cat in categories}
        counts["Other"] = 0

        for item in target_dir.iterdir():
            if item.is_file() and not item.name.startswith("."):
                ext = item.suffix.lower()
                dest_cat = "Other"
                for cat, exts in categories.items():
                    if ext in exts:
                        dest_cat = cat
                        break

                if dest_cat != "Other":
                    cat_folder = target_dir / dest_cat
                    cat_folder.mkdir(exist_ok=True)
                    dest_file = cat_folder / item.name
                    # Avoid overwrite collisions
                    if dest_file.exists():
                        dest_file = cat_folder / f"{item.stem}_{int(time.time())}{item.suffix}"
                    shutil.move(str(item), str(dest_file))
                    counts[dest_cat] += 1

        log_activity("organize_downloads", target=str(target_dir), permission_level=2, details=counts)
        return counts

    def find_duplicate_files(self, search_dir: str) -> Dict[str, List[str]]:
        """Find duplicate files in a folder based on SHA256 checksum."""
        p = Path(search_dir).resolve()
        if not p.exists():
            return {}

        hashes: Dict[str, List[str]] = {}
        for root, _, files in os.walk(p):
            for file in files:
                fpath = Path(root) / file
                try:
                    if fpath.stat().st_size > 0:
                        h = hashlib.sha256()
                        with open(fpath, "rb") as f:
                            while chunk := f.read(65536):
                                h.update(chunk)
                        digest = h.hexdigest()
                        hashes.setdefault(digest, []).append(str(fpath))
                except Exception:
                    pass

        # Return only true duplicates
        return {k: v for k, v in hashes.items() if len(v) > 1}
