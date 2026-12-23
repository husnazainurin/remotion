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

    @staticmethod
    def _to_vec(landmark) -> np.ndarray:
        '''Format MediaPipe landmark'''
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