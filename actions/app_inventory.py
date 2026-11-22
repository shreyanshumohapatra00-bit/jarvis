"""Additive JARVIS action: discover installed applications on Windows.

This module is intentionally self-contained and read-only. It does not edit
registry entries, install/uninstall apps, or alter existing launch behavior.
"""
from __future__ import annotations
import os
import platform
import subprocess
from pathlib import Path


def _windows_apps():
    found = {}
    roots = [
        Path(os.environ.get("ProgramData", r"C:\\ProgramData")) / "Microsoft/Windows/Start Menu/Programs",
        Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
        Path(os.environ.get("ProgramFiles", r"C:\\Program Files")),
        Path(os.environ.get("ProgramFiles(x86)", r"C:\\Program Files (x86)")),
    ]
    for root in roots:
        if not root.exists():
            continue
        try:
            for path in root.rglob("*.lnk") if "Start Menu" in str(root) else root.iterdir():
                if path.is_file():
                    found.setdefault(path.stem.casefold(), path.stem)
        except (OSError, PermissionError):
            continue
    # Registered Apps list is queried read-only; errors simply omit this source.
    try:
        cmd = ["powershell", "-NoProfile", "-Command",
               "Get-StartApps | Select-Object -ExpandProperty Name"]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=8,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode == 0:
            for name in result.stdout.splitlines():
                name = name.strip()
                if name:
                    found.setdefault(name.casefold(), name)
    except (OSError, subprocess.SubprocessError):
        pass
    return sorted(found.values(), key=str.casefold)


def discover_applications(parameters: dict) -> str:
    if platform.system() != "Windows":
        return "Application discovery currently supports Windows only."
    query = str((parameters or {}).get("query", "")).strip().casefold()
    apps = _windows_apps()
    if query:
        apps = [name for name in apps if query in name.casefold()]
    if not apps:
        return f"No installed application names matched{(' ' + query) if query else ''}."
    limit = max(1, min(int((parameters or {}).get("limit", 30)), 100))
    shown = apps[:limit]
    suffix = f" Showing {len(shown)} of {len(apps)} matches." if len(apps) > limit else ""
    return "Installed applications: " + "; ".join(shown) + "." + suffix


TOOL = {
    "name": "discover_installed_applications",
    "description": "Read-only search/list of installed Windows applications and Start Menu entries. Does not launch, install, or modify applications.",
    "parameters": {"type": "OBJECT", "properties": {
        "query": {"type": "STRING", "description": "Optional substring to filter application names."},
        "limit": {"type": "INTEGER", "description": "Maximum results, 1-100."}
    }},
    "handler": discover_applications,
    "tier": "extra",
    "brief": "Search installed Windows applications (read-only)."
}
