"""Wi-Fi telemetry bridge for the JARVIS exhibition armor.

The ESP32-WROOM-32 serves JSON at /api/sensors. This module polls it on a
daemon thread so the Qt interface never blocks on network I/O.
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Callable
from urllib.request import Request, urlopen

_BASE_DIR = Path(__file__).resolve().parent.parent
_CONFIG_FILE = _BASE_DIR / "config" / "armor_esp32.json"
_DEFAULTS = {
    "enabled": True,
    "url": "http://192.168.4.1/api/sensors",
    "poll_interval_seconds": 2.0,
    "request_timeout_seconds": 1.5,
}

def _config() -> dict:
    cfg = dict(_DEFAULTS)
    try:
        loaded = json.loads(_CONFIG_FILE.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            cfg.update(loaded)
    except Exception:
        pass
    cfg["url"] = str(cfg.get("url") or _DEFAULTS["url"]).strip()
    try:
        cfg["poll_interval_seconds"] = max(0.5, min(30.0, float(cfg.get("poll_interval_seconds", 2))))
    except (TypeError, ValueError):
        cfg["poll_interval_seconds"] = 2.0
    try:
        cfg["request_timeout_seconds"] = max(0.4, min(8.0, float(cfg.get("request_timeout_seconds", 1.5))))
    except (TypeError, ValueError):
        cfg["request_timeout_seconds"] = 1.5
    return cfg

def _number(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        value = float(value)
        return value if value == value and abs(value) != float("inf") else None
    except (TypeError, ValueError):
        return None

def _normalise(payload: dict) -> dict:
    """Accept the documented sketch fields, USB bridge wrapper, and common alias spellings."""
    if not isinstance(payload, dict):
        return {}
    # Handle USB bridge wrapper format: {"connected": true, "data": {...}}
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    connected = bool(payload.get("connected", True))
    
    temp = data.get("temperature_c", data.get("temperature"))
    bpm = data.get("heart_rate_bpm", data.get("bpm", data.get("heartbeat")))
    lat = data.get("latitude", data.get("lat"))
    lon = data.get("longitude", data.get("lon", data.get("lng")))
    gps_fix = data.get("gps_fix")
    if gps_fix is None:
        gps_fix = _number(lat) is not None and _number(lon) is not None
    water = data.get("water_detected")
    sos = data.get("emergency_alert", data.get("sos", data.get("emergency", False)))
    headlamp = data.get("headlamp_state", False)
    
    return {
        "connected": connected,
        "temperature_c": _number(temp),
        "heart_rate_bpm": _number(bpm),
        "latitude": _number(lat),
        "longitude": _number(lon),
        "gps_fix": bool(gps_fix),
        "water_detected": water if isinstance(water, bool) else None,
        "water_raw": _number(data.get("water_raw")),
        "uptime_ms": _number(data.get("uptime_ms")),
        "headlamp_state": bool(headlamp),
        "sos_triggered": bool(sos),
        "port": payload.get("port") or data.get("port", "COM9"),
        "baud": payload.get("baud") or data.get("baud", 115200),
        "updated_at": time.time(),
        "error": payload.get("error") or "",
    }

class ArmorBridge:
    def __init__(self):
        self._lock = threading.RLock()
        self._fetch_lock = threading.Lock()
        self._listeners: list[Callable[[dict], None]] = []
        self._snapshot = {
            "connected": False, "temperature_c": None,
            "heart_rate_bpm": None, "latitude": None, "longitude": None,
            "gps_fix": False, "water_detected": None, "water_raw": None,
            "uptime_ms": None, "updated_at": None,
            "error": "Waiting for ESP32",
        }
        self._thread = None
        self._stop = threading.Event()

    def add_listener(self, callback: Callable[[dict], None]) -> None:
        if not callable(callback):
            return
        with self._lock:
            self._listeners.append(callback)
            snapshot = dict(self._snapshot)
        try:
            callback(snapshot)
        except Exception:
            pass

    def _publish(self, snapshot: dict) -> dict:
        with self._lock:
            self._snapshot = dict(snapshot)
            listeners = list(self._listeners)
        for callback in listeners:
            try:
                callback(dict(snapshot))
            except Exception:
                pass
        return dict(snapshot)

    def get_snapshot(self) -> dict:
        with self._lock:
            return dict(self._snapshot)

    def fetch_now(self) -> dict:
        cfg = _config()
        if not cfg.get("enabled", True):
            return self._publish({**self.get_snapshot(), "connected": False, "error": "ESP32 integration disabled"})
        with self._fetch_lock:
            # Primary: Local USB bridge endpoint (default: http://127.0.0.1:8765/api/sensors)
            primary_url = cfg.get("url", "http://127.0.0.1:8765/api/sensors")
            urls_to_try = [primary_url]
            fallback_wifi = cfg.get("fallback_wifi_url")
            if fallback_wifi and fallback_wifi != primary_url:
                urls_to_try.append(fallback_wifi)

            last_err = ""
            for url in urls_to_try:
                try:
                    request = Request(url, headers={"Accept": "application/json", "User-Agent": "JARVIS-Armor/1.0"})
                    with urlopen(request, timeout=cfg["request_timeout_seconds"]) as response:
                        if getattr(response, "status", 200) != 200:
                            raise RuntimeError(f"HTTP {response.status}")
                        raw = response.read(65536)
                    payload = json.loads(raw.decode("utf-8"))
                    if not isinstance(payload, dict):
                        raise ValueError("Response must be a JSON object")
                    return self._publish(_normalise(payload))
                except Exception as exc:
                    last_err = str(exc)[:180]
                    continue

            return self._publish({
                "connected": False, "temperature_c": None,
                "heart_rate_bpm": None, "latitude": None, "longitude": None,
                "gps_fix": False, "water_detected": None, "water_raw": None,
                "uptime_ms": None, "updated_at": time.time(),
                "error": last_err or "Bridge unreachable",
            })

    def start(self) -> None:
        with self._lock:
            if self._thread and self._thread.is_alive():
                return
            self._stop.clear()
            self._thread = threading.Thread(target=self._poll_loop, name="JARVIS-ESP32", daemon=True)
            self._thread.start()

    def _poll_loop(self) -> None:
        while not self._stop.is_set():
            cfg = _config()
            if cfg.get("enabled", True):
                self.fetch_now()
            else:
                self._publish({**self.get_snapshot(), "connected": False, "error": "ESP32 integration disabled"})
            self._stop.wait(cfg["poll_interval_seconds"])

    def stop(self) -> None:
        self._stop.set()

_shared = ArmorBridge()

def get_shared_bridge() -> ArmorBridge:
    return _shared
