import time
import cv2
from streamlit_webrtc import VideoProcessorBase
from assets.model.gesture_recognizer import GestureRecognitionProcessor
from assets.model.landmarker import HandLandmarkerProcessor

class FlexionVideoProcessor(VideoProcessorBase):
    def __init__(self):
        self.landmarker = HandLandmarkerProcessor()
        self.gesture_recognizer = GestureRecognitionProcessor()

        # State tracking for rehab rep counting
        self.count = 0
        self.started = False
        self.hand_state = None  # "closed" or "open"

        # Timer settings
        self.timer_duration = 60  # default 60 seconds
        self.start_time = None
        self.remaining_time = self.timer_duration
        self.timer_stopped = False
        self.finished = False

    def stop_timer(self):
        """Allow the user to stop the timer anytime."""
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

        # If timer is finished or stopped by user, freeze counting
        if self.finished:
            status = "Stopped by user" if self.timer_stopped else "Time's up!"
            display_text = f"{status} | Final Reps: {self.count}"

        # Require user to start with a closed hand
        elif not self.started:
            if gesture_name == "Closed_Fist":
                self.started = True
                self.hand_state = "closed"
                self.start_time = time.time()  # Start 60s timer on first closed fist
                display_text = f"Started! {gesture_name} ({confidence:.2f})"
            elif gesture_name == "Open_Palm":
                display_text = "Please start with a closed fist"
            else:
                display_text = "Please start with a closed fist"

        else:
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

                # Display gesture classification
                if gesture_name:
                    display_text = f"{gesture_name} ({confidence:.2f})"
                else:
                    display_text = "Gesture: Not Recognized"

        # Draw status / gesture text
        cv2.putText(
            annotated_frame,
            display_text,
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 0),
            2,
        )

        # Draw rep counter
        cv2.putText(
            annotated_frame,
            f"Reps: {self.count}",
            (20, 120),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 255, 0),
            2,
        )

        # Draw timer countdown
        cv2.putText(
            annotated_frame,
            f"Time Left: {int(self.remaining_time)}s",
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