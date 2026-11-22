@ off
title SMART ARMOR - Startup
cd /d "%~dp0"

REM Change this to your actual bridge script filename:
set "BRIDGE=armor_bridge.py"

REM Dashboard filename:
set "DASHBOARD=smart_armor_dashboard_stage4_final_live(1).py"

 Starting SMART ARMOR bridge...
start "SMART ARMOR Bridge" cmd /k "python "%BRIDGE%""

timeout /t 2 /nobreak >nul

 Starting SMART ARMOR dashboard...
start "SMART ARMOR Dashboard" cmd /k "python "%DASHBOARD%""

.
 Bridge and dashboard launched.
pause