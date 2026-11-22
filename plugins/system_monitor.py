"""
JARVIS plugin: PC system monitor.

Reports CPU, memory, disk, battery and network information.
Requires psutil for live metrics: pip install psutil
"""
from __future__ import annotations

import platform
import shutil
from pathlib import Path

try:
    import psutil
except ImportError:
    psutil = None


PLUGIN = {
    "name": "system_monitor",
    "description": (
        "Reports this computer's current system health: CPU usage, RAM usage, "
        "disk space, battery status, uptime and network activity. Use for "
        "questions such as 'check my PC', 'how much RAM is being used', "
        "'is my laptop healthy', or 'how much disk space is left'. "
        "This plugin is read-only and does not change system settings."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "detail": {
                "type": "STRING",
                "description": "summary or full (default: summary)",
                "enum": ["summary", "full"],
            }
        },
        "required": [],
    },
}


def _bytes(value: int) -> str:
    amount = float(max(0, value))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if amount < 1024 or unit == "TB":
            return f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{amount:.1f} TB"


def _disk_lines() -> list[str]:
    lines = []
    seen = set()
    for mount in ("/",):
        try:
            usage = shutil.disk_usage(mount)
            lines.append(
                f"Disk {mount}: {_bytes(usage.used)} used / "
                f"{_bytes(usage.total)} total, {_bytes(usage.free)} free"
            )
        except OSError:
            pass

    if platform.system() == "Windows":
        for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
            root = f"{letter}:\\"
            try:
                usage = shutil.disk_usage(root)
                key = root.lower()
                if key not in seen:
                    seen.add(key)
                    lines.append(
                        f"Disk {letter}: {_bytes(usage.used)} used / "
                        f"{_bytes(usage.total)} total, {_bytes(usage.free)} free"
                    )
            except OSError:
                continue
    return lines


def _status(detail: str = "summary") -> str:
    lines = [
        f"System: {platform.system()} {platform.release()}",
        f"Device architecture: {platform.machine()}",
        f"Logical CPU cores: {__import__('os').cpu_count() or 'unknown'}",
    ]

    if psutil is None:
        lines.append(
            "Live CPU, RAM, battery and uptime metrics need psutil. "
            "Install it with: python -m pip install psutil"
        )
    else:
        try:
            lines.append(f"CPU usage: {psutil.cpu_percent(interval=0.4):.0f}%")
        except Exception:
            lines.append("CPU usage: unavailable")
        try:
            mem = psutil.virtual_memory()
            lines.append(
                f"RAM: {mem.percent:.0f}% used "
                f"({_bytes(mem.used)} / {_bytes(mem.total)}), "
                f"{_bytes(mem.available)} available"
            )
        except Exception:
            lines.append("RAM: unavailable")
        try:
            boot = psutil.boot_time()
            uptime_seconds = max(0, int(__import__("time").time() - boot))
            hours, rem = divmod(uptime_seconds, 3600)
            days, hours = divmod(hours, 24)
            lines.append(f"Uptime: {days}d {hours}h {rem // 60}m")
        except Exception:
            lines.append("Uptime: unavailable")
        try:
            battery = psutil.sensors_battery()
            if battery is None:
                lines.append("Battery: no battery detected")
            else:
                state = "charging" if battery.power_plugged else "not charging"
                lines.append(f"Battery: {battery.percent:.0f}% ({state})")
        except Exception:
            lines.append("Battery: unavailable")
        if detail == "full":
            try:
                net = psutil.net_io_counters()
                lines.append(
                    f"Network totals: sent {_bytes(net.bytes_sent)}, "
                    f"received {_bytes(net.bytes_recv)}"
                )
            except Exception:
                lines.append("Network totals: unavailable")

    lines.extend(_disk_lines())
    return "\n".join(lines)


def run(parameters: dict, player=None, session_memory=None) -> str:
    params = parameters or {}
    detail = str(params.get("detail") or "summary").strip().lower()
    if detail not in ("summary", "full"):
        detail = "summary"
    result = _status(detail)
    if player is not None:
        try:
            player.write_log("[SystemMonitor] PC status checked.")
        except Exception:
            pass
    return result
