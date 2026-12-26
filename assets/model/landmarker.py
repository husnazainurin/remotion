import cv2
import mediapipe as mp
import numpy as np
from pathlib import Path
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


class HandLandmarkerProcessor:
    # Skeleton connection definitions
    HAND_CONNECTIONS = [
        # Thumb
        (0, 1), (1, 2), (2, 3), (3, 4),
        # Index finger
        (0, 5), (5, 6), (6, 7), (7, 8),
        # Middle finger
        (5, 9), (9, 10), (10, 11), (11, 12),
        # Ring finger
        (9, 13), (13, 14), (14, 15), (15, 16),
        # Little finger
        (13, 17), (17, 18), (18, 19), (19, 20),
        # Palm
        (0, 17),
    ]

    def __init__(self, model_path=None):
        if model_path is None:
            model_path = (
                Path(__file__).resolve().parent
                / "mediapipe"
                / "hand_landmarker.task"
            )

        model_path = Path(model_path)
        if not model_path.exists():
            raise FileNotFoundError(f"Hand landmarker model not found at: {model_path}")

        options = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(
                model_asset_path=str(model_path)
            ),
            # IMAGE mode works better than VIDEO mode for st.camera_input still captures
            running_mode=vision.RunningMode.IMAGE,
            num_hands=1,
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )

        self.landmarker = vision.HandLandmarker.create_from_options(options)

    def process_frame(self, frame):
        """
        Receive a BGR image frame.
        Detect hand landmarks and draw them on the frame.

        Returns:
            annotated_frame: BGR image with skeleton
            result: MediaPipe HandLandmarkerResult
        """
        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame,
        )

        result = self.landmarker.detect(mp_image)

        if result.hand_landmarks:
            landmarks = result.hand_landmarks[0]
            self.draw_hand_landmarks(frame, landmarks)

        return frame, result

    def draw_hand_landmarks(self, frame, landmarks):
        height, width, _ = frame.shape
        points = [
            (int(landmark.x * width), int(landmark.y * height))
            for landmark in landmarks
        ]

        for start_idx, end_idx in self.HAND_CONNECTIONS:
            cv2.line(frame, points[start_idx], points[end_idx], (0, 255, 0), 2)

        for point in points:
            cv2.circle(frame, point, 5, (0, 0, 255), -1)

    def close(self):
        self.landmarker.close()

    @staticmethod
    def normalize_landmarks(landmarks, use_3d=True):
        """
        Normalize a single hand's landmarks (list of objects with .x, .y, .z)
        into a flat list centered on the wrist and scaled by palm size.
        """
        if use_3d:
            coordinates = np.array(
                [[lm.x, lm.y, lm.z] for lm in landmarks], dtype=np.float32
            )
        else:
            coordinates = np.array(
                [[lm.x, lm.y] for lm in landmarks], dtype=np.float32
            )

        # Zero-centering at wrist
        wrist = coordinates[0].copy()
        centered_coordinates = coordinates - wrist

        # Scale standardization using wrist-to-middle-MCP distance
        ref_bone_length = np.linalg.norm(centered_coordinates[9])
        if ref_bone_length > 1e-6:
            normalized_coordinates = centered_coordinates / ref_bone_length
        else:
            normalized_coordinates = centered_coordinates

        return normalized_coordinates.flatten().tolist()