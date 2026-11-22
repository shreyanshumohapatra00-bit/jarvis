"""SMART ARMOR USB serial bridge & Bi-directional Hardware Controller.
Reads newline-delimited JSON from ESP32, delivers headlamp control commands,
handles independent SOS physical button triggers, and exposes REST endpoints on localhost:8765.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    serial = None
    list_ports = None

# Bridge global state
state = {
    "connected": False,
    "last_update": None,
    "data": {
        "temperature_c": None,
        "humidity_percent": None,
        "heart_rate_bpm": None,
        "latitude": None,
        "longitude": None,
        "gps_fix": False,
        "water_detected": None,
        "water_raw": None,
        "headlamp_state": False,
        "emergency_alert": False,
        "sos_event_id": 0,
        "uptime_ms": 0
    },
    "error": None
}

lock = threading.Lock()
serial_obj = None
serial_lock = threading.Lock()
last_handled_sos_id = 0

def send_serial_command(cmd: str) -> bool:
    """Send a command string directly to ESP32 over serial."""
    global serial_obj
    with serial_lock:
        if serial_obj and serial_obj.is_open:
            try:
                line = (cmd.strip() + "\n").encode("utf-8")
                serial_obj.write(line)
                serial_obj.flush()
                return True
            except Exception as e:
                print(f"[Bridge] Serial send failed: {e}")
                return False
    return False

def on_sos_event_detected(event_data: dict):
    """
    Independent SOS event dispatcher:
    1. Log emergency event
    2. Dispatch WhatsApp emergency alert if configured
    3. Dispatch emergency phone call if configured
    """
    global last_handled_sos_id
    sos_id = event_data.get("sos_event_id", event_data.get("event_id", 0))
    if sos_id and sos_id == last_handled_sos_id:
        return  # prevent duplicate dispatch
    last_handled_sos_id = sos_id

    print(f"\n🚨 [CRITICAL ALERT] PHYSICAL SOS BUTTON ACTIVATED ON SMART ARMOR! (ID: {sos_id}) 🚨")
    
    # Run notifications asynchronously so serial reading is never blocked
    def _dispatch_emergency():
        # Dispatch WhatsApp Alert
        try:
            from modules.whatsapp_cloud import WhatsAppCloudService
            wa = WhatsAppCloudService.get_instance()
            if wa.is_configured():
                res = wa.send_emergency_alert(f"Physical SOS button pressed on Smart Armor! Event ID: {sos_id}.")
                print(f"[SOS Alert] WhatsApp dispatch result: {res}")
        except Exception as e:
            print(f"[SOS Alert] WhatsApp alert error: {e}")

        # Dispatch Phone Call Alert
        try:
            from modules.voice_call_manager import VoiceCallManager
            call_mgr = VoiceCallManager.get_instance()
            if call_mgr.is_configured():
                res = call_mgr.initiate_emergency_call(f"Physical SOS button triggered on Smart Armor. Event ID {sos_id}.")
                print(f"[SOS Alert] Emergency phone call result: {res}")
        except Exception as e:
            print(f"[SOS Alert] Emergency call error: {e}")

    threading.Thread(target=_dispatch_emergency, daemon=True, name="SOS-Dispatcher").start()

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/", "/health", "/api/sensors"):
            with lock:
                payload = dict(state)
            raw = json.dumps(payload).encode("utf-8")
            self._respond_json(raw)

        elif path == "/api/headlamp":
            qs = parse_qs(parsed.query)
            action = qs.get("action", ["status"])[0].lower()
            cmd = ""
            if action in ("on", "1", "true"):
                cmd = "{\"cmd\":\"headlamp_on\"}"
            elif action in ("off", "0", "false"):
                cmd = "{\"cmd\":\"headlamp_off\"}"
            elif action in ("toggle",):
                cmd = "{\"cmd\":\"headlamp_toggle\"}"

            ok = False
            if cmd:
                ok = send_serial_command(cmd)

            with lock:
                curr_state = state["data"].get("headlamp_state", False) if state["data"] else False
            
            # If simulated or sent, reflect expected state if command sent
            if ok:
                if action in ("on", "1", "true"):
                    curr_state = True
                elif action in ("off", "0", "false"):
                    curr_state = False
                elif action in ("toggle",):
                    curr_state = not curr_state
                with lock:
                    if state["data"]:
                        state["data"]["headlamp_state"] = curr_state

            resp = {"status": "ok" if ok else "command_forwarded", "headlamp_state": curr_state}
            self._respond_json(json.dumps(resp).encode("utf-8"))

        elif path == "/api/sos/trigger":
            # Test endpoint for SOS trigger
            on_sos_event_detected({"sos_event_id": int(time.time()), "emergency": True})
            self._respond_json(json.dumps({"status": "sos_triggered"}).encode("utf-8"))

        else:
            self.send_error(404)

    def _respond_json(self, raw_bytes: bytes):
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(raw_bytes)))
        self.end_headers()
        self.wfile.write(raw_bytes)

    def log_message(self, *_):
        pass

def serial_worker(port, baud):
    global serial_obj
    if serial is None:
        with lock:
            state.update(connected=False, error="pyserial not installed")
        print("[Bridge] pyserial is missing. Run: pip install pyserial")
        return

    while True:
        try:
            # Auto-detect COM port if requested port not found or default
            target_port = port
            if list_ports:
                available = [p.device for p in list_ports.comports()]
                if target_port not in available and available:
                    # Prefer COM9, then com9, then any USB-serial device
                    if "COM9" in available:
                        target_port = "COM9"
                    elif "com9" in available:
                        target_port = "com9"
                    else:
                        target_port = available[0]

            with serial.Serial(target_port, baud, timeout=1) as ser:
                with serial_lock:
                    serial_obj = ser
                with lock:
                    state.update(connected=True, error=None, port=target_port, baud=baud)
                print(f"[Bridge] ESP32 connected via {target_port} at {baud}. Bi-directional link ready.")
                
                while True:
                    line = ser.readline().decode("utf-8", errors="replace").strip()
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    # Check for SOS alert event
                    if data.get("emergency") or data.get("emergency_alert") or data.get("type") == "sos_event":
                        on_sos_event_detected(data)

                    with lock:
                        # Merge update
                        current_data = state["data"] or {}
                        current_data.update(data)
                        current_data["port"] = target_port
                        current_data["baud"] = baud
                        state.update(connected=True, last_update=time.time(), data=current_data, port=target_port, baud=baud, error=None)
        except (serial.SerialException, OSError) as exc:
            with serial_lock:
                serial_obj = None
            with lock:
                state.update(connected=False, error=str(exc))
            time.sleep(2)

def main():
    parser = argparse.ArgumentParser(description="ESP32 USB Serial & Smart Armor Controller Bridge")
    parser.add_argument("--port", help="COM port, e.g. COM9", default=os.environ.get("ESP32_SERIAL_PORT", "COM9"))
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--http-port", type=int, default=8765)
    args = parser.parse_args()

    port = args.port
    if list_ports:
        ports = list(list_ports.comports())
        for p in ports:
            if "Silicon Labs" in p.description or "CH340" in p.description or "USB" in p.description or "COM9" in p.device:
                port = p.device
                break

    threading.Thread(target=serial_worker, args=(port or "COM9", args.baud), daemon=True).start()
    server = ThreadingHTTPServer((args.host, args.http_port), Handler)
    print(f"JARVIS Smart Armor Bridge Endpoint: http://{args.host}:{args.http_port}/api/sensors")
    print(f"Headlamp Control Endpoint: http://{args.host}:{args.http_port}/api/headlamp?action=[on|off|toggle]")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopping bridge...")
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
