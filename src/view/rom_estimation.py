import sys
from pathlib import Path
import streamlit as st
import cv2
import numpy as np
import numpy as np
from database.patients import update_rom, get_patient_id

from pathlib import Path
import sys

# Get the parent directory of the current file and add it to sys.path
ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
    
from assets.model.landmarker import HandLandmarkerProcessor

st.set_page_config(
    page_title="Hand Strengthening | ReMOTION",
    layout="wide",
)

from src.services.permissions import PATIENT, require_role

# Role authentication
user = require_role([PATIENT])


def estimate_rom(flexion, extension):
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

    def calc_angle(landmarks, a_idx, b_idx, c_idx):
        a = np.array([landmarks[a_idx].x, landmarks[a_idx].y, landmarks[a_idx].z])
        b = np.array([landmarks[b_idx].x, landmarks[b_idx].y, landmarks[b_idx].z])
        c = np.array([landmarks[c_idx].x, landmarks[c_idx].y, landmarks[c_idx].z])

        # Consecutive vectors: V_{a->b} and V_{b->c} (e.g., V_{MCP->PIP} and V_{PIP->DIP})
        v_ab = b - a
        v_bc = c - b

        cosine_angle = np.dot(v_ab, v_bc) / (np.linalg.norm(v_ab) * np.linalg.norm(v_bc) + 1e-8)
        return np.degrees(np.arccos(np.clip(cosine_angle, -1.0, 1.0)))

    rom = {}

    for finger, joints in JOINT_LANDMARKS.items():
        rom[finger] = {}
        for joint_name, (a_idx, b_idx, c_idx) in joints.items():
            flexion_angle = calc_angle(flexion, a_idx, b_idx, c_idx)
            extension_angle = calc_angle(extension, a_idx, b_idx, c_idx)

            rom_angle = abs(flexion_angle - extension_angle)
            rom[finger][joint_name] = round(float(rom_angle), 2)

    return rom


def load_css(file_name: str):
    css_path = ROOT_DIR / "css" / file_name
    if css_path.exists():
        st.html(f"<style>{css_path.read_text(encoding='utf-8')}</style>")


load_css("profile.css")
load_css("exercise.css")
load_css("theme.css")

# Initialize session state
for key in ("flexion_img", "flexion_lm", "extension_img", "extension_lm", "finish_capture"):
    if key not in st.session_state:
        st.session_state[key] = None


# Hero Banner
st.html(
    """
    <div class="exercise-hero">
        <div class="exercise-hero-content">
            <div class="hero-main">
                <div class="hero-eyebrow">
                    <span class="module-pill">✦ Your ROM Update</span>
                </div>
                <h1>ROM Estimator</h1>
                <p>Follow the instructions below.</p>
            </div>
        </div>
    </div>
    """
)

camera_col, guide_col = st.columns([7, 5], gap="large")

with camera_col:
    st.html(
        """
        <div class="studio-header" style="flex-wrap: wrap;">
            <div class="studio-title">
                <span class="live-indicator"></span>
                <span>Live Hand-Landmark Camera Feed</span>
            </div>
            <span class="studio-hint">Click <strong>START</strong> below to activate</span>
            <div class="studio-title" style="flex-basis: 100%; width: 100%; margin-top: 0.5rem;">
            </div>
        </div>
        """
    )

    landmark_placeholder = st.empty()

    landmarker = HandLandmarkerProcessor()  # Added ()

    # 1. Flexion capture
    if st.session_state["flexion_img"] is None:
        flexion_photo = st.camera_input("Capture Flexion (Closed Fist)", key="flexion_cam")
        if flexion_photo is not None:
            file_bytes = np.asarray(bytearray(flexion_photo.read()), dtype=np.uint8)
            flexion_img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)

            process_flexion, lm_flexion = landmarker.process_frame(frame=flexion_img) 

            if lm_flexion.hand_landmarks:
                st.session_state["flexion_img"] = cv2.cvtColor(process_flexion, cv2.COLOR_BGR2RGB)
                st.session_state["flexion_lm"] = lm_flexion.hand_landmarks[0]
                st.rerun()
            else:
                st.write("No hand detected. Please capture again.")
    else:
        st.image(st.session_state["flexion_img"], caption="Flexion Captured")
        if st.button("Retake Flexion", width = 'stretch'):
            st.session_state["flexion_img"] = None
            st.session_state["flexion_lm"] = None
            st.rerun()

    # 2. Extension capture
    if st.session_state["extension_img"] is None:
        extension_photo = st.camera_input("Capture Extension (Open Hand)", key="extension_cam")
        if extension_photo is not None:
            file_bytes = np.asarray(bytearray(extension_photo.read()), dtype=np.uint8)
            extension_img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
            process_extension, lm_extension = landmarker.process_frame(frame=extension_img)

            if lm_extension.hand_landmarks:
                st.session_state["extension_img"] = cv2.cvtColor(process_extension, cv2.COLOR_BGR2RGB)
                st.session_state["extension_lm"] = lm_extension.hand_landmarks[0]
                st.rerun()
            else:
                st.write("No hand detected. Please capture again.")
    else:
        st.image(st.session_state["extension_img"], caption="Extension Captured")
        if st.button("Retake Extension", width = 'stretch'):
            st.session_state["extension_img"] = None
            st.session_state["extension_lm"] = None
            st.rerun()

    if st.session_state['flexion_lm'] is not None and st.session_state['extension_lm'] is not None:
        rom = estimate_rom(st.session_state["flexion_lm"], st.session_state["extension_lm"])
        finish_button = st.button('Finish', width = 'stretch')

        if finish_button:
            

            st.markdown(
                f"""
            | Finger | MCP (°) | PIP (°) | DIP/IP (°) |
            | :--- | :---: | :---: | :---: |
            | Index | {rom['index']['MCP']} | {rom['index']['PIP']} | {rom['index']['DIP']} |
            | Middle | {rom['middle']['MCP']} | {rom['middle']['PIP']} | {rom['middle']['DIP']} |
            | Ring | {rom['ring']['MCP']} | {rom['ring']['PIP']} | {rom['ring']['DIP']} |
            | Pinky | {rom['pinky']['MCP']} | {rom['pinky']['PIP']} | {rom['pinky']['DIP']} |
            | Thumb | {rom['thumb']['MCP']} | - | {rom['thumb']['IP']} |
            """
            )


        save_button = st.button('Save Result', width = 'stretch')
        if save_button:
            update_rom(st.session_state['patient_info']['patient_id'], rom)
            st.write('Successfully updated.')




with guide_col:
    st.html(
        """
        <div class="guide-card">
            <div class="info-card-header">
                <span class="info-icon info-icon-primary">📋</span>
                <div>
                    <h4>Exercise Form Guide</h4>
                    <span class="info-subtitle">Perform slowly with controlled tension</span>
                </div>
            </div>

            <div class="step-list">
                <div class="step-item">
                    <div class="step-num">1</div>
                    <div class="step-text">
                        <strong>Wide Finger Spread</strong>
                        <span>Open your palm facing the camera and extend all five fingers wide apart.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">2</div>
                    <div class="step-text">
                        <strong>Controlled Curl</strong>
                        <span>Slowly bend your fingers inward from the top joints down into a gentle, full fist.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">3</div>
                    <div class="step-text">
                        <strong>Squeeze &amp; Hold</strong>
                        <span>Hold the closed fist without forcing past discomfort.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">4</div>
                    <div class="step-text">
                        <strong>Smooth Release</strong>
                        <span>Extend back to the starting open-hand position to complete 1 repetition.</span>
                    </div>
                </div>
            </div>
        </div>
        """
    )

    st.html(
        """
        <div class="info-card" style="margin-top: 1.25rem;">
            <div class="info-card-header">
                <span class="info-icon info-icon-secondary">🔒</span>
                <div>
                    <h4>Local Webcam Privacy</h4>
                    <span class="info-subtitle">Zero Video Recording</span>
                </div>
            </div>
            <p>Your webcam feed is processed locally in real time for hand-landmark tracking and is <strong>not</strong> stored as video. Only quantitative exercise scores and repetitions are saved.</p>
        </div>
        """
    )