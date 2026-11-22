# J.A.R.V.I.S. additive upgrade pack

This pack adds new auto-discovered actions under `actions/`; it does not alter the existing GUI or remove existing files.

## Added local actions
- `safe_file_operations`: search files, create folders, copy, and move/rename with confirmation. Refuses overwrites and exposes no delete operation.
- `local_calendar_events`: local event list/add stored under `data/upgrade_suite/calendar.json`; not a Google Calendar connection.
- `set_serious_mode`: saves a reversible serious-mode state; it intentionally does not change the existing GUI theme.
- `authorized_integration_helper`: opens WhatsApp/email draft workflows for manual review; it never sends messages. Reports configuration requirements for other account integrations.
- `read_local_esp32_telemetry`: reads the local bridge (`127.0.0.1:8765`) or ESP32 AP (`192.168.4.1`) JSON endpoint.

Existing actions already cover many desktop/browser/file/reminder/ESP32 capabilities. This additive pack does **not** claim full implementation of all requested integrations. Google Calendar sync, WhatsApp message reading/sending, Instagram access, call answering, encrypted mobile client, live sports data provider, full video understanding, and dynamic GUI status/theme need service credentials, platform-specific integrations, or additional UI/backend work and remain unconfigured. Review the user's feature prompt before enabling any such integration.

No new dependencies or API keys are required for these local actions. Restart JARVIS after extracting the ZIP so its action discovery runs again.
