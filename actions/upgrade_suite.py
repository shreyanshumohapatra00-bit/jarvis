"""Additive local upgrade actions for J.A.R.V.I.S.

Only uses standard-library facilities. Network/account integrations are not
pretended: this module provides safe local workflows and capability guidance.
"""
from __future__ import annotations
import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "upgrade_suite"
DATA.mkdir(parents=True, exist_ok=True)


def _text(p, key, default=""):
    return str((p or {}).get(key, default)).strip()


def safe_file_tool(parameters: dict) -> str:
    p = parameters or {}; mode = _text(p, "mode").lower(); src = Path(_text(p,"source")).expanduser()
    dst = Path(_text(p,"destination")).expanduser()
    if mode == "search":
        root = Path(_text(p,"folder", str(Path.home()))).expanduser()
        pattern = _text(p,"pattern") or "*"
        if not root.is_dir(): return "Search folder does not exist."
        matches=[]
        try:
            for x in root.rglob(pattern):
                if x.is_file(): matches.append(str(x))
                if len(matches)>=100: break
        except OSError as e: return f"Search failed: {e}"
        return "\n".join(matches) if matches else "No matching files found."
    if mode == "mkdir":
        if not dst: return "Provide a destination folder."
        if dst.exists(): return "That folder already exists; nothing changed."
        try: dst.mkdir(parents=True, exist_ok=False); return f"Created folder: {dst}"
        except OSError as e: return f"Could not create folder: {e}"
    if mode in ("copy", "move", "rename"):
        if not src.exists() or not dst: return "Provide an existing source and destination."
        if dst.exists(): return "Destination already exists; refusing to overwrite."
        if mode in ("move", "rename") and _text(p,"confirmed").lower() not in ("yes","true"):
            return f"Confirmation required before changing the existing file: {src} → {dst}. Reissue with confirmed=yes."
        try:
            if mode == "copy": shutil.copy2(src,dst)
            else: src.rename(dst)
            return f"{mode.title()} completed: {dst}"
        except OSError as e: return f"File operation failed: {e}"
    return "Supported modes: search, mkdir, copy, move, rename. No delete or overwrite operation is available."


def local_calendar(parameters: dict) -> str:
    p=parameters or {}; mode=_text(p,"mode").lower(); file=DATA/"calendar.json"
    try: events=json.loads(file.read_text(encoding="utf-8")) if file.exists() else []
    except Exception: events=[]
    if mode == "list":
        return "No locally saved events." if not events else "\n".join(f"{e['when']} — {e['title']}" for e in events[:50])
    if mode == "add":
        title=_text(p,"title"); when=_text(p,"when")
        if not title or not when: return "Provide event title and date/time (ISO format recommended)."
        events.append({"title":title,"when":when,"created":dt.datetime.now().isoformat(timespec="seconds")})
        file.write_text(json.dumps(events,indent=2),encoding="utf-8")
        return f"Saved local event: {title} — {when}. This is a local calendar, not Google Calendar sync."
    return "Modes: list, add. Events are stored locally; no external calendar is accessed."


def serious_mode(parameters: dict) -> str:
    enabled=_text(parameters,"enabled").lower() in ("yes","true","on","1","activate")
    state=DATA/"serious_mode.json"; state.write_text(json.dumps({"enabled":enabled,"updated":dt.datetime.now().isoformat()}),encoding="utf-8")
    return "SERIOUS MODE state saved as ON. Existing GUI theme was not changed." if enabled else "SERIOUS MODE state saved as OFF. Existing GUI theme was not changed."


def integration_helper(parameters: dict) -> str:
    p=parameters or {}; service=_text(p,"service").lower(); action=_text(p,"action").lower(); text=_text(p,"text")
    if service in ("whatsapp","email") and action=="draft":
        if not text: return "Provide the message/email text to draft."
        scheme="https://web.whatsapp.com/" if service=="whatsapp" else "mailto:?body="+urllib.parse.quote(text)
        if service=="whatsapp":
            scheme += "?text="+urllib.parse.quote(text)
        webbrowser.open(scheme)
        return f"Opened {service} draft workflow. Review recipient and content and send manually; JARVIS did not send anything."
    if service in ("instagram","calendar","calls","mobile","sports","video"):
        return (f"{service.title()} integration is not configured in this project. It requires a supported provider/API, authentication, and testing. "
                "No account access or unsupported automation was attempted.")
    return "Supported service labels: whatsapp, email, instagram, calendar, calls, mobile, sports, video. Draft mode is available for WhatsApp/email only."


def armor_status(parameters: dict) -> str:
    url=_text(parameters,"url","http://127.0.0.1:8765/api/sensors")
    if not url.startswith(("http://127.0.0.1", "http://192.168.4.1")):
        return "For safety, sensor status only accepts the local bridge or ESP32 AP endpoint."
    try:
        with urllib.request.urlopen(url, timeout=2.5) as r: data=json.loads(r.read().decode("utf-8"))
        return "ESP32 telemetry: "+json.dumps(data,ensure_ascii=False)
    except Exception as e: return f"Could not read ESP32 telemetry: {e}"


def tool(name, description, properties, required, handler):
    return {"name":name,"description":description,"parameters":{"type":"OBJECT","properties":properties,"required":required},"handler":handler,"tier":"extra"}

TOOL = tool("safe_file_operations", "Search, create folders, copy files, or move/rename with explicit confirmation. Never deletes or overwrites.", {
 "mode":{"type":"STRING","description":"search, mkdir, copy, move, or rename"},"folder":{"type":"STRING"},"pattern":{"type":"STRING"},"source":{"type":"STRING"},"destination":{"type":"STRING"},"confirmed":{"type":"STRING","description":"yes only after the user confirms a move/rename"}}, ["mode"], safe_file_tool)

# The remaining actions are discovered from separate modules below.
