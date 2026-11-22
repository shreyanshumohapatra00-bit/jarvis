"""
JARVIS Security and Permission System
Implements a strict, tiered permission architecture:
- LEVEL 1: SAFE (Automatic execution)
- LEVEL 2: CONFIRMATION REQUIRED (Requires explicit user confirmation)
- LEVEL 3: RESTRICTED (Critical actions - never auto-executed, cannot bypass UAC/security)
"""
from __future__ import annotations

import enum
from typing import Any, Callable, Dict, Optional, Tuple
from modules.activity_logger import log_activity


class PermissionLevel(enum.IntEnum):
    SAFE = 1
    CONFIRMATION_REQUIRED = 2
    RESTRICTED = 3


# Action to permission level mapping
_ACTION_PERMISSIONS: Dict[str, PermissionLevel] = {
    # LEVEL 1: SAFE
    "open_app": PermissionLevel.SAFE,
    "open_application": PermissionLevel.SAFE,
    "launch_application": PermissionLevel.SAFE,
    "switch_app": PermissionLevel.SAFE,
    "minimize_window": PermissionLevel.SAFE,
    "maximize_window": PermissionLevel.SAFE,
    "restore_window": PermissionLevel.SAFE,
    "list_windows": PermissionLevel.SAFE,
    "search_files": PermissionLevel.SAFE,
    "find_files": PermissionLevel.SAFE,
    "read_file": PermissionLevel.SAFE,
    "read_system_performance": PermissionLevel.SAFE,
    "get_system_status": PermissionLevel.SAFE,
    "take_screenshot": PermissionLevel.SAFE,
    "inspect_screen": PermissionLevel.SAFE,
    "ocr_screen": PermissionLevel.SAFE,
    "change_volume": PermissionLevel.SAFE,
    "set_volume": PermissionLevel.SAFE,
    "media_control": PermissionLevel.SAFE,
    "open_website": PermissionLevel.SAFE,
    "web_search": PermissionLevel.SAFE,
    "list_processes": PermissionLevel.SAFE,
    "open_workspace_tab": PermissionLevel.SAFE,
    "switch_workspace_tab": PermissionLevel.SAFE,
    "close_workspace_tab": PermissionLevel.SAFE,

    # LEVEL 2: CONFIRMATION REQUIRED
    "move_file": PermissionLevel.CONFIRMATION_REQUIRED,
    "rename_file": PermissionLevel.CONFIRMATION_REQUIRED,
    "copy_file": PermissionLevel.CONFIRMATION_REQUIRED,
    "organize_downloads": PermissionLevel.CONFIRMATION_REQUIRED,
    "organize_folder": PermissionLevel.CONFIRMATION_REQUIRED,
    "install_application": PermissionLevel.CONFIRMATION_REQUIRED,
    "change_system_setting": PermissionLevel.CONFIRMATION_REQUIRED,
    "send_email": PermissionLevel.CONFIRMATION_REQUIRED,
    "send_whatsapp_message": PermissionLevel.CONFIRMATION_REQUIRED,
    "upload_file": PermissionLevel.CONFIRMATION_REQUIRED,
    "run_script": PermissionLevel.CONFIRMATION_REQUIRED,
    "empty_folder": PermissionLevel.CONFIRMATION_REQUIRED,
    "restart_pc": PermissionLevel.CONFIRMATION_REQUIRED,
    "shutdown_pc": PermissionLevel.CONFIRMATION_REQUIRED,
    "toggle_network": PermissionLevel.CONFIRMATION_REQUIRED,
    "save_draft": PermissionLevel.SAFE,

    # LEVEL 3: RESTRICTED (Never automated)
    "delete_important_file": PermissionLevel.RESTRICTED,
    "delete_system_file": PermissionLevel.RESTRICTED,
    "format_disk": PermissionLevel.RESTRICTED,
    "change_security_settings": PermissionLevel.RESTRICTED,
    "disable_antivirus": PermissionLevel.RESTRICTED,
    "access_passwords": PermissionLevel.RESTRICTED,
    "access_credentials": PermissionLevel.RESTRICTED,
    "execute_admin_command": PermissionLevel.RESTRICTED,
    "bypass_uac": PermissionLevel.RESTRICTED,
}


class PermissionManager:
    _instance: Optional[PermissionManager] = None

    def __init__(self):
        self._interactive_confirm_handler: Optional[Callable[[str, str, Callable[[], str]], str]] = None
        self._setup_default_confirm_handler()

    @classmethod
    def get_instance(cls) -> PermissionManager:
        if cls._instance is None:
            cls._instance = PermissionManager()
        return cls._instance

    def _setup_default_confirm_handler(self) -> None:
        try:
            from core import confirm as core_confirm
            self._interactive_confirm_handler = core_confirm.request
        except Exception:
            self._interactive_confirm_handler = None

    def set_confirm_handler(self, handler: Callable[[str, str, Callable[[], str]], str]) -> None:
        self._interactive_confirm_handler = handler

    def evaluate_action(self, action_name: str, target: str = "") -> PermissionLevel:
        """Determines the permission level of a given action and its target."""
        act = action_name.lower().strip()
        
        # Check strict restricted patterns
        restricted_keywords = [
            "del", "rmdir", "format", "password", "credential", "regedit",
            "net user", "disable-defender", "uac", "firewall disable"
        ]
        target_lower = target.lower()
        if any(k in act or k in target_lower for k in restricted_keywords):
            if any(k in target_lower for k in ["windows", "system32", "program files"]):
                return PermissionLevel.RESTRICTED
            if any(k in act for k in ["delete_important", "format", "password", "credential"]):
                return PermissionLevel.RESTRICTED

        return _ACTION_PERMISSIONS.get(act, PermissionLevel.CONFIRMATION_REQUIRED)

    def execute_with_permission(
        self,
        action_name: str,
        target: str,
        fn: Callable[[], Any],
        description: str = "",
        auto_confirmed: bool = False,
    ) -> Tuple[bool, Any]:
        """
        Enforce security boundaries before calling fn.
        Returns (success: bool, result_or_instruction: Any).
        """
        level = self.evaluate_action(action_name, target)

        # LEVEL 3: RESTRICTED
        if level == PermissionLevel.RESTRICTED:
            msg = (
                f"RESTRICTED ACTION DENIED: '{action_name}' on '{target}' involves critical security "
                f"or protected system resources. JARVIS cannot execute this automatically."
            )
            log_activity(action_name, target, permission_level=int(level), status="blocked", error=msg)
            return False, msg

        # LEVEL 2: CONFIRMATION REQUIRED
        if level == PermissionLevel.CONFIRMATION_REQUIRED and not auto_confirmed:
            title = f"Permission Needed: {action_name.replace('_', ' ').title()}"
            detail = description or f"Allow JARVIS to perform '{action_name}' on '{target}'?"
            
            log_activity(
                action_name,
                target,
                permission_level=int(level),
                status="pending_confirmation",
                details={"title": title, "detail": detail},
            )

            if self._interactive_confirm_handler:
                resp = self._interactive_confirm_handler(
                    f"perm_{action_name}",
                    title,
                    detail,
                    lambda: str(fn()),
                )
                return True, resp
            else:
                return False, f"User confirmation required for {action_name} on {target}. No approval gate active."

        # LEVEL 1: SAFE (or Level 2 explicitly pre-confirmed by user)
        try:
            result = fn()
            log_activity(
                action_name,
                target,
                permission_level=int(level),
                status="success",
                details={"result_summary": str(result)[:100]},
            )
            return True, result
        except Exception as e:
            err_msg = str(e)
            log_activity(
                action_name,
                target,
                permission_level=int(level),
                status="failed",
                error=err_msg,
            )
            return False, f"Failed executing {action_name}: {err_msg}"
