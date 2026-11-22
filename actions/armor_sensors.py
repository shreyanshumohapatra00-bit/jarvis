"""JARVIS action: read live armor telemetry shared with the SMART ARMOR dashboard.

Preferred source is the dashboard's local USB bridge at 127.0.0.1:8765.
If it is unavailable, fall back to JARVIS's existing ESP32 bridge.
"""
import json
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from core.armor_bridge import get_shared_bridge

DASHBOARD_SENSOR_URL = "http://127.0.0.1:8765/api/sensors"

def _dashboard_snapshot():
    req = Request(DASHBOARD_SENSOR_URL, headers={"Accept": "application/json"})
    with urlopen(req, timeout=1.2) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, dict) or not payload.get("connected") or not isinstance(payload.get("data"), dict):
        raise RuntimeError("SMART ARMOR dashboard bridge has no live sensor data")
    d = payload["data"]
    return {
        "connected": True,
        "temperature_c": d.get("temperature_c"),
        "heart_rate_bpm": d.get("heart_rate_bpm"),
        "latitude": d.get("latitude"),
        "longitude": d.get("longitude"),
        "gps_fix": bool(d.get("gps_fix")),
        "water_detected": d.get("water_detected"),
        "water_raw": d.get("water_raw"),
        "uptime_ms": d.get("uptime_ms"),
        "updated_at": payload.get("last_update"),
        "error": "",
        "source": "dashboard_usb_bridge",
    }

def armor_sensor_status(parameters: dict, player=None) -> str:
    try:
        snapshot = _dashboard_snapshot()
    except Exception:
        # Preserve the original JARVIS ESP32 route as a fallback.
        snapshot = get_shared_bridge().fetch_now()
    if player is not None and hasattr(player, "set_armor_snapshot"):
        try:
            player.set_armor_snapshot(snapshot)
        except Exception:
            pass
    if not snapshot.get("connected"):
        return ("I cannot read live armor sensors because the dashboard USB bridge and ESP32 are unavailable. "
                "Start the SMART ARMOR USB bridge and check the ESP32 connection. Do not invent a sensor value.")
    sensor = str((parameters or {}).get("sensor", "all")).strip().lower()
    temp, bpm = snapshot.get("temperature_c"), snapshot.get("heart_rate_bpm")
    lat, lon, gps_fix = snapshot.get("latitude"), snapshot.get("longitude"), snapshot.get("gps_fix")
    water = snapshot.get("water_detected")
    values = {
        "temperature": f"Armor temperature: {temp:.1f} degrees Celsius." if temp is not None else "Armor temperature sensor has no valid reading.",
        "heartbeat": f"Heartbeat sensor: {bpm:.0f} beats per minute." if bpm is not None else "Heartbeat sensor has no valid reading.",
        "gps": (f"GPS fix: latitude {lat:.6f}, longitude {lon:.6f}." if gps_fix and lat is not None and lon is not None else "GPS has no satellite fix yet."),
        "water": ("Water detected by the armor sensor." if water is True else "No water detected by the armor sensor." if water is False else "Water sensor has no valid reading."),
    }
    if sensor in values:
        return values[sensor]
    return "Live ESP32 armor telemetry. " + " ".join(values.values())

TOOL = {
    "name": "armor_sensor_status",
    "description": (
        "Read live armor sensor telemetry shared with the SMART ARMOR dashboard. "
        "Prefer the dashboard's local USB bridge, falling back to JARVIS's ESP32 bridge. "
        "Call whenever asked about armor temperature, heartbeat/pulse, GPS/location, water detection, or sensor status. "
        "Never estimate or invent readings; report missing/offline sensors clearly."
    ),
    "parameters": {"type": "OBJECT", "properties": {"sensor": {
        "type": "STRING", "enum": ["all", "temperature", "heartbeat", "gps", "water"]}}, "required": ["sensor"]},
    "handler": armor_sensor_status,
    "tier": "core",
    "brief": "Fetch live armor sensor readings shared with the SMART ARMOR dashboard."
}
