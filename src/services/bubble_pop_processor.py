import random
import threading
import time
import uuid

import av
import cv2
from streamlit_webrtc import VideoProcessorBase

from assets.model.landmarker import HandLandmarkerProcessor
from assets.model.opposition_recognizer import OppositionGestureProcessor  # Adjust path if hand_oppsition.py is elsewhere


class BubblePopVideoProcessor(VideoProcessorBase):
    """
    Color-Coded Bubble Pop game using OppositionGestureProcessor:
      1. OPPOSE: Pinch thumb to the matching target finger label to pop the bubble (+10 pts).
      2. REPOSITION: Open thumb wide ('Untouched') to spawn the next bubble.
    """

    TARGETS = [
        {"label": "Thumb to Index Finger", "short": "INDEX", "tip": 8, "color": (250, 204, 21)},   # Yellow (BGR)
        {"label": "Thumb to Middle Finger", "short": "MIDDLE", "tip": 12, "color": (56, 189, 248)}, # Sky Blue
        {"label": "Thumb to Ring Finger", "short": "RING", "tip": 16, "color": (74, 222, 128)},   # Green
        {"label": "Thumb to Pinky Finger", "short": "PINKY", "tip": 20, "color": (244, 114, 182)}, # Pink
    ]

    def __init__(self, duration: int = 60, confidence_threshold: float = 0.75):
        self.duration = duration
        self.landmarker = HandLandmarkerProcessor()
        self.classifier = OppositionGestureProcessor(confidence_threshold=confidence_threshold)
        self._lock = threading.Lock()
        self.reset_game()

    def reset_game(self):
        with self._lock:
            self.session_id = str(uuid.uuid4())
            self.start_time = None
            self.score = 0
            self.reps = 0
            self.finished = False

            # State machine: 'OPPOSE' -> 'REPOSITION'
            self.state = "OPPOSE"
            self.current_target = random.choice(self.TARGETS)
            self.bubble_norm_xy = (random.uniform(0.25, 0.75), random.uniform(0.28, 0.55))
            self.pop_flash_until = 0.0
            self.last_pop_xy = None
            self.last_pop_color = (74, 222, 128)
            self.current_gesture = "Waiting..."

    def _spawn_next_bubble(self):
        choices = [t for t in self.TARGETS if t["label"] != self.current_target["label"]]
        self.current_target = random.choice(choices)
        self.bubble_norm_xy = (random.uniform(0.22, 0.78), random.uniform(0.28, 0.55))

    def _draw_hud(self, img, lms=None):
        h, w = img.shape[:2]
        now = time.time()

        # Top translucent HUD bar
        overlay = img.copy()
        cv2.rectangle(overlay, (0, 0), (w, 85), (15, 23, 42), -1)
        cv2.addWeighted(overlay, 0.78, img, 0.22, 0, img)

        cv2.putText(
            img,
            f"SCORE: {self.score}   |   BUBBLES POPPED: {self.reps}",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.82,
            (248, 250, 252),
            2,
        )

        if self.finished:
            status_msg = f"TIME'S UP! Final Score: {self.score}"
            status_col = (74, 222, 128)
        elif self.state == "REPOSITION":
            status_msg = "POPPED! Open thumb wide (Untouched) for next bubble"
            status_col = (74, 222, 128)
        else:
            status_msg = f"PINCH: {self.current_target['label']}  |  Detected: {self.current_gesture}"
            status_col = self.current_target["color"]

        cv2.putText(
            img,
            status_msg,
            (20, 68),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.66,
            status_col,
            2,
        )

        # Pop burst ring
        if now < self.pop_flash_until and self.last_pop_xy is not None:
            px = int(self.last_pop_xy[0] * w)
            py = int(self.last_pop_xy[1] * h)
            cv2.circle(img, (px, py), 65, self.last_pop_color, 3)
            cv2.putText(
                img,
                "+10 POP!",
                (px - 48, py + 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.85,
                (255, 255, 255),
                2,
            )

        # Draw active target bubble during OPPOSE phase
        if not self.finished and self.state == "OPPOSE":
            bx = int(self.bubble_norm_xy[0] * w)
            by = int(self.bubble_norm_xy[1] * h)
            col = self.current_target["color"]

            bubble_overlay = img.copy()
            cv2.circle(bubble_overlay, (bx, by), 52, col, -1)
            cv2.addWeighted(bubble_overlay, 0.55, img, 0.45, 0, img)
            cv2.circle(img, (bx, by), 52, (255, 255, 255), 3)

            label = self.current_target["short"]
            text_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
            cv2.putText(
                img,
                label,
                (bx - text_size[0] // 2, by + text_size[1] // 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
            )

            # Highlight target fingertip on hand
            if lms is not None:
                tip_lm = lms[self.current_target["tip"]]
                tx, ty = int(tip_lm.x * w), int(tip_lm.y * h)
                cv2.circle(img, (tx, ty), 16, col, 3)

    def recv(self, frame: av.VideoFrame) -> av.VideoFrame:
        img = frame.to_ndarray(format="bgr24")
        img = cv2.flip(img, 1)

        processed_bgr, result = self.landmarker.process_frame(frame=img)
        hand_lms = getattr(result, "hand_landmarks", None)
        lms = hand_lms[0] if hand_lms and len(hand_lms) > 0 else None

        now = time.time()

        with self._lock:
            if self.start_time is None:
                self.start_time = now

            if now - self.start_time >= self.duration:
                self.finished = True

            if not self.finished and lms is not None:
                gesture, _ = self.classifier.predict(lms)
                self.current_gesture = gesture or "Uncertain"

                if self.state == "OPPOSE":
                    if gesture == self.current_target["label"]:
                        self.score += 10
                        self.reps += 1
                        self.state = "REPOSITION"
                        self.last_pop_xy = self.bubble_norm_xy
                        self.last_pop_color = self.current_target["color"]
                        self.pop_flash_until = now + 0.55

                elif self.state == "REPOSITION":
                    if gesture == "Untouched":
                        self._spawn_next_bubble()
                        self.state = "OPPOSE"
            elif lms is None:
                self.current_gesture = "No hand"

        self._draw_hud(processed_bgr, lms)
        return av.VideoFrame.from_ndarray(processed_bgr, format="bgr24")

    def get_values(self) -> dict:
        with self._lock:
            now = time.time()
            elapsed = int(now - self.start_time) if self.start_time else 0
            remaining = max(0, self.duration - elapsed)
            return {
                "session_id": self.session_id,
                "remaining": remaining,
                "elapsed": min(self.duration, elapsed),
                "score": self.score,
                "reps": self.reps,
                "state": self.state,
                "target": self.current_target["label"],
                "finished": self.finished,
            }