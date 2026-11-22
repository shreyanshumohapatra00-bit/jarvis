@ off
title J.A.R.V.I.S. ARMOR - Master System Launcher
cd /d "%~dp0"

 ==============================================================================
              J.A.R.V.I.S. ARMOR COMPLETE INTEGRATED SYSTEM
 ==============================================================================
.

:: 1. Verify Python Installation
python --version >nul 2>&1
if errorlevel 1 (
     [ERROR] Python is not installed or not in system PATH.
     Please install Python 3.10+ from https://www.python.org/downloads/
     Ensure "Add Python to PATH" is checked during installation.
    pause
    exit /b 1
)

:: 2. Check and Install Dependencies
 [1/4] Checking core and integration dependencies...
if exist requirements.txt (
    python -m pip install -r requirements.txt --quiet
)
if exist requirements-integrations.txt (
    python -m pip install -r requirements-integrations.txt --quiet
)

:: 3. Check for .env file
if not exist .env (
    if exist .env.example (
         [NOTICE] .env not detected. Creating default .env from .env.example...
        copy .env.example .env >nul
         [SETUP] Please configure your API credentials in .env for external services.
    )
)

:: 4. Start Serial Hardware Bridge (avoid duplicate processes)
.
 [2/4] Starting ESP32 Armor Serial Bridge...
tasklist /fi "imagename eq python.exe" /fo csv 2>nul | find /i "armor_serial_bridge.py" >nul
if errorlevel 1 (
    start "ESP32 ARMOR SERIAL BRIDGE" /min python armor_serial_bridge.py
           Bridge launched on port 8765.
) else (
           Bridge is already running.
)

:: 5. Smart Armor Integration (Combined directly into JARVIS UI)
.
 [3/4] Smart Armor Telemetry is integrated directly into the main JARVIS interface.

:: 6. Launch Main J.A.R.V.I.S. System
.
 [4/4] Starting J.A.R.V.I.S. Mark LVII AI System...
if exist main.py (
    python main.py
) else (
     [ERROR] main.py not found in working directory.
    pause
    exit /b 1
)

.
 J.A.R.V.I.S. session closed.
pause
exit /b 0
