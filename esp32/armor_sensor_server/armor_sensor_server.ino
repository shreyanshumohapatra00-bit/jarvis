/*
  JARVIS Smart Armor Telemetry & Physical Control Server
  Board: ESP32-WROOM-32

  Pin Assignments (Hardware Standardized):
    - Headlamp Relay / MOSFET: GPIO 26
    - Physical SOS Button:     GPIO 25 (Active-LOW with internal PULLUP & hardware debounce)
    - DHT11 / DHT22 Sensor:    GPIO 4
    - Pulse / Heartbeat:       GPIO 34 (ADC1 input)
    - Water Sensor:            GPIO 35 (ADC1 input)
    - NEO-6M GPS:              RX2 -> GPIO 16, TX2 -> GPIO 17

  Serial Baud: 115200 baud
  Commands accepted over Serial USB (newline-delimited JSON or text):
    {"cmd":"headlamp_on"}   or "HEADLAMP_ON"
    {"cmd":"headlamp_off"}  or "HEADLAMP_OFF"
    {"cmd":"headlamp_toggle"}
    {"cmd":"status"}
*/

#include <WiFi.h>
#include <WebServer.h>
#include <DHT.h>
#include <PulseSensorPlayground.h>
#include <TinyGPSPlus.h>

// ── Hardware Pin Definitions ──────────────────────────────────
#define HEADLAMP_PIN 26
#define SOS_BUTTON_PIN 25
#define DHT_PIN 4
#define DHT_TYPE DHT11          // Matches standard kit (DHT11/DHT22 compatible)
#define PULSE_PIN 34
#define WATER_PIN 35
#define GPS_RX_PIN 16
#define GPS_TX_PIN 17

#define WATER_THRESHOLD 1800
#define PULSE_THRESHOLD 550
#define SOS_DEBOUNCE_MS 250

const char* WIFI_SSID = "JARVIS-ARMOR";
const char* WIFI_PASSWORD = "armorjarvis32";

DHT dht(DHT_PIN, DHT_TYPE);
WebServer server(80);
PulseSensorPlayground pulseSensor;
TinyGPSPlus gps;
HardwareSerial GPSSerial(2);

// Telemetry state
float temperatureC = NAN;
float humidityPercent = NAN;
int heartRateBpm = 0;
int waterRaw = 0;
unsigned long lastDhtRead = 0;
unsigned long lastSerialBroadcast = 0;

// Headlamp & SOS State
bool headlampOn = false;
bool sosActive = false;
unsigned long lastSosTrigger = 0;
unsigned long sosEventId = 0;

String jsonNumber(float value, int decimals = 1) {
  if (isnan(value) || isinf(value)) return "null";
  return String(value, decimals);
}

void setHeadlamp(bool state) {
  headlampOn = state;
  digitalWrite(HEADLAMP_PIN, headlampOn ? HIGH : LOW);
}

void triggerPhysicalSOS() {
  sosEventId++;
  sosActive = true;
  setHeadlamp(true);  // RULE: SOS physically turns headlamp ON immediately

  // Broadcast immediate SOS alert event over Serial
  String sosJson = "{\"type\":\"sos_event\",\"event_id\":" + String(sosEventId) + 
                   ",\"timestamp\":" + String(millis()) + 
                   ",\"headlamp_state\":true,\"emergency\":true}";
  Serial.println(sosJson);
}

void checkSOSButton() {
  static int lastButtonState = HIGH;
  static unsigned long lastDebounceTime = 0;

  int reading = digitalRead(SOS_BUTTON_PIN);
  if (reading != lastButtonState) {
    lastDebounceTime = millis();
  }

  if ((millis() - lastDebounceTime) > SOS_DEBOUNCE_MS) {
    // Active LOW button pressed
    if (reading == LOW && (millis() - lastSosTrigger > 3000)) {
      lastSosTrigger = millis();
      triggerPhysicalSOS();
    }
  }
  lastButtonState = reading;
}

void readSensors() {
  if (millis() - lastDhtRead >= 2000) {
    lastDhtRead = millis();
    float t = dht.readTemperature();
    float h = dht.readHumidity();
    if (!isnan(t)) temperatureC = t;
    if (!isnan(h)) humidityPercent = h;
  }

  waterRaw = analogRead(WATER_PIN);
  if (pulseSensor.sawStartOfBeat()) {
    int bpm = pulseSensor.getBeatsPerMinute();
    if (bpm >= 35 && bpm <= 220) heartRateBpm = bpm;
  }

  while (GPSSerial.available()) gps.encode(GPSSerial.read());
}

String buildTelemetryJSON() {
  bool gpsFix = gps.location.isValid() && gps.location.age() < 5000;
  String body = "{";
  body += "\"temperature_c\":" + jsonNumber(temperatureC, 1) + ",";
  body += "\"humidity_percent\":" + jsonNumber(humidityPercent, 1) + ",";
  body += "\"heart_rate_bpm\":" + (heartRateBpm > 0 ? String(heartRateBpm) : String("null")) + ",";
  body += "\"latitude\":" + (gpsFix ? jsonNumber(gps.location.lat(), 6) : String("null")) + ",";
  body += "\"longitude\":" + (gpsFix ? jsonNumber(gps.location.lng(), 6) : String("null")) + ",";
  body += "\"gps_fix\":" + String(gpsFix ? "true" : "false") + ",";
  body += "\"water_detected\":" + String(waterRaw >= WATER_THRESHOLD ? "true" : "false") + ",";
  body += "\"water_raw\":" + String(waterRaw) + ",";
  body += "\"headlamp_state\":" + String(headlampOn ? "true" : "false") + ",";
  body += "\"emergency_alert\":" + String(sosActive ? "true" : "false") + ",";
  body += "\"sos_event_id\":" + String(sosEventId) + ",";
  body += "\"uptime_ms\":" + String(millis());
  body += "}";
  return body;
}

void handleSensors() {
  readSensors();
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.send(200, "application/json", buildTelemetryJSON());
}

void handleHeadlampAPI() {
  if (server.hasArg("state")) {
    String st = server.arg("state");
    if (st == "1" || st == "on" || st == "true") setHeadlamp(true);
    else if (st == "0" || st == "off" || st == "false") setHeadlamp(false);
    else if (st == "toggle") setHeadlamp(!headlampOn);
  }
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.send(200, "application/json", "{\"headlamp_state\":" + String(headlampOn ? "true" : "false") + "}");
}

void processSerialCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  if (cmd.indexOf("headlamp_on") >= 0 || cmd.indexOf("HEADLAMP_ON") >= 0) {
    setHeadlamp(true);
  } else if (cmd.indexOf("headlamp_off") >= 0 || cmd.indexOf("HEADLAMP_OFF") >= 0) {
    setHeadlamp(false);
  } else if (cmd.indexOf("headlamp_toggle") >= 0 || cmd.indexOf("TOGGLE") >= 0) {
    setHeadlamp(!headlampOn);
  } else if (cmd.indexOf("sos_clear") >= 0) {
    sosActive = false;
  }
  // Respond with updated telemetry line
  Serial.println(buildTelemetryJSON());
}

void setup() {
  Serial.begin(115200);
  pinMode(HEADLAMP_PIN, OUTPUT);
  digitalWrite(HEADLAMP_PIN, LOW);

  pinMode(SOS_BUTTON_PIN, INPUT_PULLUP);

  analogReadResolution(12);
  dht.begin();
  GPSSerial.begin(9600, SERIAL_8N1, GPS_RX_PIN, GPS_TX_PIN);

  pulseSensor.analogInput(PULSE_PIN);
  pulseSensor.setThreshold(PULSE_THRESHOLD);
  pulseSensor.blinkOnPulse(LED_BUILTIN);
  pulseSensor.begin();

  WiFi.mode(WIFI_AP);
  WiFi.softAP(WIFI_SSID, WIFI_PASSWORD);

  server.on("/api/sensors", HTTP_GET, handleSensors);
  server.on("/api/headlamp", HTTP_GET, handleHeadlampAPI);
  server.on("/", HTTP_GET, []() {
    server.send(200, "text/plain", "JARVIS-ARMOR Smart Armor Online.");
  });
  server.begin();
  Serial.println("{\"status\":\"ESP32_READY\",\"headlamp\":false,\"sos_ready\":true}");
}

void loop() {
  server.handleClient();
  readSensors();
  checkSOSButton();

  // Read serial commands from bridge
  if (Serial.available()) {
    String line = Serial.readStringUntil('\n');
    processSerialCommand(line);
  }

  // Periodic serial telemetry broadcast every 1 second
  if (millis() - lastSerialBroadcast >= 1000) {
    lastSerialBroadcast = millis();
    Serial.println(buildTelemetryJSON());
  }

  delay(5);
}
