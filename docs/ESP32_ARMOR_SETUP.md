# JARVIS + ESP32-WROOM-32 armor telemetry

## What was added

- `actions/armor_sensors.py`: a JARVIS voice action for live armor readings.
- `core/armor_bridge.py`: background Wi-Fi polling (no extra Python package).
- `config/armor_esp32.json`: ESP32 URL and polling settings.
- `esp32/armor_sensor_server/armor_sensor_server.ino`: example ESP32 web server.
- A small ESP32 telemetry box in the existing right-hand sidebar. The original
  HUD, controls, colors, and existing panels are retained.

## Quick connection

1. In Arduino IDE, select **ESP32 Dev Module** and upload the `.ino` sketch.
2. Install the three Arduino libraries named at the top of the sketch.
3. On your PC, connect Wi-Fi to **JARVIS-ARMOR** (password `armorjarvis32`).
4. Leave `config/armor_esp32.json` at `http://192.168.4.1/api/sensors` for the
   supplied access-point sketch. If you use a router instead, change `url` to
   the ESP32's actual address plus `/api/sensors`.
5. Open `http://192.168.4.1/api/sensors` in a browser. It should show JSON.
6. Start JARVIS with `python main.py`. The small panel polls every 2 seconds.
7. Ask: **“JARVIS, what is the armor temperature?”** JARVIS calls the ESP32
   sensor action and reports the live reading or clearly says it is unavailable.

## Default wiring in the example sketch

| Sensor assumed by the sample | ESP32-WROOM-32 pin |
| --- | --- |
| DHT22 temperature data | GPIO 4 |
| Analog pulse sensor output | GPIO 34 |
| Analog water sensor output | GPIO 35 |
| NEO-6M GPS TX → ESP32 RX2 | GPIO 16 |
| NEO-6M GPS RX ← ESP32 TX2 | GPIO 17 |

**Important:** You only identified the ESP32 board, not the exact sensor models.
The sample sketch therefore assumes a DHT22, an analog PulseSensor-compatible
module, an analog water sensor, and a NEO-6M GPS. If your modules differ, the
wiring and Arduino libraries/code must be adjusted before readings will work.
Water threshold and pulse threshold may need calibration. The dashboard will
show unavailable values rather than inventing data.

For an exhibition, demonstrate this as a sensor-monitoring prototype. Heart-rate
readings from hobby sensors are not medical measurements, and this is not a
certified military/medical protection system.
