import time
import sys
from pathlib import Path
import streamlit as st
from streamlit_webrtc import webrtc_streamer
import cv2
import numpy as np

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
# user = require_role([PATIENT])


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


    finish_button = st.button('Finish', width = 'stretch')

    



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