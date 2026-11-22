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
            with lock:
                curr_state = state["data"].get("headlamp_state", False) if state["data"] else False

            cmd = ""
            if action in ("on", "1", "true"):
                cmd = "HEADLIGHT_ON"
            elif action in ("off", "0", "false"):
                cmd = "HEADLIGHT_OFF"
            elif action == "toggle":
                cmd = "HEADLIGHT_OFF" if curr_state else "HEADLIGHT_ON"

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
            target_port = port
            if list_ports:
                available = [p.device for p in list_ports.comports()]
                if target_port not in available and available:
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
                    # The current Arduino sketch sends CSV lines beginning
                    # with DATA, and a plain-text SOS event. Keep JSON support
                    # too, so older/newer firmware remains compatible.
                    if line == "SOS":
                        with lock:
                            current_data = dict(state["data"] or {})
                            current_data["emergency_alert"] = True
                            current_data["sos_event_id"] = int(current_data.get("sos_event_id") or 0) + 1
                            state.update(
                                connected=True,
                                last_update=time.time(),
                                data=current_data,
                                error=None
                            )
                            event_data = {
                                "sos_event_id": current_data["sos_event_id"],
                                "emergency": True
                            }
                        on_sos_event_detected(event_data)
                        continue

                    data = None

                    if line.startswith("DATA,"):
                        parts = line.split(",")
                        if len(parts) == 8:
                            try:
                                temperature = float(parts[1])
                                humidity = float(parts[2])
                                bpm = float(parts[3])
                                latitude = float(parts[4])
                                longitude = float(parts[5])
                                gps_fix = parts[6].strip() == "1"
                                headlamp_on = parts[7].strip() == "1"

                                data = {
                                    "temperature_c": temperature if temperature >= 0 else None,
                                    "humidity_percent": humidity if humidity >= 0 else None,
                                    "heart_rate_bpm": bpm if bpm > 0 else None,
                                    "latitude": latitude if gps_fix else None,
                                    "longitude": longitude if gps_fix else None,
                                    "gps_fix": gps_fix,
                                    "headlamp_state": headlamp_on
                                }
                            except ValueError:
                                print(f"[Bridge] Ignoring malformed DATA line: {line}")
                                continue
                        else:
                            print(f"[Bridge] Ignoring DATA line with {len(parts)} fields (expected 8): {line}")
                            continue
                    else:
                        try:
                            data = json.loads(line)
                        except json.JSONDecodeError:
                            # Ignore startup text such as SMART_ARMOR_READY,
                            # PONG, LED_ON, and other non-telemetry messages.
                            continue

                    if not isinstance(data, dict):
                        continue

                    # Check for SOS alert event in JSON telemetry.
                    if data.get("emergency") or data.get("emergency_alert") or data.get("type") == "sos_event":
                        on_sos_event_detected(data)

                    with lock:
                        # Merge update while preserving fields not sent by this firmware.
                        current_data = dict(state["data"] or {})
                        current_data.update(data)
                        state.update(
                            connected=True,
                            last_update=time.time(),
                            data=current_data,
                            error=None
                        )
        except (serial.SerialException, OSError) as exc:
            with serial_lock:
                serial_obj = None
            with lock:
                state.update(connected=False, error=str(exc))
            time.sleep(3)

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
