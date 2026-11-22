# J.A.R.V.I.S. ARMOR COMPLETE INTEGRATION SETUP GUIDE

Welcome to the upgraded **J.A.R.V.I.S. ARMOR** system. This release preserves 100% of your existing visual identity, GUI, holographic avatar, Gemini Live audio, plugins, and sensor architecture while providing real, official integrations.

---

## 1. QUICK START (WINDOWS)

Simply double-click **`Start Jarvis.bat`**.
The launcher will:
1. Verify Python 3.10+.
2. Verify all standard and integration dependencies.
3. Automatically launch the **ESP32 Armor Serial Bridge** on port 8765.
4. Launch the **Smart Armor Live Dashboard**.
5. Launch the **J.A.R.V.I.S. Mark LVI** main interface.

---

## 2. CONFIGURATION & CREDENTIALS

All secrets and credentials are kept in `.env` (copied from `.env.example`).
**Never commit `.env` or OAuth tokens to version control.**

```bash
# Copy template to .env if you haven't already
copy .env.example .env
```

---

## 3. OFFICIAL GMAIL & GOOGLE CALENDAR SETUP (Google Cloud OAuth 2.0)

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a project (e.g. `JARVIS-Assistant`).
3. Enable **Gmail API** and **Google Calendar API** in **APIs & Services > Library**.
4. Configure the **OAuth Consent Screen**:
   - User Type: **External**
   - Add test user email (your Gmail account).
   - Add scopes:
     - `https://www.googleapis.com/auth/gmail.readonly`
     - `https://www.googleapis.com/auth/gmail.send`
     - `https://www.googleapis.com/auth/gmail.compose`
     - `https://www.googleapis.com/auth/gmail.modify`
     - `https://www.googleapis.com/auth/calendar.events`
     - `https://www.googleapis.com/auth/calendar.readonly`
5. Go to **APIs & Services > Credentials**:
   - Click **Create Credentials > OAuth client ID**.
   - Application type: **Desktop App**.
   - Click **Download JSON** and save it as **`config/credentials.json`**.
6. On your first Gmail or Calendar command (e.g. *"Jarvis, check my Gmail"*), a browser tab will automatically open asking you to sign in and grant permission.
7. Authorized tokens are cached in `config/token.json`.

### Voice Commands:
- *"Jarvis, check my Gmail."*
- *"Read my latest email."*
- *"Summarize my unread emails."*
- *"Find the email from my teacher."*
- *"Draft a reply to [recipient]."*
- *"Send this email."* → Prompts on-screen confirmation before sending.
- *"What's my schedule for today?"*
- *"List upcoming calendar events."*
- *"Create a calendar event for tomorrow at 4 PM."*

---

## 4. REAL PHONE CALLING (Twilio Telephony)

1. Sign up at [Twilio](https://www.twilio.com/).
2. Obtain a Twilio phone number with Voice capability.
3. Note your **Account SID** and **Auth Token** from your Twilio Console.
4. Add them to `.env`:
   ```env
   TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   TWILIO_AUTH_TOKEN=your_auth_token
   TWILIO_FROM_NUMBER=+1234567890
   AUTHORIZED_PHONE_NUMBER=+91xxxxxxxxxx
   ```
5. Voice command: *"Jarvis, call my phone and remind me to pack my armor."*
6. Prompts for on-screen user confirmation before placing the call.

---

## 5. OFFICIAL WHATSAPP INTEGRATION (WhatsApp Business Cloud API)

1. Register at [Meta for Developers](https://developers.facebook.com/).
2. Create an app with the **WhatsApp** product.
3. In the WhatsApp API Setup panel:
   - Copy the **Temporary Access Token** (or create a permanent System User Token).
   - Copy the **Phone Number ID**.
4. Add them to `.env`:
   ```env
   WHATSAPP_CLOUD_ACCESS_TOKEN=EAAG...
   WHATSAPP_PHONE_NUMBER_ID=10xxxxxxxxxx
   WHATSAPP_RECIPIENT_PHONE=919876543210
   ```
5. Voice command: *"Jarvis, send a WhatsApp alert to my phone."*
6. Proactive templates and emergency alerts are sent through this official endpoint.

---

## 6. ADVANCED PERSISTENT REMINDER SYSTEM

- Stored in SQLite database (`data/reminders.db`).
- Survives application restarts.
- Supports recurrence: `none`, `daily`, `weekly`, `monthly`.
- Desktop notifications and JARVIS spoken voice announcements.
- Voice commands:
  - *"Jarvis, remind me tomorrow at 6 PM to practise cricket."*
  - *"List my pending reminders."*
  - *"Snooze reminder 1 by 15 minutes."*
  - *"Cancel reminder 2."*

---

## 7. ESP32 SMART ARMOR HARDWARE

### Hardware Configuration:
- **Board:** ESP32-WROOM-32
- **Headlamp Relay / Transistor:** GPIO 26
- **Physical SOS Button:** GPIO 25 (Active-LOW with internal pull-up and hardware debouncing)
- **DHT11 / DHT22 Sensor:** GPIO 4
- **Pulse / Heartbeat Sensor:** GPIO 34 (ADC)
- **Water Sensor:** GPIO 35 (ADC)
- **NEO-6M GPS:** RX GPIO 16, TX GPIO 17
- **Baud Rate:** 115200

### Flashing Firmware:
1. Open Arduino IDE.
2. Open `esp32/armor_sensor_server/armor_sensor_server.ino`.
3. Select board: **ESP32 Dev Module**.
4. Install libraries: `Adafruit DHT`, `PulseSensor Playground`, `TinyGPSPlus`.
5. Upload to ESP32.

### Headlamp Voice Control:
- *"Hey Jarvis, turn on my headlamp."*
- *"Turn off my headlamp."*
- *"Toggle my headlamp."*
- *"Is my headlamp on?"*

### Physical SOS Button Functionality:
- Works **completely independently of voice recognition, microphone, or dashboard refreshes**.
- Hardware debounced with 250ms threshold.
- Automatically and immediately switches ON the headlamp on GPIO 26.
- Sends emergency event over serial to the bridge.
- Triggers automatic JARVIS voice emergency announcement.
- Dispatches emergency WhatsApp alert and emergency phone call if configured in `.env`.
