from actions.upgrade_suite import serious_mode, tool
TOOL=tool("set_serious_mode", "Set a reversible serious-mode state without changing the existing GUI theme.", {"enabled":{"type":"STRING","description":"yes/on to enable, no/off to disable"}}, ["enabled"], serious_mode)
