import sys
from pathlib import Path
import streamlit as st
import cv2
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from database.patients import update_rom
from assets.model.landmarker import HandLandmarkerProcessor
from src.services.permissions import PATIENT, require_role

st.set_page_config(
    page_title="Index & Pinky ROM | ReMOTION",
    layout="wide",
)

# Role authentication
# user = require_role([PATIENT])


@st.cache_resource
def get_landmarker():
    return HandLandmarkerProcessor()


def load_css(file_name: str):
    css_path = ROOT_DIR / "css" / file_name
    if css_path.exists():
        st.html(f"<style>{css_path.read_text(encoding='utf-8')}</style>")


load_css("profile.css")
load_css("exercise.css")
load_css("theme.css")

# ---------------------------------------------------------
# 1. Hand Orientation Check (Front, Radial, or Ulnar)
# ---------------------------------------------------------
def detect_hand_orientation(world_landmarks, handedness: str = "Right") -> str:
    wrist = np.array([world_landmarks[0].x, world_landmarks[0].y, world_landmarks[0].z])
    idx_mcp = np.array([world_landmarks[5].x, world_landmarks[5].y, world_landmarks[5].z])
    pnk_mcp = np.array([world_landmarks[17].x, world_landmarks[17].y, world_landmarks[17].z])

    knuckle_vec = pnk_mcp - idx_mcp
    dx = abs(knuckle_vec[0])
    dz = abs(knuckle_vec[2])

    # Stricter side-profile check: require a clean ~80°–90° turn
    if dz > dx * 2.0:
        return "radial" if idx_mcp[2] < pnk_mcp[2] else "ulnar"

    # Flat view check
    normal = np.cross(idx_mcp - wrist, pnk_mcp - wrist)
    if handedness.lower() == "left":
        normal = -normal

    return "front" if normal[2] < 0 else "upper"

# ---------------------------------------------------------
# 1. Hand Orientation Check (Front, Radial, or Ulnar)
# ---------------------------------------------------------
def estimate_index_pinky_rom(captures: dict) -> dict:
    JOINT_LANDMARKS = {
        "index": {
            "MCP": (0, 5, 6),
            "PIP": (5, 6, 7),
            "DIP": (6, 7, 8),
        },
        "pinky": {
            "MCP": (0, 17, 18),
            "PIP": (17, 18, 19),
            "DIP": (18, 19, 20),
        },
    }

    # Anatomical offset compensating for MediaPipe's wrist-to-knuckle (0->5/17) angle
    ANATOMICAL_OFFSET = {
        "MCP": 18.0,
        "PIP": 0.0,
        "DIP": 0.0,
    }

    def calc_angle_2d(cap_entry: dict, a_idx: int, b_idx: int, c_idx: int) -> float:
        lms = cap_entry["img_lm"]
        w, h = cap_entry["shape"]

        a = np.array([lms[a_idx].x * w, lms[a_idx].y * h], dtype=np.float64)
        b = np.array([lms[b_idx].x * w, lms[b_idx].y * h], dtype=np.float64)
        c = np.array([lms[c_idx].x * w, lms[c_idx].y * h], dtype=np.float64)

        v_ab = b - a
        v_bc = c - b
        norm_product = np.linalg.norm(v_ab) * np.linalg.norm(v_bc)
        if norm_product < 1e-8:
            return 0.0

        cosine_angle = np.dot(v_ab, v_bc) / norm_product
        return float(np.degrees(np.arccos(np.clip(cosine_angle, -1.0, 1.0))))

    ext_cap = captures["ext_front"]
    hook_rad = captures["hook_radial"]
    hook_uln = captures["hook_ulnar"]
    str_rad = captures["straight_radial"]
    str_uln = captures["straight_ulnar"]

    rom = {}
    for finger, joints in JOINT_LANDMARKS.items():
        rom[finger] = {}
        for joint_name, (a_idx, b_idx, c_idx) in joints.items():
            ext_angle = calc_angle_2d(ext_cap, a_idx, b_idx, c_idx)

            if finger == "index":
                source_cap = str_rad if joint_name == "MCP" else hook_rad
            else:
                source_cap = str_uln if joint_name == "MCP" else hook_uln

            flex_angle = calc_angle_2d(source_cap, a_idx, b_idx, c_idx)
            calibrated_rom = abs(flex_angle - ext_angle) + ANATOMICAL_OFFSET[joint_name]
            rom[finger][joint_name] = round(float(calibrated_rom), 2)

    return rom


# ---------------------------------------------------------
# 3. Simplified 5-Step Capture Protocol
# ---------------------------------------------------------
CAPTURE_STEPS = [
    {
        "key": "ext_front",
        "title": "1. Straight Hand — Front View (0° Baseline)",
        "expected_view": "front",
        "instruction": "Face your open palm toward the camera with all fingers completely straight.",
    },
    {
        "key": "hook_radial",
        "title": "2. Index Hook Fist — Thumb Side (Index PIP & DIP)",
        "expected_view": "radial",
        "instruction": "Turn your THUMB side toward the camera. Keep base knuckles straight and curl only the middle & tip joints like a hook.",
    },
    {
        "key": "straight_radial",
        "title": "3. Index Tabletop — Thumb Side (Index MCP)",
        "expected_view": "radial",
        "instruction": "Turn your THUMB side toward the camera. Keep fingers straight and bend only your base knuckle down at ~90°.",
    },
    {
        "key": "hook_ulnar",
        "title": "4. Pinky Hook Fist — Pinky Side (Pinky PIP & DIP)",
        "expected_view": "ulnar",
        "instruction": "Turn your PINKY side toward the camera. Keep base knuckles straight and curl only the middle & tip joints like a hook.",
    },
    {
        "key": "straight_ulnar",
        "title": "5. Pinky Tabletop — Pinky Side (Pinky MCP)",
        "expected_view": "ulnar",
        "instruction": "Turn your PINKY side toward the camera. Keep fingers straight and bend only your base knuckle down at ~90°.",
    },
]

if "rom_captures" not in st.session_state:
    st.session_state["rom_captures"] = {
        step["key"]: {"img": None, "img_lm": None, "shape": None, "source_view": None}
        for step in CAPTURE_STEPS
    }

st.html(
    """
    <div class="exercise-hero">
        <div class="exercise-hero-content">
            <div class="hero-main">
                <div class="hero-eyebrow">
                    <span class="module-pill">✦ Focused ROM Assessment</span>
                </div>
                <h1>Index &amp; Pinky ROM Estimator</h1>
                <p>Capture clear side-profile angles of your outer fingers for fast, occlusion-free ROM tracking.</p>
            </div>
        </div>
    </div>
    """
)

camera_col, guide_col = st.columns([7, 5], gap="large")

with camera_col:
    landmarker = HandLandmarkerProcessor()

    completed_count = sum(
        1 for step in CAPTURE_STEPS if st.session_state["rom_captures"][step["key"]]["img_lm"] is not None
    )
    st.progress(
        completed_count / len(CAPTURE_STEPS),
        text=f"Completed {completed_count} of {len(CAPTURE_STEPS)} poses",
    )

    for step in CAPTURE_STEPS:
        k = step["key"]
        cap_data = st.session_state["rom_captures"][k]
        is_done = cap_data["img_lm"] is not None
        status_icon = "✅" if is_done else "📸"

        with st.expander(f"{status_icon} {step['title']}", expanded=not is_done):
            st.info(step["instruction"])

            if not is_done:
                photo = st.camera_input(step["title"], key=f"cam_{k}")
                if photo is not None:
                    file_bytes = np.asarray(bytearray(photo.read()), dtype=np.uint8)
                    img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
                    h, w = img_bgr.shape[:2]

                    processed_bgr, result = landmarker.process_frame(frame=img_bgr)
                    image_lms = getattr(result, "hand_landmarks", None)
                    world_lms = getattr(result, "hand_world_landmarks", None)

                    if image_lms and len(image_lms) > 0:
                        detected_view = step["expected_view"]
                        if world_lms and len(world_lms) > 0:
                            handedness = (
                                result.handedness[0][0].category_name
                                if getattr(result, "handedness", None)
                                else "Right"
                            )
                            detected_view = detect_hand_orientation(world_lms[0], handedness)

                        if detected_view != step["expected_view"]:
                            st.warning(
                                f"Detected **{detected_view}** view, but this step needs **{step['expected_view']}**. "
                                "Please turn your hand as instructed and retake."
                            )
                        else:
                            st.session_state["rom_captures"][k] = {
                                "img": cv2.cvtColor(processed_bgr, cv2.COLOR_BGR2RGB),
                                "img_lm": image_lms[0],
                                "shape": (w, h),
                                "source_view": detected_view,
                            }
                            st.rerun()
                    else:
                        st.error("No hand detected. Ensure good lighting and keep your full hand in frame.")
            else:
                st.image(cap_data["img"], caption=f"{step['title']} (Verified: {cap_data['source_view']})")
                if st.button(f"Retake {step['title']}", key=f"retake_{k}", use_container_width=True):
                    st.session_state["rom_captures"][k] = {
                        "img": None,
                        "img_lm": None,
                        "shape": None,
                        "source_view": None,
                    }
                    st.rerun()

    if completed_count == len(CAPTURE_STEPS):
        rom = estimate_index_pinky_rom(st.session_state["rom_captures"])

        if st.button("Finish & View ROM", use_container_width=True):
            st.markdown(
                f"""
                | Finger | MCP (°) | PIP (°) | DIP (°) |
                | :--- | :---: | :---: | :---: |
                | **Index** | {rom['index']['MCP']} | {rom['index']['PIP']} | {rom['index']['DIP']} |
                | **Pinky** | {rom['pinky']['MCP']} | {rom['pinky']['PIP']} | {rom['pinky']['DIP']} |
                """
            )

        if st.button("Save Result", use_container_width=True):
            update_rom(st.session_state["patient_info"]["patient_id"], rom)
            st.success("Successfully updated Index & Pinky ROM.")

with guide_col:
    st.html(
        """
        <div class="guide-card">
            <div class="info-card-header">
                <span class="info-icon info-icon-primary">📋</span>
                <div>
                    <h4>Quick 5-Step Guide</h4>
                    <span class="info-subtitle">Index &amp; Pinky Outer-Edge Tracking</span>
                </div>
            </div>
            <div class="step-list">
                <div class="step-item">
                    <div class="step-num">1</div>
                    <div class="step-text">
                        <strong>Straight Hand (0° Baseline)</strong>
                        <span>Open your palm facing the camera with fingers completely straight.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">2</div>
                    <div class="step-text">
                        <strong>Index Hook &amp; Tabletop (Thumb Side)</strong>
                        <span>Turn your thumb side to the lens: capture a Hook Fist (PIP/DIP) and a 90° Tabletop bend (MCP).</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">3</div>
                    <div class="step-text">
                        <strong>Pinky Hook &amp; Tabletop (Pinky Side)</strong>
                        <span>Turn your pinky side to the lens: capture a Hook Fist (PIP/DIP) and a 90° Tabletop bend (MCP).</span>
                    </div>
                </div>
            </div>
        </div>
        """
    )