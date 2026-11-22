"""
Module 13: Sequential Multi-Application Control & Task Planner
"""
import time

class TaskStep:
    def __init__(self, description, action_fn):
        self.description = description
        self.action_fn = action_fn
        self.status = "PENDING"

class SequentialTaskPlanner:
    def __init__(self, logger_callback=None):
        self.steps = []
        self.logger = logger_callback or print

    def add_step(self, description, action_fn):
        self.steps.append(TaskStep(description, action_fn))

    def execute_all(self):
        results = []
        for step in self.steps:
            self.logger(f"Executing: {step.description}")
            step.status = "RUNNING"
            try:
                res = step.action_fn()
                step.status = "COMPLETED"
                results.append((step.description, "SUCCESS", res))
            except Exception as e:
                step.status = "FAILED"
                results.append((step.description, "FAILED", str(e)))
                break
            time.sleep(0.2)
        return results
