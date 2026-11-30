import cv2
import mediapipe as mp
import time

from pathlib import Path
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.components.processors import ClassifierOptions


class GestureRecognitionProcessor:

    # Gestures allowed for rehabilitation exercises
    ALLOWED_GESTURES = [
        "Open_Palm",
        "Closed_Fist"
    ]

    def __init__(self, model_path=None):

        # Resolve model path
        if model_path is None:
            model_path = (
                Path(__file__).resolve().parent
                / "mediapipe"
                / "gesture_recognizer.task"
            )

        model_path = str(model_path)

        # MediaPipe configuration
        options = vision.GestureRecognizerOptions(
            base_options=python.BaseOptions(
                model_asset_path=model_path
            ),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,

            # Only recognize the two required gestures
            canned_gestures_classifier_options=ClassifierOptions(
                category_allowlist=self.ALLOWED_GESTURES,
                score_threshold=0.5
            )
        )

        # Initialize gesture recognizer
        self.recognizer = vision.GestureRecognizer.create_from_options(
            options
        )

        self.previous_timestamp = 0

    def recognize_frame(self, frame):

        """
        Receive a BGR video frame.
        Recognize allowed hand gestures.

        Returns:
            gesture_name: Recognized gesture or None
            confidence: Classification confidence or None
        """

        # Mirror frame to match the landmarker
        frame = cv2.flip(frame, 1)

        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        # Create MediaPipe image
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        # Generate monotonically increasing timestamp
        timestamp = int(time.monotonic() * 1000)

        timestamp = max(
            timestamp,
            self.previous_timestamp + 1
        )

        self.previous_timestamp = timestamp

        # Recognize gesture
        result = self.recognizer.recognize_for_video(
            mp_image,
            timestamp
        )

        # Extract gesture classification
        if result.gestures and result.gestures[0]:

            gesture = result.gestures[0][0]

            return (
                gesture.category_name,
                gesture.score
            )

        return None, None

    def close(self):
        self.recognizer.close()
