import threading
import time
import cv2
from streamlit_webrtc import VideoProcessorBase
from assets.model.gesture_recognizer import GestureRecognitionProcessor
from assets.model.landmarker import HandLandmarkerProcessor


class FlexionVideoProcessor(VideoProcessorBase):
    def __init__(self, timer_duration: int = 60):
        self.landmarker = HandLandmarkerProcessor()
        self.gesture_recognizer = GestureRecognitionProcessor()
        self._lock = threading.Lock()
        self.session_id = str(time.time())

        # State tracking for rehab rep counting
        self.count = 0
        self.started = False
        self.hand_state = None  # "closed" or "open"

        # Timer settings
        self.timer_duration = timer_duration
        self.start_time = None
        self.remaining_time = self.timer_duration
        self.elapsed_time = 0
        self.timer_stopped = False
        self.finished = False

    

    def get_values(self) -> dict:
        with self._lock:
            return {
                "session_id": self.session_id,
                "count": self.count,
                "remaining": max(0, int(self.remaining_time)),
                "elapsed": int(self.elapsed_time),
                "hand_state": self.hand_state or "Waiting",
                "started": self.started,
                "finished": self.finished,
                "timer_stopped": self.timer_stopped,
            }

    def stop_timer(self):
        """Allow the user to stop the timer anytime."""
        with self._lock:
            if not self.finished:
                if self.start_time is not None:
                    self.elapsed_time = time.time() - self.start_time
                    self.remaining_time = max(0, self.timer_duration - self.elapsed_time)
                self.timer_stopped = True
                self.finished = True

    def recv(self, frame):
        img = frame.to_ndarray(format="bgr24")

        # Detect hand landmarks and draw skeleton
        annotated_frame, landmark_result = self.landmarker.process_frame(img)

        # Recognize hand gesture
        gesture_name, confidence = self.gesture_recognizer.recognize_frame(img)

        with self._lock:
            # Finish counter
            if self.finished:
                status = "Stopped by user" if self.timer_stopped else "Time's up!"
                display_text = f"{status} | Final Reps: {self.count}"
                text_color = (0, 255, 0)

            # Require user to start with a closed hand
            elif not self.started:
                if gesture_name == "Closed_Fist":
                    self.started = True
                    self.hand_state = "closed"
                    self.start_time = time.time()
                    display_text = f"Started! {gesture_name} ({confidence:.2f})"
                    text_color = (0, 255, 0)
                else:
                    display_text = "Please start with a closed fist"
                    text_color = (0, 165, 255)

            else:
                # Update countdown timer
                self.elapsed_time = time.time() - self.start_time
                self.remaining_time = max(0, self.timer_duration - self.elapsed_time)

                if self.remaining_time <= 0:
                    self.finished = True
                    self.elapsed_time = self.timer_duration
                    display_text = f"Time's up! | Final Reps: {self.count}"
                    text_color = (0, 255, 0)
                else:
                    # Count a rep when moving from Closed_Fist -> Open_Palm
                    if gesture_name == "Open_Palm" and self.hand_state == "closed":
                        self.hand_state = "open"
                        self.count += 1
                    elif gesture_name == "Closed_Fist" and self.hand_state == "open":
                        self.hand_state = "closed"

                    if gesture_name:
                        display_text = f"{gesture_name} ({confidence:.2f})"
                        text_color = (0, 255, 0)
                    else:
                        display_text = "Gesture: Not Recognized"
                        text_color = (0, 0, 255)

            current_remaining = int(self.remaining_time)

        # Draw status / gesture text
        cv2.putText(
            annotated_frame,
            display_text,
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            text_color,
            2,
            cv2.LINE_AA,
        )

        # Draw timer countdown
        cv2.putText(
            annotated_frame,
            f"Time Left: {current_remaining}s",
            (20, 120),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 165, 255),
            2,
            cv2.LINE_AA,
        )

        return frame.from_ndarray(annotated_frame, format="bgr24")

    def __del__(self):
        if hasattr(self, "landmarker"):
            self.landmarker.close()
        if hasattr(self, "gesture_recognizer"):
            self.gesture_recognizer.close()