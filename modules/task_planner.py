"""
JARVIS Intelligent Task Planning Engine
Deconstructs complex natural language goals into sequential steps, checks permission levels,
dispatches to specialized modules, verifies outcome success, and reports comprehensive results.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from modules.permission_manager import PermissionManager, PermissionLevel
from modules.activity_logger import log_activity
from modules.application_manager import ApplicationManager
from modules.windows_automation import WindowsAutomation
from modules.pc_controller import PCController


@dataclass
class PlanStep:
    step_id: int
    tool: str
    action: str
    target: str
    params: Dict[str, Any] = field(default_factory=dict)
    permission_level: PermissionLevel = PermissionLevel.SAFE
    status: str = "pending"  # pending, executed, failed, skipped
    result: str = ""


class TaskPlanner:
    _instance: Optional[TaskPlanner] = None

    def __init__(self):
        self.perm_mgr = PermissionManager.get_instance()
        self.app_mgr = ApplicationManager.get_instance()
        self.win_auto = WindowsAutomation.get_instance()
        self.pc_ctrl = PCController.get_instance()

    @classmethod
    def get_instance(cls) -> TaskPlanner:
        if cls._instance is None:
            cls._instance = TaskPlanner()
        return cls._instance

    def deconstruct_goal(self, user_goal: str) -> List[PlanStep]:
        """
        Translates complex natural language commands into a verified sequence of PlanSteps.
        """
        g = user_goal.lower().strip()
        steps: List[PlanStep] = []

        # 1. Editing Workspace: "open my editing workspace", "prepare my editing setup"
        if any(k in g for k in ["editing workspace", "editing setup", "video editing"]):
            steps.append(PlanStep(
                step_id=1,
                tool="application_manager",
                action="launch",
                target="premiere",
                permission_level=PermissionLevel.SAFE
            ))
            steps.append(PlanStep(
                step_id=2,
                tool="application_manager",
                action="open_folder",
                target="Videos",
                permission_level=PermissionLevel.SAFE
            ))
            steps.append(PlanStep(
                step_id=3,
                tool="windows_automation",
                action="get_system_report",
                target="hardware",
                permission_level=PermissionLevel.SAFE
            ))

        # 2. Cricket Edit: "find my latest cricket edit"
        elif "cricket edit" in g or ("find" in g and "cricket" in g):
            steps.append(PlanStep(
                step_id=1,
                tool="pc_controller",
                action="find_latest_edit",
                target="cricket",
                permission_level=PermissionLevel.SAFE
            ))

        # 3. Organize Downloads: "organize my downloads folder"
        elif "organize" in g and "download" in g:
            steps.append(PlanStep(
                step_id=1,
                tool="pc_controller",
                action="organize_downloads",
                target="Downloads",
                permission_level=PermissionLevel.CONFIRMATION_REQUIRED
            ))

        # 4. System Performance: "how is my computer performing"
        elif any(k in g for k in ["computer performing", "system performance", "pc status", "hardware status"]):
            steps.append(PlanStep(
                step_id=1,
                tool="windows_automation",
                action="format_system_report",
                target="system",
                permission_level=PermissionLevel.SAFE
            ))

        # 5. Chrome & Aternos: "open Chrome and launch Aternos"
        elif "chrome" in g and "aternos" in g:
            steps.append(PlanStep(
                step_id=1,
                tool="application_manager",
                action="launch",
                target="https://aternos.org",
                permission_level=PermissionLevel.SAFE
            ))

        # 6. Morning Briefing: "prepare my morning briefing"
        elif any(k in g for k in ["morning briefing", "daily briefing", "prepare briefing"]):
            steps.append(PlanStep(
                step_id=1,
                tool="morning_briefing",
                action="execute_briefing",
                target="user",
                permission_level=PermissionLevel.SAFE
            ))

        # 7. Close Unnecessary Applications: "close all unnecessary applications"
        elif "close" in g and any(k in g for k in ["unnecessary", "background apps", "all apps"]):
            steps.append(PlanStep(
                step_id=1,
                tool="application_manager",
                action="close_unnecessary",
                target="background",
                permission_level=PermissionLevel.CONFIRMATION_REQUIRED
            ))

        # General single-app launch or search
        elif g.startswith("open ") or g.startswith("launch "):
            target_app = re.sub(r"^(open|launch)\s+", "", g).strip()
            steps.append(PlanStep(
                step_id=1,
                tool="application_manager",
                action="launch",
                target=target_app,
                permission_level=PermissionLevel.SAFE
            ))

        return steps

    create_plan = deconstruct_goal

    def execute_plan(self, steps: List[PlanStep], user_preconfirmed: bool = False) -> Dict[str, Any]:
        """
        Executes a plan step by step with verification and error recovery.
        """
        results: List[Dict[str, Any]] = []
        overall_success = True

        for step in steps:
            step_log = {"step_id": step.step_id, "action": step.action, "target": step.target}
            
            # Security verification
            level = self.perm_mgr.evaluate_action(step.action, step.target)
            if level == PermissionLevel.RESTRICTED:
                step.status = "blocked"
                step.result = "Restricted action blocked by security manager."
                results.append({"step_id": step.step_id, "status": "blocked", "message": step.result})
                overall_success = False
                break

            try:
                # Dispatch tool
                if step.tool == "application_manager":
                    if step.action == "launch":
                        ok, msg = self.app_mgr.launch(step.target)
                        step.status = "executed" if ok else "failed"
                        step.result = msg
                    elif step.action == "open_folder":
                        msg = self.app_mgr.open_path_in_explorer(str(Path.home() / step.target))
                        step.status = "executed"
                        step.result = msg
                    elif step.action == "close_unnecessary":
                        # Close high-resource background hogs politely
                        closed = []
                        for proc in ["steam.exe", "epicgameslauncher.exe", "discord.exe"]:
                            ok, _ = self.app_mgr.close(proc)
                            if ok:
                                closed.append(proc)
                        step.status = "executed"
                        step.result = f"Closed non-essential apps: {', '.join(closed) if closed else 'None found'}"

                elif step.tool == "windows_automation":
                    if step.action == "get_system_report" or step.action == "format_system_report":
                        msg = self.win_auto.format_system_report()
                        step.status = "executed"
                        step.result = msg

                elif step.tool == "pc_controller":
                    if step.action == "find_latest_edit":
                        match = self.pc_ctrl.find_latest_edit(step.target)
                        if match:
                            step.status = "executed"
                            step.result = f"Found latest edit: {match['name']} in {match['path']}"
                        else:
                            step.status = "executed"
                            step.result = f"No edits matching '{step.target}' were found."
                    elif step.action == "organize_downloads":
                        counts = self.pc_ctrl.organize_downloads()
                        step.status = "executed"
                        summary = ", ".join([f"{k}: {v}" for k, v in counts.items() if v > 0])
                        step.result = f"Organized Downloads ({summary or 'No files moved'})."

                elif step.tool == "morning_briefing":
                    try:
                        from modules.morning_briefing import MorningBriefingManager
                        mgr = MorningBriefingManager()
                        weather = mgr.get_weather_summary()
                        step.status = "executed"
                        step.result = f"Morning briefing ready: {weather}"
                    except Exception as e:
                        step.status = "failed"
                        step.result = f"Briefing generation error: {e}"

                step_log["status"] = step.status
                step_log["result"] = step.result
                results.append(step_log)

            except Exception as e:
                step.status = "failed"
                step.result = str(e)
                results.append({"step_id": step.step_id, "status": "failed", "error": str(e)})
                overall_success = False
                break

        return {
            "success": overall_success,
            "steps": results,
            "summary": "\n".join([f"Step {r.get('step_id')}: {r.get('result', r.get('error', ''))}" for r in results]),
        }
