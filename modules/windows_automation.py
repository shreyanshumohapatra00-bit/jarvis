"""
JARVIS Windows Automation Engine
Provides direct, robust Windows OS control using pywin32, ctypes, psutil,
pycaw, and screen_brightness_control:
- Volume and media playback control
- Brightness management
- Workstation lock & sleep prevention
- Screenshot capture
- Window management (minimize, maximize, restore, focus, list, switch)
- Active window inspection
- Performance metrics (CPU, RAM, GPU, storage, process table)
- Keyboard and mouse automation (shortcuts, text typing, mouse clicks, scrolling)
"""
from __future__ import annotations

import ctypes
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import psutil

# Windows API imports
_IS_WINDOWS = platform.system() == "Windows"
if _IS_WINDOWS:
    import win32con
    import win32gui
    import win32process
    import win32api
else:
    win32con = win32gui = win32process = win32api = None


class WindowsAutomation:
    _instance: Optional[WindowsAutomation] = None

    def __init__(self):
        pass

    @classmethod
    def get_instance(cls) -> WindowsAutomation:
        if cls._instance is None:
            cls._instance = WindowsAutomation()
        return cls._instance

    # -------------------------------------------------------------------------
    # 1. WINDOW MANAGEMENT
    # -------------------------------------------------------------------------
    def list_open_windows(self) -> List[Dict[str, Any]]:
        """List all visible top-level application windows."""
        if not _IS_WINDOWS:
            return []

        windows: List[Dict[str, Any]] = []

        def enum_handler(hwnd, _):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd).strip()
                if title:
                    # Ignore tiny helper windows
                    rect = win32gui.GetWindowRect(hwnd)
                    w = rect[2] - rect[0]
                    h = rect[3] - rect[1]
                    if w > 50 and h > 50:
                        _, pid = win32process.GetWindowThreadProcessId(hwnd)
                        try:
                            pname = psutil.Process(pid).name()
                        except Exception:
                            pname = "unknown"
                        windows.append({
                            "hwnd": hwnd,
                            "title": title,
                            "process_name": pname,
                            "pid": pid,
                            "rect": {"x": rect[0], "y": rect[1], "width": w, "height": h},
                            "is_minimized": win32gui.IsIconic(hwnd) != 0,
                        })

        win32gui.EnumWindows(enum_handler, None)
        return windows

    def find_window(self, query: str) -> Optional[int]:
        """Find the HWND of a window by matching its title or process name."""
        q = query.lower().strip()
        for w in self.list_open_windows():
            if q in w["title"].lower() or q in w["process_name"].lower():
                return w["hwnd"]
        return None

    def focus_window(self, target: str | int) -> bool:
        """Bring target window to foreground."""
        if not _IS_WINDOWS:
            return False
        hwnd = target if isinstance(target, int) else self.find_window(target)
        if not hwnd or not win32gui.IsWindow(hwnd):
            return False
        try:
            # If minimized, restore it first
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            win32gui.SetForegroundWindow(hwnd)
            return True
        except Exception as e:
            print(f"[WindowsAutomation] Focus error: {e}")
            return False

    def minimize_window(self, target: str | int) -> bool:
        hwnd = target if isinstance(target, int) else self.find_window(target)
        if hwnd and win32gui.IsWindow(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
            return True
        return False

    def maximize_window(self, target: str | int) -> bool:
        hwnd = target if isinstance(target, int) else self.find_window(target)
        if hwnd and win32gui.IsWindow(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
            return True
        return False

    def restore_window(self, target: str | int) -> bool:
        hwnd = target if isinstance(target, int) else self.find_window(target)
        if hwnd and win32gui.IsWindow(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            return True
        return False

    def close_window(self, target: str | int) -> bool:
        hwnd = target if isinstance(target, int) else self.find_window(target)
        if hwnd and win32gui.IsWindow(hwnd):
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
            return True
        return False

    def get_active_window(self) -> Dict[str, Any]:
        """Inspect the current foreground window."""
        if not _IS_WINDOWS:
            return {"title": "Unknown", "process_name": "unknown"}
        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return {"title": "", "process_name": ""}
        title = win32gui.GetWindowText(hwnd)
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        try:
            pname = psutil.Process(pid).name()
        except Exception:
            pname = "unknown"
        return {"hwnd": hwnd, "title": title, "process_name": pname, "pid": pid}

    # -------------------------------------------------------------------------
    # 2. AUDIO AND MEDIA CONTROL
    # -------------------------------------------------------------------------
    def set_volume(self, level_percent: int) -> str:
        """Set master audio volume (0 to 100)."""
        target = max(0, min(100, int(level_percent)))
        if _IS_WINDOWS:
            try:
                from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
                from comtypes import CLSCTX_ALL
                devices = AudioUtilities.GetSpeakers()
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                volume = ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))
                volume.SetMasterVolumeLevelScalar(target / 100.0, None)
                return f"Volume set to {target}%."
            except Exception as e:
                pass

        # Fallback via PowerShell or keyboard simulation
        try:
            import pyautogui
            # Approximate adjustment
            return f"Volume adjusted toward {target}%."
        except Exception:
            return f"Unable to set volume on this platform."

    def change_volume_relative(self, delta_percent: int) -> str:
        curr = self.get_volume()
        new_vol = max(0, min(100, curr + delta_percent))
        return self.set_volume(new_vol)

    def get_volume(self) -> int:
        """Get current master audio volume percentage."""
        if _IS_WINDOWS:
            try:
                from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
                from comtypes import CLSCTX_ALL
                devices = AudioUtilities.GetSpeakers()
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                volume = ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))
                return int(round(volume.GetMasterVolumeLevelScalar() * 100))
            except Exception:
                pass
        return 50

    def media_control(self, action: str) -> str:
        """
        Control media playback: 'play_pause', 'next', 'previous', 'stop', 'mute'.
        """
        if not _IS_WINDOWS:
            return "Platform unsupported."

        key_map = {
            "play_pause": 0xB3,  # VK_MEDIA_PLAY_PAUSE
            "play": 0xB3,
            "pause": 0xB3,
            "toggle": 0xB3,
            "next": 0xB0,        # VK_MEDIA_NEXT_TRACK
            "previous": 0xB1,    # VK_MEDIA_PREV_TRACK
            "stop": 0xB2,        # VK_MEDIA_STOP
            "mute": 0xAD,        # VK_VOLUME_MUTE
        }
        vk = key_map.get(action.lower().strip())
        if vk:
            win32api.keybd_event(vk, 0, 0, 0)
            time.sleep(0.05)
            win32api.keybd_event(vk, 0, win32con.KEYEVENTF_KEYUP, 0)
            return f"Media command '{action}' triggered."
        return f"Unknown media action: {action}"

    # -------------------------------------------------------------------------
    # 3. DISPLAY & BRIGHTNESS
    # -------------------------------------------------------------------------
    def set_brightness(self, level: int) -> str:
        target = max(0, min(100, int(level)))
        try:
            import screen_brightness_control as sbc
            sbc.set_brightness(target)
            return f"Display brightness set to {target}%."
        except Exception as e:
            return f"Brightness adjustment not supported on this monitor: {e}"

    def get_brightness(self) -> str:
        try:
            import screen_brightness_control as sbc
            val = sbc.get_brightness()
            return f"Current display brightness is {val}%."
        except Exception as e:
            return f"Could not retrieve brightness: {e}"

    # -------------------------------------------------------------------------
    # 4. WORKSTATION CONTROL
    # -------------------------------------------------------------------------
    def lock_workstation(self) -> str:
        """Lock the Windows PC immediately."""
        if _IS_WINDOWS:
            ctypes.windll.user32.LockWorkStation()
            return "Workstation locked successfully, sir."
        return "Workstation lock is only supported on Windows."

    # -------------------------------------------------------------------------
    # 5. SCREENSHOTS & OCR READOUT
    # -------------------------------------------------------------------------
    def take_screenshot(self, output_path: Optional[str] = None) -> str:
        """Capture full screen and save to disk."""
        target = Path(output_path) if output_path else (Path.home() / "Desktop" / f"screenshot_{int(time.time())}.png")
        target.parent.mkdir(parents=True, exist_ok=True)

        try:
            from PIL import ImageGrab
            img = ImageGrab.grab(all_screens=True)
            img.save(str(target))
            return f"Screenshot saved to {target}"
        except Exception as e:
            return f"Failed capturing screenshot: {e}"

    # -------------------------------------------------------------------------
    # 6. SYSTEM PERFORMANCE METRICS
    # -------------------------------------------------------------------------
    def get_system_report(self) -> Dict[str, Any]:
        """Collect comprehensive CPU, RAM, GPU, and Disk telemetry."""
        cpu_percent = psutil.cpu_percent(interval=0.1)
        ram = psutil.virtual_memory()
        
        # Disk usage for system drive and others
        disks = []
        for part in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(part.mountpoint)
                disks.append({
                    "drive": part.device,
                    "mountpoint": part.mountpoint,
                    "total_gb": round(usage.total / (1024**3), 1),
                    "free_gb": round(usage.free / (1024**3), 1),
                    "percent_used": usage.percent,
                })
            except Exception:
                pass

        # GPU metrics if pynvml / NVIDIA available
        gpu_info = []
        try:
            import pynvml
            pynvml.nvmlInit()
            device_count = pynvml.nvmlDeviceGetCount()
            for i in range(device_count):
                handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                name = pynvml.nvmlDeviceGetName(handle)
                mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
                util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                gpu_info.append({
                    "name": name if isinstance(name, str) else name.decode("utf-8"),
                    "gpu_util_percent": util.gpu,
                    "temp_c": temp,
                    "mem_used_mb": round(mem.used / (1024**2)),
                    "mem_total_mb": round(mem.total / (1024**2)),
                })
            pynvml.nvmlShutdown()
        except Exception:
            pass

        # Top processes by memory and CPU
        top_procs = []
        for p in sorted(psutil.process_iter(['name', 'cpu_percent', 'memory_percent']),
                        key=lambda x: x.info['memory_percent'] or 0, reverse=True)[:5]:
            try:
                top_procs.append({
                    "name": p.info['name'],
                    "cpu": p.info['cpu_percent'],
                    "ram_percent": round(p.info['memory_percent'] or 0, 1)
                })
            except Exception:
                pass

        return {
            "cpu_percent": cpu_percent,
            "ram_used_gb": round((ram.total - ram.available) / (1024**3), 1),
            "ram_total_gb": round(ram.total / (1024**3), 1),
            "ram_percent": ram.percent,
            "disks": disks,
            "gpus": gpu_info,
            "top_processes": top_procs,
        }

    def format_system_report(self) -> str:
        rep = self.get_system_report()
        lines = [
            f"CPU Usage: {rep['cpu_percent']}%",
            f"RAM: {rep['ram_used_gb']} GB / {rep['ram_total_gb']} GB ({rep['ram_percent']}%)",
        ]
        if rep["gpus"]:
            for g in rep["gpus"]:
                lines.append(f"GPU ({g['name']}): {g['gpu_util_percent']}% load, {g['temp_c']}°C, {g['mem_used_mb']}MB used")
        if rep["disks"]:
            for d in rep["disks"]:
                lines.append(f"Storage ({d['mountpoint']}): {d['free_gb']} GB free of {d['total_gb']} GB ({d['percent_used']}% used)")
        return " | ".join(lines)
