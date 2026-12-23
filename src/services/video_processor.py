import threading
import time
import cv2
from streamlit_webrtc import VideoProcessorBase
from assets.model.gesture_recognizer import GestureRecognitionProcessor
from assets.model.landmarker import HandLandmarkerProcessor
from assets.model.rom_calculator import ROMCalculator


class FlexionVideoProcessor(VideoProcessorBase):
    def __init__(self):
        self.landmarker = HandLandmarkerProcessor()
        self.gesture_recognizer = GestureRecognitionProcessor()
        self.rom_calculator = ROMCalculator()
        self._lock = threading.Lock()

        # State tracking for rehab rep counting
        self.count = 0
        self.avg_rom = 0.00
        self.started = False
        self.hand_state = None  # "closed" or "open"

        # Timer settings
        self.timer_duration = 60  # default 60 seconds
        self.start_time = None
        self.remaining_time = self.timer_duration
        self.timer_stopped = False
        self.finished = False

    def get_values(self) -> dict:
        with self._lock:
            return {'count': self.count, 'rom': self.avg_rom}

    def get_rom_summary(self) -> dict:
        with self._lock:
            return self.rom_calculator.get_session_summary()

    def stop_timer(self):
        """Allow the user to stop the timer anytime."""
        with self._lock:
            if not self.finished:
                if self.start_time is not None:
                    elapsed = time.time() - self.start_time
                    self.remaining_time = max(0, self.timer_duration - elapsed)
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

            # Require user to start with a closed hand
            elif not self.started:
                if gesture_name == "Closed_Fist":
                    self.started = True
                    self.hand_state = "closed"
                    self.start_time = time.time()
                    display_text = f"Started! {gesture_name} ({confidence:.2f})"
                else:
                    display_text = "Please start with a closed fist"

            else:
                # Feed current frame's landmarks into ROMCalculator
                if landmark_result and landmark_result.hand_landmarks:
                    self.rom_calculator.update(landmark_result.hand_landmarks[0])

                # Update countdown timer
                elapsed = time.time() - self.start_time
                self.remaining_time = max(0, self.timer_duration - elapsed)

                if self.remaining_time <= 0:
                    self.finished = True
                    display_text = f"Time's up! | Final Reps: {self.count}"
                else:
                    # Count a rep when moving from Closed_Fist -> Open_Palm
                    if gesture_name == "Open_Palm" and self.hand_state == "closed":
                        self.hand_state = "open"
                        self.count += 1
                    elif gesture_name == "Closed_Fist" and self.hand_state == "open":
                        self.hand_state = "closed"

                    if gesture_name:
                        display_text = f"{gesture_name} ({confidence:.2f})"
                    else:
                        display_text = "Gesture: Not Recognized"

            current_remaining = int(self.remaining_time)
            rom_stats = self.rom_calculator.get_session_summary()
            avg_rom = sum(j["rom"] for j in rom_stats.values()) / len(rom_stats)
            self.avg_rom = avg_rom

        # Draw status / gesture text
        cv2.putText(
            annotated_frame,
            display_text,
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 0),
            2,
        )


        # Draw timer countdown
        cv2.putText(
            annotated_frame,
            f"Time Left: {current_remaining}s",
            (20, 160),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 165, 255),
            2,
        )

        return frame.from_ndarray(annotated_frame, format="bgr24")

    def __del__(self):
        if hasattr(self, "landmarker"):
            self.landmarker.close()
        if hasattr(self, "gesture_recognizer"):
            self.gesture_recognizer.close()