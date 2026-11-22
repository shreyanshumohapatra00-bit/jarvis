from actions.upgrade_suite import armor_status, tool
TOOL=tool("read_local_esp32_telemetry", "Read sensor JSON from the local USB bridge or ESP32 access point.", {"url":{"type":"STRING","description":"Optional local telemetry endpoint"}}, [], armor_status)
