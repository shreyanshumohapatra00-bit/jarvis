"""
JARVIS Jarvis. Hand Gesture & Cursor Controller
Integrates Jarvis  neural/contour hand gesture recognition and live cursor navigation:
- 👆 Pointer / Hand Movement -> High precision, smoothed Mouse Cursor Movement
- 🤏 Pinch (Thumb + Index tip) -> Instant Mouse Click (or Drag)
- ✋ Open Palm -> Play / Pause Music & Media
- 👉 Swipe Right -> Next Track / Next Slide
- 👈 Swipe Left -> Previous Track / Previous Slide
- 👍 Thumbs Up -> Volume Up (+6%)
- 👎 Thumbs Down -> Volume Down (-6%)
- ✌️ Peace Sign -> Instant Desktop Screenshot
"""
from __future__ import annotations

import ctypes
import importlib
import math
import os
from pathlib import Path
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import cv2
import numpy as np

try:
    import pyautogui
    pyautogui.FAILSAFE = False
    pyautogui.PAUSE = 0
except Exception:
    pyautogui = None

import gesture_utils
from modules.activity_logger import log_activity
from modules.windows_automation import WindowsAutomation


class GestureController:
    _instance: Optional[GestureController] = None

    def __init__(self):
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._tracker = gesture_utils.GestureTracker()
        self._last_gesture_name = "None"
        self._on_gesture_callback: Optional[Callable[[str, Optional[str]], None]] = None
        self._on_frame_callback: Optional[Callable[[list, dict, float], None]] = None
        self._cap: Optional[cv2.VideoCapture] = None

        # Cursor steering & smoothing settings (from Jarvis )
        self._mouse_control_enabled = True
        self._smoothed_cursor: Optional[Tuple[float, float]] = None
        self._smoothed_landmarks: Optional[List[Tuple[float, float, float]]] = None
        self._last_screen_pos: Optional[Tuple[int, int]] = None
        self._invert_cursor_x = True
        self._invert_cursor_y = False
        self._sensitivity = 2.2
        self._sensitivity_levels = {"Low": 1.6, "Medium": 2.2, "High": 3.0, "Ultra": 4.0}

        # MediaPipe support
        self._mp_hands = None
        self._use_tasks_api = False
        self._init_mediapipe()

    @classmethod
    def get_instance(cls) -> GestureController:
        if cls._instance is None:
            cls._instance = GestureController()
        return cls._instance

    def _init_mediapipe(self) -> None:
        """Attempt to initialize MediaPipe if available; otherwise falls back gracefully."""
        try:
            mp = importlib.import_module("mediapipe")
            solutions = getattr(mp, "solutions", None)
            if solutions is not None and hasattr(solutions, "hands"):
                self._mp_hands = solutions.hands.Hands(
                    static_image_mode=False,
                    max_num_hands=1,
                    min_detection_confidence=0.5,
                    min_tracking_confidence=0.5,
                )
                self._use_tasks_api = False
                return
        except Exception:
            pass

        try:
            vision = importlib.import_module("mediapipe.tasks.python.vision")
            model_path = Path("config/models/hand_landmarker.task")
            if model_path.exists():
                self._mp_hands = vision.HandLandmarker.create_from_model_path(str(model_path))
                self._use_tasks_api = True
        except Exception:
            self._mp_hands = None

    def set_callback(self, cb: Callable[[str, Optional[str]], None]) -> None:
        self._on_gesture_callback = cb

    def set_frame_callback(self, cb: Callable[[list, dict, float], None]) -> None:
        self._on_frame_callback = cb

    def is_running(self) -> bool:
        return self._running

    def set_mouse_control(self, enabled: bool) -> None:
        """Enable or disable moving the mouse cursor via hand movement."""
        self._mouse_control_enabled = bool(enabled)

    def is_mouse_control_enabled(self) -> bool:
        return self._mouse_control_enabled

    def set_sensitivity(self, level: str) -> None:
        """Set cursor sensitivity level: 'Low', 'Medium', 'High', 'Ultra'."""
        self._sensitivity = self._sensitivity_levels.get(level, 2.2)

    def set_invert_x(self, invert: bool) -> None:
        self._invert_cursor_x = bool(invert)

    def get_status(self) -> Dict[str, Any]:
        return {
            "running": self._running,
            "last_gesture": self._last_gesture_name,
            "mouse_control": self._mouse_control_enabled,
            "sensitivity": self._sensitivity,
            "invert_x": self._invert_cursor_x,
        }

    def start(self, camera_index: int = 0) -> bool:
        """Start the background hand gesture tracking loop."""
        if self._running:
            return True

        self._running = True
        self._thread = threading.Thread(
            target=self._run_loop,
            args=(camera_index,),
            daemon=True,
            name="HandGestureThread"
        )
        self._thread.start()
        print("[GestureController] ✋ Jarvis. Hand Gesture Tracking started.")
        return True

    def stop(self) -> None:
        """Stop hand gesture tracking."""
        self._running = False
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None
        self._smoothed_cursor = None
        self._last_screen_pos = None
        print("[GestureController] 🛑 Jarvis. Hand Gesture Tracking stopped.")

    # -------------------------------------------------------------------------
    # CURSOR NAVIGATION & SMOOTHING (from Jarvis )
    # -------------------------------------------------------------------------
    def _calibrate_and_smooth_cursor(self, cursor: Tuple[float, float]) -> Tuple[float, float]:
        raw_x = float(cursor[0])
        raw_y = float(cursor[1])

        if self._invert_cursor_x:
            raw_x = 1.0 - raw_x
        if self._invert_cursor_y:
            raw_y = 1.0 - raw_y

        s = float(self._sensitivity)

        # Expand central active range so comfortable hand movements easily reach 0.0 and 1.0 screen edges
        mapped_x = (raw_x - 0.5) * s + 0.5
        mapped_y = (raw_y - 0.5) * s + 0.5

        mapped_x = max(0.0, min(1.0, mapped_x))
        mapped_y = max(0.0, min(1.0, mapped_y))

        if self._smoothed_cursor is None:
            self._smoothed_cursor = (mapped_x, mapped_y)
        else:
            sx, sy = self._smoothed_cursor
            dist = math.hypot(mapped_x - sx, mapped_y - sy)
            # Dynamic smoothing: high responsiveness for quick movements
            a = max(0.60, min(0.95, 0.60 + dist * 2.5))
            self._smoothed_cursor = (sx + a * (mapped_x - sx), sy + a * (mapped_y - sy))

        return self._smoothed_cursor

    def _move_cursor(self, cursor: Tuple[float, float]) -> None:
        """Move the Windows mouse cursor to target normalized (0..1) screen coordinates."""
        if not self._mouse_control_enabled or pyautogui is None:
            return

        try:
            try:
                screen_w = int(ctypes.windll.user32.GetSystemMetrics(0))
                screen_h = int(ctypes.windll.user32.GetSystemMetrics(1))
            except Exception:
                screen_w, screen_h = pyautogui.size()

            if screen_w <= 0 or screen_h <= 0:
                screen_w, screen_h = pyautogui.size()

            nx = max(0.0, min(1.0, float(cursor[0])))
            ny = max(0.0, min(1.0, float(cursor[1])))

            target_x = int(round(nx * (screen_w - 1)))
            target_y = int(round(ny * (screen_h - 1)))

            target_x = max(0, min(screen_w - 1, target_x))
            target_y = max(0, min(screen_h - 1, target_y))

            dead_zone = 2
            if self._last_screen_pos is not None:
                last_x, last_y = self._last_screen_pos
                if abs(target_x - last_x) <= dead_zone and abs(target_y - last_y) <= dead_zone:
                    return

            self._last_screen_pos = (target_x, target_y)
            pyautogui.moveTo(target_x, target_y, _pause=False)
        except Exception:
            pass

    def _trigger_click(self) -> None:
        """Triggers a mouse click when pinch is detected."""
        if not self._mouse_control_enabled or pyautogui is None:
            return
        try:
            pyautogui.click(button="left")
            print("[GestureController] 🤏 PINCH CLICK TRIGGERED")
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # OPENCV FALLBACK LANDMARK EXTRACTION
    # -------------------------------------------------------------------------
    def _synthesize_landmarks_from_contour(
        self, contour, center_x: float, center_y: float, bbox, w: int, h: int
    ) -> List[Tuple[float, float, float]]:
        """
        Fast, robust OpenCV fallback: synthesize 21 landmarks from hand contour and convex hull
        so gesture_utils.estimate_gesture_state runs seamlessly even without MediaPipe.
        """
        bx, by, bw, bh = bbox
        norm_cx = center_x / w
        norm_cy = center_y / h

        top = tuple(contour[contour[:, :, 1].argmin()][0])

        hull = cv2.convexHull(contour, returnPoints=False)
        defects = None
        if len(hull) > 3:
            try:
                defects = cv2.convexityDefects(contour, hull)
            except Exception:
                defects = None

        num_fingers = 0
        if defects is not None:
            for i in range(defects.shape[0]):
                s, e, f, d = defects[i, 0]
                start = tuple(contour[s][0])
                end = tuple(contour[e][0])
                far = tuple(contour[f][0])

                a = math.hypot(end[0] - start[0], end[1] - start[1])
                b = math.hypot(far[0] - start[0], far[1] - start[1])
                c = math.hypot(end[0] - far[0], end[1] - far[1])
                angle = math.acos(max(-1.0, min(1.0, (b**2 + c**2 - a**2) / (2 * b * c + 1e-6))))

                if angle <= math.pi / 2.1 and d > 8000:
                    num_fingers += 1

        wrist = (norm_cx, min(1.0, (by + bh) / h), 0.0)
        norm_top = (top[0] / w, top[1] / h, 0.0)

        # Build 21 landmarks compatible with estimate_gesture_state
        lm = [(norm_cx, norm_cy, 0.0)] * 21
        lm[0] = wrist

        if num_fingers >= 4:
            # Open Hand / Palm
            lm[4] = (norm_cx - 0.15, norm_cy - 0.1, 0.0)
            lm[8] = (norm_cx - 0.08, norm_cy - 0.25, 0.0)
            lm[12] = (norm_cx, norm_cy - 0.28, 0.0)
            lm[16] = (norm_cx + 0.08, norm_cy - 0.25, 0.0)
            lm[20] = (norm_cx + 0.15, norm_cy - 0.20, 0.0)
            lm[6] = (norm_cx - 0.08, norm_cy - 0.12, 0.0)
            lm[10] = (norm_cx, norm_cy - 0.14, 0.0)
            lm[14] = (norm_cx + 0.08, norm_cy - 0.12, 0.0)
            lm[18] = (norm_cx + 0.15, norm_cy - 0.10, 0.0)
        elif num_fingers == 2:
            # Peace Sign ✌️
            lm[8] = (norm_cx - 0.05, norm_cy - 0.26, 0.0)
            lm[6] = (norm_cx - 0.05, norm_cy - 0.12, 0.0)
            lm[12] = (norm_cx + 0.05, norm_cy - 0.26, 0.0)
            lm[10] = (norm_cx + 0.05, norm_cy - 0.12, 0.0)
            lm[16] = (norm_cx + 0.06, norm_cy + 0.05, 0.0)
            lm[20] = (norm_cx + 0.12, norm_cy + 0.05, 0.0)
            lm[4] = (norm_cx - 0.08, norm_cy + 0.02, 0.0)
        elif num_fingers == 1:
            # Index Pointing 👆 -> Cursor
            lm[8] = norm_top
            lm[6] = (norm_top[0], norm_cy, 0.0)
            lm[5] = (norm_top[0], norm_cy + 0.05, 0.0)
            lm[12] = (norm_cx, norm_cy + 0.05, 0.0)
            lm[16] = (norm_cx + 0.05, norm_cy + 0.05, 0.0)
            lm[20] = (norm_cx + 0.1, norm_cy + 0.05, 0.0)
            lm[4] = (norm_cx - 0.08, norm_cy + 0.02, 0.0)
        else:
            # Closed or Single Tip (Thumbs Up / Down or Pointer)
            if norm_top[1] < norm_cy - 0.15:
                lm[8] = norm_top
                lm[6] = (norm_top[0], norm_cy, 0.0)
                lm[5] = (norm_top[0], norm_cy + 0.05, 0.0)
            else:
                lm[8] = (norm_cx, norm_cy + 0.05, 0.0)
                lm[6] = (norm_cx, norm_cy + 0.02, 0.0)
                lm[5] = (norm_cx, norm_cy, 0.0)

        return lm

    # -------------------------------------------------------------------------
    # MAIN TRACKING LOOP
    # -------------------------------------------------------------------------
    def _run_loop(self, camera_index: int) -> None:
        self._cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW if hasattr(cv2, "CAP_DSHOW") else cv2.CAP_ANY)
        if not self._cap.isOpened():
            print(f"[GestureController] ⚠️ Could not open camera {camera_index}.")
            self._running = False
            return

        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        while self._running:
            ret, frame = self._cap.read()
            if not ret or frame is None:
                time.sleep(0.05)
                continue

            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape
            landmarks: List[Tuple[float, float, float]] = []
            confidence = 0.0

            # 1. Attempt MediaPipe detection if configured
            if self._mp_hands is not None:
                try:
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    if self._use_tasks_api:
                        image_lib = importlib.import_module("mediapipe.tasks.python.vision.core.image")
                        mp_image = image_lib.Image(image_lib.ImageFormat.SRGB, np.ascontiguousarray(rgb))
                        results = self._mp_hands.detect(mp_image)
                        if getattr(results, "hand_landmarks", None):
                            for lm in results.hand_landmarks[0]:
                                landmarks.append((lm.x, lm.y, lm.z))
                            confidence = 1.0
                    else:
                        results = self._mp_hands.process(rgb)
                        if getattr(results, "multi_hand_landmarks", None):
                            for lm in results.multi_hand_landmarks[0].landmark:
                                landmarks.append((lm.x, lm.y, lm.z))
                            confidence = 1.0
                except Exception:
                    landmarks = []

            # 2. Robust OpenCV Skin/Motion Contour Fallback if MediaPipe had no detection
            if not landmarks:
                hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
                lower_skin = np.array([0, 30, 60], dtype=np.uint8)
                upper_skin = np.array([20, 150, 255], dtype=np.uint8)
                mask = cv2.inRange(hsv, lower_skin, upper_skin)

                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
                mask = cv2.dilate(mask, kernel, iterations=2)
                mask = cv2.GaussianBlur(mask, (5, 5), 100)

                contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
                if contours:
                    max_contour = max(contours, key=cv2.contourArea)
                    area = cv2.contourArea(max_contour)

                    if area > 4500:
                        bbox = cv2.boundingRect(max_contour)
                        m = cv2.moments(max_contour)
                        if m["m00"] != 0:
                            cx = m["m10"] / m["m00"]
                            cy = m["m01"] / m["m00"]
                        else:
                            cx, cy = float(bbox[0] + bbox[2] / 2), float(bbox[1] + bbox[3] / 2)

                        landmarks = self._synthesize_landmarks_from_contour(
                            max_contour, cx, cy, bbox, w, h
                        )
                        confidence = 0.85

            # 3. Gesture Classification and Mouse Movement
            if landmarks:
                state = gesture_utils.estimate_gesture_state(
                    landmarks=landmarks,
                    screen_size=(w, h),
                    prev_pinch=self._tracker.prev_pinch,
                    tracker=self._tracker,
                )

                self._tracker.prev_pinch = state.get("pinch", False)
                gesture_name = state.get("gesture_name", "None")
                action = state.get("action")
                self._last_gesture_name = gesture_name

                # High-level air action (media, volume, screenshot)
                if action:
                    self._dispatch_action(action, gesture_name)

                # Cursor Steering (Pointer / Hand movement moves mouse)
                cursor = state.get("cursor")
                if cursor:
                    norm = self._calibrate_and_smooth_cursor(cursor)
                    self._move_cursor(norm)

                # Pinch Triggered -> Mouse Click
                if state.get("pinch_triggered"):
                    self._trigger_click()

                if self._on_gesture_callback:
                    try:
                        self._on_gesture_callback(gesture_name, action)
                    except Exception:
                        pass

                if self._on_frame_callback:
                    try:
                        self._on_frame_callback(landmarks, state, confidence)
                    except Exception:
                        pass
            else:
                self._last_gesture_name = "None"
                if self._on_frame_callback:
                    try:
                        self._on_frame_callback([], {"gesture_name": "Searching..."}, 0.0)
                    except Exception:
                        pass

            time.sleep(0.033)  # ~30 FPS

        if self._cap is not None:
            self._cap.release()
            self._cap = None

    def _dispatch_action(self, action: str, gesture_name: str) -> None:
        """Executes the mapped Air Action."""
        win_auto = WindowsAutomation.get_instance()
        print(f"[GestureController] ⚡ ACTION TRIGGERED: {gesture_name} -> {action}")

        if action == "play_pause":
            win_auto.media_control("play_pause")
            log_activity("gesture_play_pause", target="media", permission_level=1)
        elif action == "swipe_right":
            win_auto.media_control("next")
            log_activity("gesture_swipe_right", target="next_track", permission_level=1)
        elif action == "swipe_left":
            win_auto.media_control("previous")
            log_activity("gesture_swipe_left", target="previous_track", permission_level=1)
        elif action == "volume_up":
            win_auto.change_volume_relative(6)
            log_activity("gesture_volume_up", target="+6%", permission_level=1)
        elif action == "volume_down":
            win_auto.change_volume_relative(-6)
            log_activity("gesture_volume_down", target="-6%", permission_level=1)
        elif action == "screenshot":
            win_auto.take_screenshot()
            log_activity("gesture_screenshot", target="desktop", permission_level=1)
