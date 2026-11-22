"""PROJECT SMART ARMOR — Stage 4 final live dashboard.
Reads sensor data from the local USB serial bridge endpoint.
"""
import tkinter as tk
import json
from urllib.request import urlopen
from urllib.error import URLError, HTTPError
from tkinter import messagebox
from datetime import datetime

BG = "#f3f6fa"
PANEL = "#ffffff"
NAV = "#172b4d"
BLUE = "#2463eb"
TEXT = "#172b4d"
MUTED = "#64748b"
BORDER = "#dbe4ef"
ORANGE = "#a85d00"
GREEN = "#16835b"
RED = "#c62843"

class SmartArmorDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("SMART ARMOR | FINAL STAGE 4")
        self.root.geometry("1080x700")
        self.root.minsize(850, 560)
        self.root.configure(bg=BG)
        self.lights = {"Helmet headlight": False, "Auxiliary light": False}
        self.sensor_data = None
        self.bridge_connected = False
        self.bridge_error = "Waiting for sensor bridge"
        self.current_page = "Home"
        self.nav_buttons = {}
        self._build_shell()
        self.show_page("Home")
        self._update_clock()
        self._poll_sensor_bridge()

    def _build_shell(self):
        header = tk.Frame(self.root, bg=PANEL, height=76, highlightbackground=BORDER, highlightthickness=1)
        header.pack(fill="x", padx=16, pady=(16, 10))
        header.pack_propagate(False)
        tk.Label(header, text="SMART ARMOR", font=("Segoe UI", 20, "bold"), fg=NAV, bg=PANEL).pack(side="left", padx=(20, 8))
        tk.Label(header, text="STAGE 4 • LIVE ARMOR MONITOR", font=("Segoe UI", 9, "bold"), fg=BLUE, bg=PANEL).pack(side="left", padx=8)
        self.clock = tk.Label(header, text="", font=("Segoe UI", 10), fg=MUTED, bg=PANEL)
        self.clock.pack(side="right", padx=20)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 8))
        self.sidebar = tk.Frame(body, bg=NAV, width=205)
        self.sidebar.pack(side="left", fill="y", padx=(0, 12))
        self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar, text="APPLICATIONS", font=("Segoe UI", 9, "bold"), fg="#b8c8e5", bg=NAV).pack(anchor="w", padx=16, pady=(18, 10))
        for icon, name in [("⌂", "Home"), ("♥", "Health"), ("☼", "Power Controls"), ("▣", "Camera"), ("⌖", "GPS Location"), ("◖", "Communication"), ("!", "SOS")]:
            button = tk.Button(self.sidebar, text=f"{icon}   {name}", anchor="w", font=("Segoe UI", 10, "bold"),
                               fg="#ffffff", bg=NAV, activebackground="#2d4772", activeforeground="#ffffff",
                               relief="flat", bd=0, padx=14, pady=12, cursor="hand2",
                               command=lambda p=name: self.show_page(p))
            button.pack(fill="x", padx=8, pady=2)
            self.nav_buttons[name] = button
        tk.Frame(self.sidebar, bg="#385078", height=1).pack(fill="x", padx=14, pady=(16, 12))
        self.connection_label = tk.Label(self.sidebar, text="●  BRIDGE WAITING", font=("Segoe UI", 10, "bold"), fg="#ffd27d", bg=NAV)
        self.connection_label.pack(anchor="w", padx=16)
        tk.Label(self.sidebar, text="Live sensor feed via local USB bridge.", font=("Segoe UI", 9), fg="#d1dcef", bg=NAV,
                 wraplength=165, justify="left").pack(anchor="w", padx=16, pady=(5, 0))

        self.content = tk.Frame(body, bg=BG)
        self.content.pack(side="left", fill="both", expand=True)
        self.footer = tk.Label(self.root, text="Live sensor monitor • Hardware controls are disabled unless a command channel is configured.",
                 font=("Segoe UI", 9), fg=MUTED, bg=BG)
        self.footer.pack(pady=(0, 8))

    def _clear(self):
        for widget in self.content.winfo_children():
            widget.destroy()

    def _heading(self, title, subtitle):
        tk.Label(self.content, text=title, font=("Segoe UI", 23, "bold"), fg=TEXT, bg=BG).pack(anchor="w", pady=(4, 2))
        tk.Label(self.content, text=subtitle, font=("Segoe UI", 10), fg=MUTED, bg=BG).pack(anchor="w", pady=(0, 14))

    def _card(self, parent, title=None):
        frame = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        if title:
            tk.Label(frame, text=title, font=("Segoe UI", 10, "bold"), fg=BLUE, bg=PANEL).pack(anchor="w", padx=14, pady=(12, 7))
        return frame

    def _button(self, parent, text, command, color=BLUE):
        return tk.Button(parent, text=text, command=command, font=("Segoe UI", 10, "bold"),
                         fg="white", bg=color, activebackground="#1749bd", activeforeground="white",
                         relief="flat", bd=0, padx=14, pady=9, cursor="hand2")

    def _notice(self, parent, text, color=ORANGE):
        f = tk.Frame(parent, bg="#fff7e8", highlightbackground="#f0d6a8", highlightthickness=1)
        f.pack(fill="x", pady=(0, 12))
        tk.Label(f, text=text, font=("Segoe UI", 10, "bold"), fg=color, bg="#fff7e8",
                 wraplength=700, justify="left").pack(anchor="w", padx=14, pady=11)

    def show_page(self, page):
        self.current_page = page
        self._clear()
        for name, button in self.nav_buttons.items():
            button.configure(bg="#2d4772" if name == page else NAV)
        pages = {
            "Home": self._home, "Health": self._health, "Power Controls": self._power,
            "Camera": self._camera, "GPS Location": self._gps,
            "Communication": self._communication, "SOS": self._sos
        }
        pages[page]()

    def _home(self):
        self._heading("Control Centre", "A simple dashboard for your SMART ARMOR project.")
        self._notice(self.content, "Live status: sensor readings come from the ESP32 bridge. Unavailable readings are shown as —.")
        apps = [
            ("♥", "Health", "Live pulse, temperature and humidity", "#d94b68"),
            ("☼", "Power Controls", "Headlamp status from ESP32", "#a85d00"),
            ("▣", "Camera", "Camera setup placeholder", BLUE),
            ("⌖", "GPS Location", "GPS fix and coordinates from ESP32", GREEN),
            ("◖", "Communication", "Existing JARVIS voice system (separate)", "#7255bb"),
            ("!", "SOS", "ESP32 emergency-button event status", RED),
        ]
        grid = tk.Frame(self.content, bg=BG)
        grid.pack(fill="both", expand=True)
        for i, (icon, title, desc, color) in enumerate(apps):
            row, col = divmod(i, 3)
            grid.grid_columnconfigure(col, weight=1)
            grid.grid_rowconfigure(row, weight=1)
            card = tk.Frame(grid, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, cursor="hand2")
            card.grid(row=row, column=col, sticky="nsew", padx=5, pady=5)
            tk.Label(card, text=icon, font=("Segoe UI Symbol", 25), fg=color, bg=PANEL).pack(anchor="w", padx=14, pady=(12, 2))
            tk.Label(card, text=title, font=("Segoe UI", 13, "bold"), fg=TEXT, bg=PANEL).pack(anchor="w", padx=14, pady=3)
            tk.Label(card, text=desc, font=("Segoe UI", 9), fg=MUTED, bg=PANEL, wraplength=180, justify="left").pack(anchor="w", padx=14, pady=(2, 12))
            card.bind("<Button-1>", lambda e, p=title: self.show_page(p))
            for child in card.winfo_children():
                child.bind("<Button-1>", lambda e, p=title: self.show_page(p))

    def _health(self):
        self._heading("Health Monitor", "Live values from the ESP32 bridge; missing sensor readings are shown as unavailable.")
        if not self.bridge_connected or not self.sensor_data:
            self._notice(self.content, f"BRIDGE OFFLINE / NO DATA: {self.bridge_error}. Start armor_serial_bridge.py and check its /api/sensors endpoint.")
            return
        data = self.sensor_data
        grid = tk.Frame(self.content, bg=BG)
        grid.pack(fill="x")
        values = [
            ("Heart rate", data.get("heart_rate_bpm"), "BPM", "#d94b68"),
            ("Temperature", data.get("temperature_c"), "°C", "#a85d00"),
            ("Humidity", data.get("humidity_percent"), "%", GREEN),
        ]
        for i, (name, value, unit, color) in enumerate(values):
            card = self._card(grid)
            card.grid(row=i//2, column=i%2, sticky="nsew", padx=5, pady=5)
            grid.grid_columnconfigure(i%2, weight=1)
            shown = "—" if value is None else str(value)
            tk.Label(card, text=name, font=("Segoe UI", 10, "bold"), fg=color, bg=PANEL).pack(anchor="w", padx=14, pady=(13, 7))
            tk.Label(card, text=shown, font=("Segoe UI", 28, "bold"), fg=TEXT, bg=PANEL).pack(anchor="w", padx=14)
            tk.Label(card, text=unit if value is not None else "No sensor reading", font=("Segoe UI", 9), fg=MUTED, bg=PANEL).pack(anchor="w", padx=14, pady=(0, 13))
        self._notice(self.content, "Read-only sensor feed. Values are not medical measurements; do not use for medical decisions.", color=ORANGE)

    def _power(self):
        self._heading("Power Controls", "Live headlamp status & hardware control via local ESP32 bridge.")
        data = self.sensor_data or {}
        hw_headlamp = bool(data.get("headlamp_state"))
        self.lights["Helmet headlight"] = hw_headlamp

        for name, on in self.lights.items():
            card = self._card(self.content, name)
            card.pack(fill="x", pady=5)
            tk.Label(card, text="State: " + ("ON" if on else "OFF"), font=("Segoe UI", 11, "bold"),
                     fg=GREEN if on else MUTED, bg=PANEL).pack(side="left", padx=14, pady=14)
            btn_txt = "Switch OFF" if on else "Switch ON"
            btn_cmd = lambda n=name: self._toggle_light(n)
            self._button(card, btn_txt, btn_cmd, color=RED if on else BLUE).pack(side="right", padx=12, pady=8)

    def _toggle_light(self, name):
        if name == "Helmet headlight":
            try:
                with urlopen("http://127.0.0.1:8765/api/headlamp?action=toggle", timeout=1.5) as r:
                    pass
            except Exception as e:
                print(f"[Dashboard] Headlamp toggle failed: {e}")
        self.lights[name] = not self.lights[name]
        self._power()

    def _camera(self):
        self._heading("Camera", "Camera preview and recording will be added in a later stage.")
        box = tk.Frame(self.content, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        box.pack(fill="both", expand=True)
        tk.Label(box, text="▣", font=("Segoe UI Symbol", 52), fg=BLUE, bg=PANEL).pack(pady=(65, 5))
        tk.Label(box, text="CAMERA NOT CONNECTED", font=("Segoe UI", 15, "bold"), fg=TEXT, bg=PANEL).pack()
        tk.Label(box, text="Placeholder only — no live video or recording is happening.", font=("Segoe UI", 10), fg=MUTED, bg=PANEL).pack(pady=8)
        note = self._card(self.content, "Next step")
        note.pack(fill="x", pady=10)
        tk.Label(note, text="Connect the iBall USB camera directly to the laptop. We can add live preview and recording later.",
                 font=("Segoe UI", 10), fg=TEXT, bg=PANEL, wraplength=700, justify="left").pack(anchor="w", padx=14, pady=(0, 12))

    def _gps(self):
        self._heading("GPS Location", "Live GPS values from the ESP32 bridge.")
        data = self.sensor_data or {}
        box = tk.Frame(self.content, bg=PANEL, height=245, highlightbackground=BORDER, highlightthickness=1)
        box.pack(fill="x")
        box.pack_propagate(False)
        tk.Label(box, text="⌖", font=("Segoe UI Symbol", 48), fg=GREEN, bg=PANEL).pack(pady=(20, 2))
        fix = bool(data.get("gps_fix"))
        tk.Label(box, text="GPS FIX" if fix else "GPS SEARCHING / NO FIX", font=("Segoe UI", 14, "bold"), fg=TEXT, bg=PANEL).pack()
        lat, lon = data.get("latitude"), data.get("longitude")
        coords = f"Latitude: {lat}   •   Longitude: {lon}" if fix else "Coordinates unavailable until GPS fix"
        tk.Label(box, text=coords, font=("Consolas", 10), fg=MUTED, bg=PANEL).pack(pady=8)
        if not self.bridge_connected:
            self._notice(self.content, f"Bridge unavailable: {self.bridge_error}")

    def _communication(self):
        self._heading("JARVIS Voice", "Your existing JARVIS voice recognition remains separate from this dashboard.")
        rows = [
            ("Voice recognition", "MANAGED BY JARVIS", "Use your existing JARVIS voice interface; this dashboard does not start or replace it.", GREEN),
            ("Bluetooth amplifier", "NOT PAIRED", "Pair it with the laptop. Your XY-P15W board label specifies 8–24 V DC; use a matching supply.", ORANGE),
        ]
        for title, status, detail, color in rows:
            card = self._card(self.content, title)
            card.pack(fill="x", pady=5)
            tk.Label(card, text=status, font=("Segoe UI", 10, "bold"), fg=color, bg=PANEL).pack(anchor="w", padx=14)
            tk.Label(card, text=detail, font=("Segoe UI", 10), fg=TEXT, bg=PANEL, wraplength=700, justify="left").pack(anchor="w", padx=14, pady=(4, 12))

    def _sos(self):
        self._heading("SOS Status", "Shows the emergency-button event reported by the ESP32.")
        box = tk.Frame(self.content, bg="#fff1f3", highlightbackground="#efb5bf", highlightthickness=1)
        box.pack(fill="x", pady=8)
        tk.Label(box, text="!", font=("Segoe UI", 40, "bold"), fg=RED, bg="#fff1f3").pack(pady=(18, 2))
        tk.Label(box, text="EMERGENCY BUTTON STATUS", font=("Segoe UI", 15, "bold"), fg=TEXT, bg="#fff1f3").pack()
        data = self.sensor_data or {}
        active = bool(data.get("emergency_alert"))
        tk.Label(box, text="BUTTON PRESSED" if active else "NO ACTIVE BUTTON EVENT", font=("Segoe UI", 12, "bold"), fg=RED if active else MUTED, bg="#fff1f3").pack(pady=8)
        tk.Label(box, text="This status does not notify contacts or emergency services.", font=("Segoe UI", 10), fg="#8f3344", bg="#fff1f3").pack(pady=8)

    def _poll_sensor_bridge(self):
        try:
            with urlopen("http://127.0.0.1:8765/api/sensors", timeout=1.5) as response:
                payload = json.loads(response.read().decode("utf-8"))
            self.bridge_connected = bool(payload.get("connected")) and payload.get("data") is not None
            self.sensor_data = payload.get("data")
            self.bridge_error = payload.get("error") or ("Waiting for sensor JSON" if self.sensor_data is None else "")
            self.connection_label.configure(
                text="●  SENSOR BRIDGE ONLINE" if self.bridge_connected else "●  BRIDGE NO DATA",
                fg="#78e0b0" if self.bridge_connected else "#ffd27d")
        except (URLError, HTTPError, TimeoutError, OSError, ValueError) as exc:
            self.bridge_connected = False
            self.sensor_data = None
            self.bridge_error = str(exc)
            self.connection_label.configure(text="●  BRIDGE OFFLINE", fg="#ffd27d")
        if self.current_page in ("Health", "GPS Location"):
            self.show_page(self.current_page)
        self.root.after(2000, self._poll_sensor_bridge)

    def _update_clock(self):
        self.clock.configure(text=datetime.now().strftime("%d %b %Y   %H:%M:%S"))
        self.root.after(1000, self._update_clock)

if __name__ == "__main__":
    root = tk.Tk()
    SmartArmorDashboard(root)
    root.mainloop()
