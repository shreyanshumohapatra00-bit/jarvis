"""Additive, non-executing task breakdown action for multi-step requests."""
from __future__ import annotations
import re

_SPLIT = re.compile(r"\s*(?:,\s*(?:then\s+)?|\bthen\b|\band\s+then\b|\bafter that\b)\s*", re.I)


def plan_task(parameters: dict) -> str:
    objective = str((parameters or {}).get("objective", "")).strip()
    if not objective:
        return "Please provide the objective you want broken into steps."
    parts = [p.strip(" .") for p in _SPLIT.split(objective) if p.strip(" .")]
    if len(parts) < 2:
        parts = [objective]
    if len(parts) > 12:
        parts = parts[:12]
    lines = [f"Proposed plan for: {objective}"]
    lines.extend(f"{i}. {part}" for i, part in enumerate(parts, 1))
    lines.append("This is a plan only; no actions were executed. Confirm before any operation that sends, changes, downloads, or overwrites anything.")
    return "\n".join(lines)


TOOL = {
    "name": "plan_multi_step_task",
    "description": "Break a user's multi-step objective into an ordered proposed checklist. Planning only: do not execute the steps or claim they were completed.",
    "parameters": {"type": "OBJECT", "properties": {
        "objective": {"type": "STRING", "description": "The user's complete objective."}
    }, "required": ["objective"]},
    "handler": plan_task,
    "tier": "extra",
    "brief": "Create an ordered plan without executing it."
}
