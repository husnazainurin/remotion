import numpy as np


class ROMCalculator:
    """
    Calculates finger joint flexion angles and session ROM using MediaPipe
    3D hand landmarks, following standard clinical goniometry conventions:
        0° = straight/extended joint
        >0° = flexion angle

    Formula:
        theta = arccos( (x1 . x2) / (|x1| |x2|) )
        ROM   = theta_flex - theta_ext
    """

    # MediaPipe 21-landmark joint triplets: (proximal, joint_vertex, distal)
    # Using Hou et al. (2024) style finger joints: MCP, PIP, DIP (plus Thumb MCP/IP)
    JOINT_DEFINITIONS = {
        # Thumb
        "thumb_MCP": (1, 2, 3),
        "thumb_IP": (2, 3, 4),
        # Index
        "index_MCP": (0, 5, 6),
        "index_PIP": (5, 6, 7),
        "index_DIP": (6, 7, 8),
        # Middle
        "middle_MCP": (0, 9, 10),
        "middle_PIP": (9, 10, 11),
        "middle_DIP": (10, 11, 12),
        # Ring
        "ring_MCP": (0, 13, 14),
        "ring_PIP": (13, 14, 15),
        "ring_DIP": (14, 15, 16),
        # Little (Pinky)
        "pinky_MCP": (0, 17, 18),
        "pinky_PIP": (17, 18, 19),
        "pinky_DIP": (18, 19, 20),
    }

    def __init__(self, smoothing_alpha: float = 0.3, use_percentile: bool = True):
        """
        Args:
            smoothing_alpha: EMA smoothing factor (0 < alpha <= 1).
                             Lower = smoother, higher = more responsive.
            use_percentile:  If True, uses 95th/5th percentiles to ignore
                             single-frame MediaPipe jitter spikes.
        """
        self.smoothing_alpha = smoothing_alpha
        self.use_percentile = use_percentile
        self.reset()

    def reset(self):
        """Reset all stored session measurements."""
        self.smoothed_angles = {}
        self.session_angles = {joint: [] for joint in self.JOINT_DEFINITIONS}

    @staticmethod
    def _to_vec(landmark) -> np.ndarray:
        return np.array([landmark.x, landmark.y, landmark.z], dtype=np.float64)

    @classmethod
    def calculate_joint_angle(cls, proximal, joint, distal) -> float:
        """
        Compute the clinical flexion angle (in degrees) at `joint`.

        x1 = joint - proximal  (proximal segment direction)
        x2 = distal - joint    (distal segment direction)

        Straight finger -> x1 and x2 aligned -> theta ≈ 0°
        Flexed finger   -> x1 and x2 bend    -> theta increases positively
        """
        p = cls._to_vec(proximal)
        j = cls._to_vec(joint)
        d = cls._to_vec(distal)

        x1 = j - p
        x2 = d - j

        norm1 = np.linalg.norm(x1)
        norm2 = np.linalg.norm(x2)
        if norm1 < 1e-8 or norm2 < 1e-8:
            return 0.0

        cos_theta = np.dot(x1, x2) / (norm1 * norm2)
        cos_theta = np.clip(cos_theta, -1.0, 1.0)
        theta_rad = np.arccos(cos_theta)

        return float(np.degrees(theta_rad))

    def update(self, hand_landmarks) -> dict:
        """
        Process one frame of MediaPipe hand landmarks (21 landmarks).

        Returns:
            current_angles: dict mapping joint name -> smoothed flexion angle (deg)
        """
        current_angles = {}

        for joint_name, (i_prox, i_joint, i_dist) in self.JOINT_DEFINITIONS.items():
            raw_angle = self.calculate_joint_angle(
                hand_landmarks[i_prox],
                hand_landmarks[i_joint],
                hand_landmarks[i_dist],
            )

            # Exponential moving average to reduce landmark jitter
            if joint_name not in self.smoothed_angles:
                smoothed = raw_angle
            else:
                alpha = self.smoothing_alpha
                smoothed = alpha * raw_angle + (1.0 - alpha) * self.smoothed_angles[joint_name]

            self.smoothed_angles[joint_name] = smoothed
            self.session_angles[joint_name].append(smoothed)
            current_angles[joint_name] = smoothed

        return current_angles

    def get_session_summary(self) -> dict:
        """
        Calculate theta_flex, theta_ext, and ROM = theta_flex - theta_ext
        for every tracked joint across the session.

        Returns:
            dict mapping joint name -> {
                "theta_ext": float,
                "theta_flex": float,
                "rom": float,
                "mean": float,
            }
        """
        summary = {}

        for joint_name, angles in self.session_angles.items():
            if not angles:
                summary[joint_name] = {
                    "theta_ext": 0.0,
                    "theta_flex": 0.0,
                    "rom": 0.0,
                    "mean": 0.0,
                }
                continue

            arr = np.array(angles, dtype=np.float64)

            if self.use_percentile and len(arr) >= 20:
                theta_ext = float(np.percentile(arr, 5))
                theta_flex = float(np.percentile(arr, 95))
            else:
                theta_ext = float(np.min(arr))
                theta_flex = float(np.max(arr))

            rom = max(0.0, theta_flex - theta_ext)

            summary[joint_name] = {
                "theta_ext": round(theta_ext, 1),
                "theta_flex": round(theta_flex, 1),
                "rom": round(rom, 1),
                "mean": round(float(np.mean(arr)), 1),
            }

        return summary