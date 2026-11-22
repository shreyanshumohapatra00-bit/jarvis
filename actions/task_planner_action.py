"""
JARVIS Action — Intelligent Task Planner
Executes complex composite workflows:
- 'open my editing workspace'
- 'find my latest cricket edit'
- 'prepare my morning briefing'
- 'close all unnecessary applications'
"""
from __future__ import annotations

from typing import Any, Dict
from modules.task_planner import TaskPlanner


def task_planner_handler(parameters: Dict[str, Any], player: Any = None) -> str:
    goal = str(parameters.get("goal", "")).strip()
    planner = TaskPlanner.get_instance()
    steps = planner.deconstruct_goal(goal)
    if not steps:
        return f"Understood the goal '{goal}'. Executing direct task handler."

    result = planner.execute_plan(steps)
    return result.get("summary", "Goal completed successfully, sir.")


TOOL = {
    "name": "intelligent_task_planner",
    "description": (
        "Deconstructs and executes complex multi-step workflows like 'open my editing workspace', "
        "'prepare my editing setup', 'find my latest cricket edit', 'prepare my morning briefing', "
        "or 'close all unnecessary applications'. Breaks tasks into verified steps and executes them."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "goal": {
                "type": "STRING",
                "description": "The complex user command or workflow goal.",
            },
        },
        "required": ["goal"],
    },
    "handler": task_planner_handler,
}
