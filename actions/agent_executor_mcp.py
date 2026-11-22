"""
Autonomous Multi-Step Task Executor Action for J.A.R.V.I.S.
Integrates the planner, error handling, auto-healing, and task execution engine from Jarvis.
"""
from __future__ import annotations
import asyncio
from agent.task_queue import get_queue, TaskPriority

def agent_task(parameters: dict, player=None, speak=None) -> str:
    params = parameters or {}
    goal = params.get("goal", "")
    if not goal:
        return "Please specify a goal for the autonomous agent task, Sir."
    
    priority_map = {
        "low": TaskPriority.LOW,
        "normal": TaskPriority.NORMAL,
        "high": TaskPriority.HIGH
    }
    priority = priority_map.get(str(params.get("priority", "normal")).lower(), TaskPriority.NORMAL)
    
    queue = get_queue()
    task_id = queue.submit(
        goal=goal,
        priority=priority,
        speak=speak,
        player=player
    )
    return f"Autonomous task initiated (ID: {task_id}). Monitoring and executing plan steps in background, Sir."

TOOL = {
    "name": "agent_task",
    "description": (
        "Executes complex multi-step autonomous tasks requiring planning, error handling, and multiple tools. "
        "Examples: 'research quantum computing and create a comprehensive PDF report', 'find and organize my downloads'. "
        "Breaks goals into sub-steps, self-heals errors, and delivers status updates."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "goal": {"type": "STRING", "description": "Complete description of what to accomplish autonomously"},
            "priority": {"type": "STRING", "description": "low | normal | high (default: normal)"}
        },
        "required": ["goal"]
    },
    "handler": agent_task,
    "tier": "core",
    "brief": "Plan and execute complex multi-step tasks autonomously with error self-healing."
}
