# JARVIS additive upgrade bundle

This bundle preserves the supplied project files and adds two auto-discovered actions:

- `actions/app_inventory.py` — read-only Windows installed-app discovery/search.
- `actions/task_planner.py` — creates a proposed ordered checklist; it does not execute steps.

The existing `core.action_loader` automatically discovers `TOOL` declarations in `actions/*.py`, so these additions do not require edits to `main.py`, `ui.py`, configuration, or the GUI. Existing files were not intentionally edited, renamed, moved, or removed. The GUI is unchanged.

## Use

1. Extract this ZIP over a fresh copy of your existing JARVIS folder (keep your original backup).
2. Start JARVIS normally. The action loader should log/discover the two added actions.
3. Ask JARVIS to search installed applications, or to make a step-by-step plan for a multi-step task.

## Scope note

This is an additive first upgrade, not completion of every feature in the supplied 20-feature wishlist. Features requiring external credentials, platform integrations, GUI changes, or broad new dependencies are not enabled by this bundle. No API keys or environment settings were changed.
