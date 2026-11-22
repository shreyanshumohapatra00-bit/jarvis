"""
JARVIS Master Integration Controller
Includes full module integration, Red-Reactor Serious Mode switching, and credentials environment configuration.
"""
import os

from modules.mouse_keyboard_automation import DesktopAutomation
from modules.whatsapp_automation import WhatsAppAutomation
from modules.esp32_interface import ESP32Controller
from modules.sequential_task_planner import SequentialTaskPlanner
from modules.serious_mode import SeriousModeManager
from modules.live_sports_tracker import LiveSportsTracker
from modules.advanced_file_manager import SafeFileManager
from modules.live_research_engine import LiveResearchEngine
from modules.email_intelligence import EmailIntelligence
from modules.calendar_manager import CalendarManager
from modules.browser_automation import BrowserAutomation

class JarvisMasterController:
    def __init__(self, gui_tint_callback=None):
        self.desktop = DesktopAutomation()
        self.whatsapp = WhatsAppAutomation()
        self.esp32 = ESP32Controller(sos_callback=self._handle_sos_alert)
        self.planner = SequentialTaskPlanner(logger_callback=print)
        self.serious_mode = SeriousModeManager(gui_tint_callback=gui_tint_callback)
        self.sports = LiveSportsTracker()
        self.file_manager = SafeFileManager()
        self.research = LiveResearchEngine()
        self.email = EmailIntelligence()
        self.calendar = CalendarManager()
        self.browser = BrowserAutomation()

    def _handle_sos_alert(self, message):
        print(f"[EMERGENCY ALERT]: {message}")

    def activate_serious_mode(self):
        """Triggers red theme shift for reactor/face elements."""
        return self.serious_mode.activate()

    def deactivate_serious_mode(self):
        """Restores normal cyan reactor/face visual elements."""
        return self.serious_mode.deactivate()

    def execute_sequence(self, tasks):
        self.planner.steps.clear()
        for desc, func in tasks:
            self.planner.add_step(desc, func)
        return self.planner.execute_all()

master_jarvis = JarvisMasterController()
