import threading
import time
import uuid

import av
import cv2
import streamlit as st
from streamlit_webrtc import VideoProcessorBase

from assets.model.gesture_recognizer import GestureRecognitionProcessor
from assets.model.landmarker import HandLandmarkerProcessor


@st.cache_resource
def warmup_balloon_models():
    """Load MediaPipe / LiteRT models once and reuse across sessions."""
    landmarker = HandLandmarkerProcessor()
    classifier = GestureRecognitionProcessor()
    return landmarker, classifier


class BalloonPumpVideoProcessor(VideoProcessorBase):
    """
    Balloon Pump game for Hand Flexion & Extension:
    - Open -> Closed -> Open = 1 rep (+10 pts, balloon radius +30)
    - Reaching radius >= 150 pops the balloon (+50 bonus pts) and cycles color
    """

    BALLOON_COLORS = [
        (56, 189, 248),  # Sky Blue (BGR)
        (244, 114, 182), # Pink
        (74, 222, 128),  # Green
        (250, 204, 21),  # Yellow
        (167, 139, 250), # Purple
    ]
    MIN_RADIUS = 30
    MAX_RADIUS = 150
    RADIUS_STEP = 30  # 4 full reps to pop

    def __init__(self, duration: int = 60):
        self.duration = duration
        self.landmarker, self.classifier = warmup_balloon_models()

        self._lock = threading.Lock()
        self._frame_lock = threading.Lock()
        self._latest_frame = None
        self._latest_landmarks = None
        self._stop_event = threading.Event()

        self.reset_game()

        self._worker = threading.Thread(target=self._inference_worker, daemon=True)
        self._worker.start()

    def reset_game(self):
        with self._lock:
            self.session_id = str(uuid.uuid4())
            self.start_time = None
            self.score = 0
            self.reps = 0
            self.popped_count = 0
            self.finished = False

            self.radius = self.MIN_RADIUS
            self.color_idx = 0
            self.rep_stage = "NEED_OPEN"  # 'NEED_OPEN' -> 'NEED_CLOSED' -> 'NEED_OPEN_FINISH'
            self.pop_flash_until = 0.0
            self.current_gesture = "Waiting..."
            self.debug_info = ""

    def _inference_worker(self):
        """Runs MediaPipe landmarking + gesture classification asynchronously."""
        while not self._stop_event.is_set():
            with self._frame_lock:
                frame = self._latest_frame
                self._latest_frame = None

            if frame is None:
                time.sleep(0.015)
                continue

            try:
                # Pass full un-squished frame so hand proportions & size stay accurate
                _, result = self.landmarker.process_frame(frame=frame)
                hand_lms = getattr(result, "hand_landmarks", None)
                lms = hand_lms[0] if hand_lms and len(hand_lms) > 0 else None

                gesture_name = "No hand"
                dbg = ""

                if lms is not None:
                    pred = self.classifier.predict(lms)
                    # Handle either (gesture, score) tuple or plain string return
                    if isinstance(pred, tuple):
                        gesture_name = str(pred[0]) if pred[0] is not None else "Uncertain"
                    else:
                        gesture_name = str(pred) if pred is not None else "Uncertain"

                now = time.time()
                with self._lock:
                    self._latest_landmarks = lms
                    if self.start_time is None:
                        self.start_time = now

                    if now - self.start_time >= self.duration:
                        self.finished = True

                    self.current_gesture = gesture_name
                    self.debug_info = dbg

                    if not self.finished and lms is not None:
                        g_lower = gesture_name.lower()
                        is_open = "open" in g_lower or "spread" in g_lower or "ext" in g_lower
                        is_closed = "close" in g_lower or "fist" in g_lower or "flex" in g_lower

                        if self.rep_stage == "NEED_OPEN" and is_open:
                            self.rep_stage = "NEED_CLOSED"
                        elif self.rep_stage == "NEED_CLOSED" and is_closed:
                            self.rep_stage = "NEED_OPEN_FINISH"
                        elif self.rep_stage == "NEED_OPEN_FINISH" and is_open:
                            self.reps += 1
                            self.score += 10
                            self.radius += self.RADIUS_STEP
                            self.rep_stage = "NEED_CLOSED"

                            if self.radius >= self.MAX_RADIUS:
                                self.score += 50
                                self.popped_count += 1
                                self.radius = self.MIN_RADIUS
                                self.color_idx = (self.color_idx + 1) % len(self.BALLOON_COLORS)
                                self.pop_flash_until = now + 0.75

                time.sleep(0.03)
            except Exception as exc:
                with self._lock:
                    self.debug_info = f"ERR: {type(exc).__name__}: {exc}"
                time.sleep(0.05)

    def _draw_hud(self, img):
        h, w = img.shape[:2]
        now = time.time()

        with self._lock:
            score = self.score
            reps = self.reps
            popped = self.popped_count
            finished = self.finished
            rep_stage = self.rep_stage
            radius = self.radius
            color_idx = self.color_idx
            pop_flash_until = self.pop_flash_until
            gesture = self.current_gesture
            lms = self._latest_landmarks
            dbg = self.debug_info

        # Draw detected hand landmark dots so you can visually verify tracking
        if lms is not None:
            for lm in lms:
                cx, cy = int(lm.x * w), int(lm.y * h)
                cv2.circle(img, (cx, cy), 5, (74, 222, 128), -1)

        # Top translucent header
        overlay = img.copy()
        cv2.rectangle(overlay, (0, 0), (w, 85), (15, 23, 42), -1)
        cv2.addWeighted(overlay, 0.78, img, 0.22, 0, img)

        cv2.putText(
            img,
            f"SCORE: {score}  |  REPS: {reps}  |  BALLOONS POPPED: {popped}",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            (248, 250, 252),
            2,
        )

        if self.finished:
            prompt = f"TIME'S UP! Final Score: {score}"
            col = (74, 222, 128)
        elif rep_stage == "NEED_CLOSED":
            prompt = f"Squeeze into a FULL FIST to pump! [{gesture}]"
            col = (250, 204, 21)
        else:
            prompt = f"OPEN your palm wide to inflate! [{gesture}]"
            col = (56, 189, 248)

        cv2.putText(img, prompt, (20, 68), cv2.FONT_HERSHEY_SIMPLEX, 0.65, col, 2)

        if dbg:
            cv2.putText(img, dbg[:70], (20, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)

        # Draw Balloon on the right side of the frame
        bx, by = int(w * 0.78), int(h * 0.52)
        b_color = self.BALLOON_COLORS[color_idx]

        if now < pop_flash_until:
            cv2.putText(
                img,
                "POP! +50 BONUS!",
                (bx - 120, by),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (74, 222, 128),
                3,
            )
        else:
            cv2.line(img, (bx, by + radius), (bx, by + radius + 70), (203, 213, 225), 2)
            balloon_overlay = img.copy()
            cv2.circle(balloon_overlay, (bx, by), radius, b_color, -1)
            cv2.addWeighted(balloon_overlay, 0.72, img, 0.28, 0, img)
            cv2.circle(img, (bx, by), radius, (255, 255, 255), 3)

    def recv(self, frame: av.VideoFrame) -> av.VideoFrame:
        img = frame.to_ndarray(format="bgr24")
        img = cv2.flip(img, 1)

        with self._frame_lock:
            self._latest_frame = img.copy()

        self._draw_hud(img)
        return av.VideoFrame.from_ndarray(img, format="bgr24")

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
                "popped": self.popped_count,
                "finished": self.finished,
            }

    def __del__(self):
        self._stop_event.set()