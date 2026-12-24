from pathlib import Path
import numpy as np
import joblib


class OppositionGestureProcessor:
    GESTURE_LABELS = {
        0: "Thumb to Index Finger",
        1: "Thumb to Middle Finger",
        2: "Thumb to Pinky Finger",
        3: "Thumb to Ring Finger",
        4: "Untouched"
    }

    def __init__(self, model_path=None, confidence_threshold=0.75):
        if model_path is None:
            model_path = Path(__file__).resolve().parent / "svm_model2.pkl"

        self.clf = joblib.load(model_path)
        self.confidence_threshold = confidence_threshold

    @staticmethod
    def normalize_landmarks(landmarks):
        coords = np.array([[lm.x, lm.y, lm.z] for lm in landmarks], dtype=np.float32)

        # Stage 1: Zero-centering at Landmark 0 (wrist)
        centered_coords = coords - coords[0]

        # Stage 2: Scale standardization using Euclidean distance to Landmark 9
        ref_bone_length = np.linalg.norm(centered_coords[9])
        if ref_bone_length > 1e-6:
            normalized_coords = centered_coords / ref_bone_length
        else:
            normalized_coords = centered_coords

        return normalized_coords.flatten().reshape(1, -1)

    def predict(self, hand_landmarks):
        """
        Accepts result.hand_landmarks[0] from HandLandmarkerProcessor.
        Returns (gesture_name, confidence) matching GestureRecognitionProcessor's signature.
        """
        if not hand_landmarks:
            return None, None

        features = self.normalize_landmarks(hand_landmarks)
        probs = self.clf.predict_proba(features)[0]
        pred_class = int(np.argmax(probs))
        confidence = float(probs[pred_class])

        if confidence >= self.confidence_threshold:
            return self.GESTURE_LABELS.get(pred_class, f"Class {pred_class}"), confidence

        return "Uncertain", confidence