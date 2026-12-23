import time
import sys
from pathlib import Path
import streamlit as st
from streamlit_webrtc import webrtc_streamer

from pathlib import Path
import sys

# Get the parent directory of the current file and add it to sys.path
ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
    
from src.services.video_processor import FlexionVideoProcessor

st.set_page_config(
    page_title="Hand Strengthening | ReMOTION",
    layout="wide",
)

from src.services.permissions import PATIENT, require_role

# Role authentication
user = require_role([PATIENT])


def load_css(file_name: str):
    css_path = ROOT_DIR / "css" / file_name
    if css_path.exists():
        st.html(f"<style>{css_path.read_text(encoding='utf-8')}</style>")


load_css("profile.css")
load_css("exercise.css")
load_css("theme.css")


# Hero Banner
st.html(
    """
    <div class="exercise-hero">
        <div class="exercise-hero-content">
            <div class="hero-main">
                <div class="hero-eyebrow">
                    <span class="module-pill">✦ Full-Hand Flexion &amp; Extension</span>
                </div>
                <h1>Hand Strengthening Exercise</h1>
                <p>Follow the 4-step open-and-close cycle in front of your camera to build finger grip endurance and joint mobility.</p>
            </div>
        </div>
    </div>
    """
)

# TUTORIAL VIDEO
camera_col, guide_col = st.columns([7, 5], gap="large")
video_path = ROOT_DIR / "assets" / "videos" / "hand_strengthening.mp4"

with camera_col:

    st.html(
        """
        <div class="studio-header">
            <div class="studio-title">
                <span>Tutorial Video</span>
            </div>
            <span class="studio-hint">Please watch the tutorial to understand the correct hand movements and exercise technique.</span>
        </div>
        """
    )
    st.video(video_path)


    # HAND GESTURE RECOGNITION MODULE
    if "flexion_count" not in st.session_state:
        st.session_state["flexion_count"] = 0
    if "avg_rom" not in st.session_state:
            st.session_state["avg_rom"] = 0.0

    count_placeholder = st.empty()

    def render_count_header(count: int, rom:float):
        count_placeholder.html(
            f"""
            <div class="studio-header" style="flex-wrap: wrap;">
                <div class="studio-title">
                    <span class="live-indicator"></span>
                    <span>Live Hand-Landmark Camera Feed</span>
                </div>
                <span class="studio-hint">Click <strong>START</strong> below to activate</span>
                <div class="studio-title" style="flex-basis: 100%; width: 100%; margin-top: 0.5rem;">
                    <p style="margin: 0;">Flexion Count: {count}</p>
                    <p style="margin: 0;">Avg ROM This Session: {rom:.2f}</p>
                </div>
            </div>
            """
        )

    render_count_header(st.session_state["flexion_count"], st.session_state['avg_rom'])

    ctx = webrtc_streamer(
        key="hand_tracking",
        video_processor_factory=FlexionVideoProcessor,
        media_stream_constraints={
            "video": {
                "width": {"ideal": 1280},
                "height": {"ideal": 1280},
            },
            "audio": False,
        },
        async_processing=True,
    )

    # Live-update flexion count while the stream is active
    while ctx.state.playing:
        if ctx.video_processor:
            current_count = ctx.video_processor.get_values()['count']
            current_rom = ctx.video_processor.get_values()['rom']
            st.session_state["flexion_count"] = current_count
            st.session_state["avg_rom"] = current_rom
            render_count_header(current_count, current_rom)
        time.sleep(0.25)

        

    st.html(
        """
        <div class="calibration-strip">
            <div class="calib-item">📏 <strong>Distance:</strong> 50 – 60 cm from lens</div>
            <div class="calib-item">💡 <strong>Lighting:</strong> Bright, front-facing light</div>
            <div class="calib-item">🖐️ <strong>Position:</strong> Keep full palm inside frame</div>
        </div>
        """
    )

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