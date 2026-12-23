import threading
import time
import cv2
from streamlit_webrtc import VideoProcessorBase
from assets.model.gesture_recognizer import GestureRecognitionProcessor
from assets.model.landmarker import HandLandmarkerProcessor
import numpy as np


class FlexionVideoProcessor(VideoProcessorBase):
    def __init__(self):
        self.landmarker = HandLandmarkerProcessor()
        self.gesture_recognizer = GestureRecognitionProcessor()
        self._lock = threading.Lock()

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

    def get_values(self) -> dict:
        with self._lock:
            return {'count': self.count}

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




class ROMVideoProcessor(VideoProcessorBase):
    # MediaPipe 21 hand landmark triplets: (point_a, joint_vertex, point_c)
    JOINT_LANDMARKS = {
        "thumb": {
            "MCP": (1, 2, 3),
            "IP": (2, 3, 4),
        },
        "index": {
            "MCP": (0, 5, 6),
            "PIP": (5, 6, 7),
            "DIP": (6, 7, 8),
        },
        "middle": {
            "MCP": (0, 9, 10),
            "PIP": (9, 10, 11),
            "DIP": (10, 11, 12),
        },
        "ring": {
            "MCP": (0, 13, 14),
            "PIP": (13, 14, 15),
            "DIP": (14, 15, 16),
        },
        "pinky": {
            "MCP": (0, 17, 18),
            "PIP": (17, 18, 19),
            "DIP": (18, 19, 20),
        },
    }

    def __init__(self):
        self.landmarker = HandLandmarkerProcessor()
        self.gesture_recognizer = GestureRecognitionProcessor()
        self._lock = threading.Lock()

        # Sequence state: "closed_fist" -> "open_palm" -> "completed"
        self.step = "closed_fist"
        self.latest_landmarks = None

        # Saved joint angles ready for database update
        self.saved_angles = {
            "closed_fist": None,
            "open_palm": None,
        }
        self.finished = False

    def _calculate_angle(self, p1, p2, p3) -> float:
        """Calculate joint angle at p2 using theta = arccos((x1 . x2) / (|x1| * |x2|))."""
        x1 = np.array([p1.x - p2.x, p1.y - p2.y, p1.z - p2.z], dtype=np.float64)
        x2 = np.array([p3.x - p2.x, p3.y - p2.y, p3.z - p2.z], dtype=np.float64)

        norm_x1 = np.linalg.norm(x1)
        norm_x2 = np.linalg.norm(x2)
        if norm_x1 == 0 or norm_x2 == 0:
            return 0.0

        cos_theta = np.dot(x1, x2) / (norm_x1 * norm_x2)
        cos_theta = np.clip(cos_theta, -1.0, 1.0)
        return float(np.degrees(np.arccos(cos_theta)))

    def _extract_all_joint_angles(self, hand_landmarks) -> dict:
        """Compute MCP, PIP, DIP/IP angles for all fingers from a single hand."""
        angles = {}
        for finger, joints in self.JOINT_LANDMARKS.items():
            angles[finger] = {}
            for joint_name, (a, b, c) in joints.items():
                angles[finger][joint_name] = round(
                    self._calculate_angle(
                        hand_landmarks[a],
                        hand_landmarks[b],
                        hand_landmarks[c],
                    ),
                    2,
                )
        return angles

    def capture_open_palm(self) -> bool:
        """Call this when the patient hits Spacebar in Step 2."""
        with self._lock:
            if self.step == "open_palm" and self.latest_landmarks is not None:
                self.saved_angles["open_palm"] = self._extract_all_joint_angles(
                    self.latest_landmarks
                )
                self.step = "completed"
                self.finished = True
                return True
            return False

    def get_saved_angles(self) -> dict:
        """Return saved closed-fist and open-palm joint angles for DB update."""
        with self._lock:
            return {
                "closed_fist": self.saved_angles["closed_fist"],
                "open_palm": self.saved_angles["open_palm"],
                "finished": self.finished,
            }

    def reset(self):
        """Reset the tutorial to Step 1."""
        with self._lock:
            self.step = "closed_fist"
            self.latest_landmarks = None
            self.saved_angles = {
                "closed_fist": None,
                "open_palm": None,
            }
            self.finished = False

    def recv(self, frame):
        img = frame.to_ndarray(format="bgr24")

        # Detect hand landmarks and draw skeleton
        annotated_frame, landmark_result = self.landmarker.process_frame(img)

        # Recognize hand gesture
        gesture_name, confidence = self.gesture_recognizer.recognize_frame(img)

        has_hand = bool(landmark_result and landmark_result.hand_landmarks)

        with self._lock:
            if has_hand:
                self.latest_landmarks = landmark_result.hand_landmarks[0]
            else:
                self.latest_landmarks = None

            # Step 1: Show closed fist
            if self.step == "closed_fist":
                instruction_text = "Step 1: Show a closed fist to the camera"
                if gesture_name == "Closed_Fist" and has_hand:
                    self.saved_angles["closed_fist"] = self._extract_all_joint_angles(
                        self.latest_landmarks
                    )
                    self.step = "open_palm"
                    status_text = f"Captured Closed Fist! ({confidence:.2f})"
                else:
                    status_text = "Waiting for Closed Fist..."

            # Step 2: Open palm as wide as possible, press Spacebar
            elif self.step == "open_palm":
                instruction_text = "Step 2: Open palm wide & hit SPACEBAR"
                if gesture_name:
                    status_text = f"Detected: {gesture_name} ({confidence:.2f})"
                else:
                    status_text = "Hold your hand clearly in view"

            # Step 3: Done — angles stored in self.saved_angles
            else:
                instruction_text = "Completed! Angles saved."
                status_text = "Ready for database update"

        # Draw instruction text
        cv2.putText(
            annotated_frame,
            instruction_text,
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 0),
            2,
        )

        # Draw live status / gesture text
        cv2.putText(
            annotated_frame,
            status_text,
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0) if self.finished else (0, 165, 255),
            2,
        )

        return frame.from_ndarray(annotated_frame, format="bgr24")

    def __del__(self):
        if hasattr(self, "landmarker"):
            self.landmarker.close()
        if hasattr(self, "gesture_recognizer"):
            self.gesture_recognizer.close()