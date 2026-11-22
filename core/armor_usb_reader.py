"""Add-on ESP32 armor reader: USB Serial is PRIMARY; Wi-Fi is SECONDARY.

This file is intentionally standalone. It does not modify or import the existing
core.armor_bridge module and does not change the existing JARVIS action.

Usage from a Python test or a future approved integration:
    from core.armor_usb_reader import get_shared_reader
    reader = get_shared_reader()
    reader.start()
    print(reader.get_snapshot())
    # at shutdown: reader.stop()

Requires: pip install pyserial
"""
from __future__ import annotations

import json
import threading
import time
from typing import Any
from urllib.request import Request, urlopen

SERIAL_PORT = "COM9"
SERIAL_BAUD = 115200
SERIAL_STALE_SECONDS = 5.0
WIFI_URL = "http://192.168.4.1/api/sensors"
POLL_INTERVAL_SECONDS = 0.5
WIFI_TIMEOUT_SECONDS = 1.2


def _number(value: Any):
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
        return result if result == result and abs(result) != float("inf") else None
    except (TypeError, ValueError):
        return None


def _normalise(payload: dict, source: str) -> dict:
    lat = _number(payload.get("latitude", payload.get("lat")))
    lon = _number(payload.get("longitude", payload.get("lon", payload.get("lng"))))
    gps_fix = payload.get("gps_fix")
    if gps_fix is None:
        gps_fix = lat is not None and lon is not None
    water = payload.get("water_detected")
    return {
        "connected": True,
        "source": source,
        "temperature_c": _number(payload.get("temperature_c", payload.get("temperature"))),
        "heart_rate_bpm": _number(payload.get("heart_rate_bpm", payload.get("bpm", payload.get("heartbeat")))),
        "latitude": lat,
        "longitude": lon,
        "gps_fix": bool(gps_fix),
        "water_detected": water if isinstance(water, bool) else None,
        "water_raw": _number(payload.get("water_raw")),
        "uptime_ms": _number(payload.get("uptime_ms")),
        "updated_at": time.time(),
        "error": "",
    }


class ArmorUSBReader:
    """Reads USB first; uses the ESP32 Wi-Fi API only when USB is unavailable/stale."""

    def __init__(self, port: str = SERIAL_PORT, baud: int = SERIAL_BAUD,
                 wifi_url: str = WIFI_URL):
        self.port = port
        self.baud = baud
        self.wifi_url = wifi_url
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread = None
        self._serial = None
        self._last_usb = None
        self._snapshot = {
            "connected": False, "source": None,
            "temperature_c": None, "heart_rate_bpm": None,
            "latitude": None, "longitude": None, "gps_fix": False,
            "water_detected": None, "water_raw": None, "uptime_ms": None,
            "updated_at": None, "error": "Waiting for ESP32 on USB (com9)",
        }

    def _publish(self, data: dict) -> dict:
        with self._lock:
            self._snapshot = dict(data)
            return dict(self._snapshot)

    def get_snapshot(self) -> dict:
        with self._lock:
            return dict(self._snapshot)

    def _read_usb_line(self):
        try:
            import serial  # supplied by pyserial
            if self._serial is None or not self._serial.is_open:
                self._serial = serial.Serial(self.port, self.baud, timeout=0.25)
                # Discard any partial line buffered during port opening.
                self._serial.reset_input_buffer()
            raw = self._serial.readline()
            if not raw:
                return None
            payload = json.loads(raw.decode("utf-8", errors="replace").strip())
            if not isinstance(payload, dict):
                return None
            return _normalise(payload, "USB")
        except Exception:
            self._close_serial()
            return None

    def _close_serial(self):
        try:
            if self._serial is not None:
                self._serial.close()
        except Exception:
            pass
        self._serial = None

    def _read_wifi(self):
        try:
            request = Request(self.wifi_url, headers={"Accept": "application/json", "User-Agent": "JARVIS-Armor-Addon/1.0"})
            with urlopen(request, timeout=WIFI_TIMEOUT_SECONDS) as response:
                if getattr(response, "status", 200) != 200:
                    raise RuntimeError(f"ESP32 HTTP status {response.status}")
                payload = json.loads(response.read(65536).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("ESP32 response was not a JSON object")
            return _normalise(payload, "Wi-Fi")
        except Exception as exc:
            return {
                "connected": False, "source": None,
                "temperature_c": None, "heart_rate_bpm": None,
                "latitude": None, "longitude": None, "gps_fix": False,
                "water_detected": None, "water_raw": None, "uptime_ms": None,
                "updated_at": time.time(), "error": str(exc)[:180],
            }

    def fetch_now(self) -> dict:
        """Try USB first; if no fresh USB line, try Wi-Fi as secondary."""
        usb_data = self._read_usb_line()
        if usb_data is not None:
            self._last_usb = time.monotonic()
            return self._publish(usb_data)

        if self._last_usb is not None and time.monotonic() - self._last_usb <= SERIAL_STALE_SECONDS:
            # Keep the last known USB data briefly rather than switching sources
            # during a momentary gap between serial JSON lines.
            return self.get_snapshot()

        wifi_data = self._read_wifi()
        if wifi_data.get("connected"):
            return self._publish(wifi_data)

        current = self.get_snapshot()
        current.update({"connected": False, "source": None, "updated_at": time.time(),
                        "error": f"USB {self.port} unavailable; Wi-Fi fallback failed: {wifi_data['error']}"})
        return self._publish(current)

    def start(self):
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop.clear()
            self._thread = threading.Thread(target=self._loop, name="JARVIS-Armor-USB-Priority", daemon=True)
            self._thread.start()

    def _loop(self):
        while not self._stop.is_set():
            self.fetch_now()
            self._stop.wait(POLL_INTERVAL_SECONDS)

    def stop(self):
        self._stop.set()
        self._close_serial()


_shared_reader = ArmorUSBReader()


def get_shared_reader() -> ArmorUSBReader:
    return _shared_reader
