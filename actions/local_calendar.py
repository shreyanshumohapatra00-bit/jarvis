from actions.upgrade_suite import local_calendar, tool
TOOL=tool("local_calendar_events", "List or save local JARVIS calendar events. Does not connect to external calendar accounts.", {"mode":{"type":"STRING","description":"list or add"},"title":{"type":"STRING"},"when":{"type":"STRING"}}, ["mode"], local_calendar)
