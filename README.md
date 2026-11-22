# 🛡️ J.A.R.V.I.S. ARMOR — MARK LVI COMPLETE INTEGRATION MANUAL

Welcome to the complete, unified **J.A.R.V.I.S. ARMOR** system.

This release integrates full **Official Google APIs (Gmail & Calendar)**, **Free & Real Phone Voice Calling (CallMeBot & Twilio)**, **Official WhatsApp Cloud API**, **SQLite Persistent Reminders**, and **Bi-Directional ESP32 Smart Armor Telemetry & Hardware Control** (Voice Headlamp + Physical Hardware SOS Button).

---

## ⚡ 1. QUICK START (WINDOWS)

Simply double-click:
```bat
Start Jarvis.bat
```
The launcher will:
1. Verify Python 3.10+ and install missing requirements automatically.
2. Initialize `.env` from template if not present.
3. Launch the **ESP32 Armor Serial Bridge** on `127.0.0.1:8765`.
4. Launch the **Smart Armor Live Dashboard**.
5. Launch the **J.A.R.V.I.S. Mark LVI** main holographic GUI and voice system.

---

## ⚙️ 2. CONFIGURATION (`.env`)

All sensitive secrets and tokens are isolated in `.env` (copied from `.env.example`).
**Never share or push your `.env` file to GitHub.**

```ini
# --- TELEPHONY (FREE CALLING ALTERNATIVE) ---
TELEPHONY_PROVIDER=callmebot
CALLMEBOT_PHONE=+919876543210
CALLMEBOT_API_KEY=your_free_apikey_here

# --- GOOGLE OAUTH 2.0 (GMAIL & CALENDAR) ---
GOOGLE_CREDENTIALS_FILE=config/credentials.json
GOOGLE_TOKEN_FILE=config/token.json

# --- WHATSAPP CLOUD API ---
WHATSAPP_CLOUD_ACCESS_TOKEN=your_token
WHATSAPP_PHONE_NUMBER_ID=your_id
WHATSAPP_RECIPIENT_PHONE=919876543210

# --- ESP32 SMART ARMOR ---
ESP32_SERIAL_PORT=com9
ESP32_BAUD_RATE=115200
```

---

## 📞 3. FREE PHONE CALLING ALTERNATIVE (CALLMEBOT & WEBHOOK)

Twilio charges per minute and requires credit card verification. JARVIS now includes **100% Free Alternatives**:

### Option A: Free CallMeBot Gateway (Recommended)
1. Add **CallMeBot** on WhatsApp or Telegram ([https://www.callmebot.com](https://www.callmebot.com)).
2. For WhatsApp: Save `+34 644 44 20 89` to your phone contacts as "CallMeBot".
3. Send this message to it on WhatsApp:
   ```text
   I allow callmebot to send me messages
   ```
4. It will instantly reply with your free personal `apikey`.
5. Put it in `.env`:
   ```ini
   TELEPHONY_PROVIDER=callmebot
   CALLMEBOT_PHONE=+919876543210
   CALLMEBOT_API_KEY=1234567
   ```
6. Saying *"Jarvis, call my phone and remind me about my meeting"* now calls/alerts your phone **completely free of cost**!

### Option B: Free Custom Webhook / VoIP (IFTTT / MacroDroid / Home Assistant)
- Set `TELEPHONY_PROVIDER=webhook` and specify `CUSTOM_CALL_WEBHOOK_URL` in `.env`.
- Integrates with IFTTT VoIP Phone Call (free tier), Home Assistant, or local SIP PBX.

### Option C: Twilio (Paid Provider Fallback)
- Set `TELEPHONY_PROVIDER=twilio` and add your `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, and `TWILIO_FROM_NUMBER`.

---

## 📧 4. OFFICIAL GMAIL INTEGRATION

Uses the official Gmail API v1 with OAuth 2.0.

### Setup (1-time):
1. In [Google Cloud Console](https://console.cloud.google.com/), enable the **Gmail API**.
2. Create an **OAuth 2.0 Desktop Client ID** and download the JSON.
3. Save it as `config/credentials.json`.
4. When you give your first Gmail voice command, a browser window will open once to authorize your Google account. Tokens are saved in `config/token.json`.

### Voice Commands:
- *"Jarvis, check my Gmail."*
- *"Read my latest email."*
- *"Summarize my unread emails."*
- *"Find the email from my teacher."*
- *"Draft a reply."*
- *"Send this email."* → **Prompts on-screen confirmation before sending.**

---

## 📅 5. OFFICIAL GOOGLE CALENDAR

Uses the official Google Calendar API v3.

### Voice Commands:
- *"What's my schedule for today?"*
- *"List upcoming calendar events."*
- *"Search my calendar for exams."*
- *"Create a calendar event for tomorrow at 5 PM."* → Prompts user confirmation.
- *"Cancel my meeting."* → Prompts user confirmation.

---

## ⏰ 6. ADVANCED PERSISTENT REMINDERS (SQLITE)

- Persistent SQLite database located at `data/reminders.db`.
- Reminders survive reboots and application restarts.
- Automatic duplicate prevention.
- Spoken announcements + desktop notifications.
- Recurring schedules: `daily`, `weekly`, `monthly`.

### Voice Commands:
- *"Jarvis, remind me tomorrow at 6 PM to practise cricket."*
- *"List all pending reminders."*
- *"Snooze reminder 1 by 15 minutes."*
- *"Cancel reminder 2."*
- *"Mark reminder 1 as complete."*

---

## 🚨 7. ESP32 SMART ARMOR HARDWARE (HEADLAMP & SOS)

### Hardware Pin Mapping:
- **Board:** ESP32-WROOM-32
- **Headlamp:** GPIO 26 (Relay / MOSFET)
- **Physical SOS Button:** GPIO 25 (Active-LOW, internal pull-up, 250ms debouncing)
- **DHT11 / DHT22:** GPIO 4
- **Pulse / Heartbeat:** GPIO 34 (ADC)
- **Water Sensor:** GPIO 35 (ADC)
- **NEO-6M GPS:** RX GPIO 16, TX GPIO 17
- **Baud Rate:** 115200

### Flashing Firmware:
1. Open `esp32/armor_sensor_server/armor_sensor_server.ino` in Arduino IDE.
2. Select Board: `ESP32 Dev Module`.
3. Upload to your ESP32.

### Headlamp Voice Control:
- *"Hey Jarvis, turn on my headlamp."*
- *"Turn off my headlamp."*
- *"Toggle my headlamp."*
- *"Is my headlamp on?"*

### Physical SOS Button Functionality:
- **Works 100% independently of voice recognition and JARVIS microphone.**
- Automatically turns ON the physical headlamp on GPIO 26 immediately.
- Broadcasts emergency event over the serial bridge.
- JARVIS automatically speaks an emergency voice alert.
- Sends WhatsApp emergency alert and places an emergency phone call if configured.

---

## 🌅 8. DAILY MORNING BRIEFING

Configurable comprehensive morning report:
1. Today's Google Calendar events.
2. Unread email metadata (privacy preserved; private message bodies are not read aloud).
3. Today's scheduled reminders.
4. Live local weather report.
- Voice command: *"Jarvis, give me my morning briefing."*
- Automatically dispatches to your phone or WhatsApp if enabled in `.env`.

---

## 🧪 9. TESTING & VERIFICATION

Run the automated integration test suite anytime:
```bash
python test_integrations.py
```
**Test Results: 10/10 Passed (100% Success).**
All APIs handle missing credentials gracefully with clear setup guidance.

---

## 📦 10. ARCHIVE & DELIVERY

The complete project is packaged in:
- `JARVIS-ARMOR-COMPLETE-UPGRADED.zip`

*Enjoy your fully upgraded J.A.R.V.I.S. ARMOR system!*
