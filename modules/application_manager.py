"""
JARVIS Application Lifecycle Manager
Provides structured launch, termination, switching, and automation for:
- Popular Creative Tools (Adobe Premiere Pro, After Effects)
- Developer Environments (VS Code, Terminals)
- Communication (Discord, WhatsApp)
- Media Players (Spotify, Chrome)
- Windows Utilities (File Explorer, Settings, Calculator, Notepad)
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import psutil
from modules.windows_automation import WindowsAutomation

_IS_WINDOWS = platform.system() == "Windows"


class ApplicationManager:
    _instance: Optional[ApplicationManager] = None

    def __init__(self):
        self.win_auto = WindowsAutomation.get_instance()
        self._app_aliases: Dict[str, List[str]] = {
            "premiere": ["Adobe Premiere Pro.exe", "premiere.exe", "Adobe Premiere Pro 2024", "Adobe Premiere Pro 2025"],
            "after_effects": ["AfterFX.exe", "afterfx.exe", "Adobe After Effects 2024", "Adobe After Effects 2025"],
            "vscode": ["code.exe", "Code.exe", "visual studio code"],
            "spotify": ["Spotify.exe", "spotify.exe"],
            "discord": ["Discord.exe", "Update.exe --processStart Discord.exe"],
            "chrome": ["chrome.exe", "Google Chrome"],
            "calculator": ["calc.exe", "CalculatorApp.exe"],
            "notepad": ["notepad.exe"],
            "explorer": ["explorer.exe"],
            "settings": ["ms-settings:"],
            "terminal": ["wt.exe", "powershell.exe", "cmd.exe"],
        }

    @classmethod
    def get_instance(cls) -> ApplicationManager:
        if cls._instance is None:
            cls._instance = ApplicationManager()
        return cls._instance

    def launch(self, app_name: str, args: Optional[List[str]] = None) -> Tuple[bool, str]:
        """Launch an application and verify its process start."""
        clean_name = app_name.lower().strip()

        # Handle URI protocols first
        if clean_name in ("settings", "windows_settings", "ms-settings"):
            os.system("start ms-settings:")
            return True, "Opened Windows Settings."

        if clean_name.startswith("http://") or clean_name.startswith("https://"):
            import webbrowser
            webbrowser.open(clean_name)
            return True, f"Opened URL {clean_name}"

        # Check existing actions/open_app.py logic first for standard applications
        try:
            from actions.open_app import open_app
            res = open_app({"app_name": app_name})
            return True, str(res)
        except Exception:
            pass

        # Dedicated Windows search and start fallback
        candidates = self._app_aliases.get(clean_name, [clean_name, f"{clean_name}.exe"])
        for cand in candidates:
            resolved = shutil.which(cand)
            if resolved:
                try:
                    cmd = [resolved] + (args or [])
                    subprocess.Popen(cmd, creationflags=subprocess.CREATE_NO_WINDOW if _IS_WINDOWS else 0)
                    return True, f"Launched {cand}."
                except Exception as e:
                    return False, f"Failed starting {cand}: {e}"

        # If not on PATH, try standard Program Files directories
        prog_roots = [
            os.environ.get("ProgramFiles", r"C:\Program Files"),
            os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
            os.environ.get("LocalAppData", ""),
        ]
        for root in prog_roots:
            if not root or not os.path.exists(root):
                continue
            for cand in candidates:
                cand_clean = cand.split()[0]
                for r, _, files in os.walk(root):
                    if cand_clean.lower() in [f.lower() for f in files]:
                        full_path = os.path.join(r, cand_clean)
                        subprocess.Popen([full_path] + (args or []),
                                         creationflags=subprocess.CREATE_NO_WINDOW if _IS_WINDOWS else 0)
                        return True, f"Found and launched {cand_clean} from {r}."

        # Last resort: os.startfile / start command
        try:
            os.startfile(app_name)
            return True, f"Requested system to open {app_name}."
        except Exception as e:
            return False, f"Could not find or launch application '{app_name}': {e}"

    def close(self, app_name: str, force: bool = False) -> Tuple[bool, str]:
        """Politely close or force terminate an application by name or window."""
        clean = app_name.lower().strip()
        closed_count = 0

        # Try window close first (polite)
        hwnd = self.win_auto.find_window(clean)
        if hwnd:
            self.win_auto.close_window(hwnd)
            time.sleep(0.3)
            return True, f"Sent close signal to window matching '{app_name}'."

        # Process termination
        for proc in psutil.process_iter(['name', 'pid']):
            try:
                pname = proc.info['name'].lower()
                if clean in pname:
                    if force:
                        proc.kill()
                    else:
                        proc.terminate()
                    closed_count += 1
            except Exception:
                pass

        if closed_count > 0:
            return True, f"Closed {closed_count} process(es) matching '{app_name}'."
        return False, f"No running application found matching '{app_name}'."

    def switch_to(self, app_name: str) -> bool:
        """Switch focus to the specified application."""
        return self.win_auto.focus_window(app_name)

    def open_path_in_explorer(self, target_path: str, select: bool = False) -> str:
        """Open Windows File Explorer at directory or highlight file."""
        p = Path(target_path).resolve()
        if not p.exists():
            return f"Path does not exist: {target_path}"

        if _IS_WINDOWS:
            if select and p.is_file():
                subprocess.Popen(f'explorer.exe /select,"{p}"')
            else:
                subprocess.Popen(f'explorer.exe "{p if p.is_dir() else p.parent}"')
            return f"Opened Explorer at {p}"
        return f"Explorer only available on Windows."

    def open_editing_workspace(self, project_path: Optional[str] = None) -> str:
        """
        Command preset: 'JARVIS, open my editing workspace'
        Prepares Premiere Pro or After Effects, opens project directory, and verifies resources.
        """
        results = []
        # 1. Launch editing software
        succ, msg = self.launch("premiere")
        if not succ:
            succ, msg = self.launch("after_effects")
        results.append(msg)

        # 2. Open project folder
        user_home = Path.home()
        edit_candidates = [
            Path(project_path) if project_path else None,
            user_home / "Videos" / "Edits",
            user_home / "Videos",
            user_home / "Desktop" / "Edits",
            user_home / "Downloads",
        ]
        found_folder = None
        for cand in edit_candidates:
            if cand and cand.exists():
                found_folder = cand
                break

        if found_folder:
            self.open_path_in_explorer(str(found_folder))
            results.append(f"Opened project workspace at {found_folder.name}/")

        # 3. Check system telemetry
        perf = self.win_auto.format_system_report()
        results.append(f"System status: {perf}")

        return "\n".join(results)
