import time
import sys
from pathlib import Path
import streamlit as st
from streamlit_webrtc import webrtc_streamer

# Get the parent directory of the current file and add it to sys.path
ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.services.video_processor import ROMVideoProcessor

st.set_page_config(
    page_title="ROM Estimation | ReMOTION",
    layout="wide",
)

# from src.services.permissions import PATIENT, require_role
# # Role authentication
# user = require_role([PATIENT])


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
                    <span class="module-pill">✦ ROM Estimation</span>
                </div>
                <h1>Range of Motion Estimation</h1>
                <p>Follow the step-by-step tutorial to update your current ROM. Your exercise prescription will take this result into consideration.</p>
            </div>
        </div>
    </div>
    """
)


camera_col, guide_col = st.columns([7, 5], gap="large")

with camera_col:
    # Session state for saved ROM angles
    if "rom_angles" not in st.session_state:
        st.session_state["rom_angles"] = None
    if "rom_finished" not in st.session_state:
        st.session_state["rom_finished"] = False

    status_placeholder = st.empty()

    def render_status_header(step_text: str):
        status_placeholder.html(
            f"""
            <div class="studio-header" style="flex-wrap: wrap;">
                <div class="studio-title">
                    <span class="live-indicator"></span>
                    <span>Live Hand-Landmark Camera Feed</span>
                </div>
                <span class="studio-hint">{step_text}</span>
            </div>
            """
        )

    render_status_header("Click <strong>START</strong> below to activate")

    ctx = webrtc_streamer(
        key="rom_estimation",
        video_processor_factory=ROMVideoProcessor,
        media_stream_constraints={
            "video": {
                "width": {"ideal": 1280},
                "height": {"ideal": 1280},
            },
            "audio": False,
        },
        async_processing=True,
    )


    # Poll the video processor while the stream is active
    while ctx.state.playing:
        if ctx.video_processor:
            data = ctx.video_processor.get_saved_angles()
            st.session_state["rom_finished"] = data["finished"]

            if data["finished"]:
                st.session_state["rom_angles"] = data
                render_status_header("<strong>Completed!</strong> Joint angles saved.")
            elif data["closed_fist"] is not None:
                render_status_header("Step 2: Open your palm wide and hit <strong>Capture Open Palm</strong>")
            else:
                render_status_header("Step 1: Show a <strong>closed fist</strong> to the camera")
        time.sleep(0.25)

    if st.session_state["rom_finished"] and st.session_state["rom_angles"]:
        st.success("Joint angles captured and ready for database update.")
        # st.session_state["rom_angles"] contains "closed_fist" and "open_palm" dicts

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
                    <h4>ROM Tutorial Guide</h4>
                    <span class="info-subtitle">Follow the 3 steps in sequence</span>
                </div>
            </div>

            <div class="step-list">
                <div class="step-item">
                    <div class="step-num">1</div>
                    <div class="step-text">
                        <strong>Closed Fist</strong>
                        <span>Show a closed fist to the camera. The app will automatically record your MCP, PIP, and DIP/IP joint angles.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">2</div>
                    <div class="step-text">
                        <strong>Open Palm Wide</strong>
                        <span>Open your palm as wide as you can and click <em>Capture Open Palm</em> (or press Spacebar if bound) to record your open-hand angles.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">3</div>
                    <div class="step-text">
                        <strong>Angles Saved</strong>
                        <span>Your joint angles for both states are saved and ready to update your profile.</span>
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
            <p>Your webcam feed is processed locally in real time for hand-landmark tracking and is <strong>not</strong> stored as video. Only quantitative joint angles are saved.</p>
        </div>
        """
    )