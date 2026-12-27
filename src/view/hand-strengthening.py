import sys
import time
from datetime import datetime
from pathlib import Path

import streamlit as st
from streamlit_webrtc import webrtc_streamer

st.set_page_config(
    page_title="Hand Strengthening | ReMOTION",
    layout="wide",
)

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.services.video_processor import FlexionVideoProcessor
from src.services.permissions import PATIENT, require_role
from database.patients import save_session, save_flexion

# Role authentication
user = require_role([PATIENT])


def load_css(file_name):
    css_path = ROOT_DIR / "css" / file_name
    if css_path.exists():
        st.html(f"<style>{css_path.read_text(encoding='utf-8')}</style>")


load_css("profile.css")
load_css("exercise.css")

# Prevent the WebRTC START/STOP bar from ever collapsing to 0px height
st.html(
    """
    <style>
        iframe[title*="webrtc"] {
            min-height: 60px !important;
        }
    </style>
    """
)

EXERCISE_ID = 1
HAND_SIDE = "right"
EXERCISE_DURATION = 60  # seconds

if "flexion_last_stats" not in st.session_state:
    st.session_state.flexion_last_stats = {
        "session_id": None,
        "remaining": EXERCISE_DURATION,
        "elapsed": 0,
        "count": 0,
        "hand_state": "Waiting",
        "started": False,
        "finished": False,
    }

if "flexion_session_history" not in st.session_state:
    st.session_state.flexion_session_history = []

if "flexion_saved_sessions" not in st.session_state:
    st.session_state.flexion_saved_sessions = set()

if "flexion_session_active" not in st.session_state:
    st.session_state.flexion_session_active = False

if "flexion_session_start_wall" not in st.session_state:
    st.session_state.flexion_session_start_wall = None


st.html(
    """
    <div class="exercise-hero">
        <div class="exercise-hero-content">
            <div>
                <span class="module-pill">Full-Hand Flexion &amp; Extension</span>
                <h1>Hand Strengthening Exercise</h1>
                <p>Follow the 4-step open-and-close cycle in front of your camera to build finger grip endurance and joint mobility.</p>
            </div>
        </div>
    </div>
    """
)

camera_col, guide_col = st.columns([7, 5], gap="large")

with camera_col:
    header_box = st.empty()

    def render_studio_header():
        stats = st.session_state.flexion_last_stats
        state_label = stats["hand_state"].capitalize() if stats["hand_state"] else "Waiting"

        if not stats["started"]:
            status_html = (
                f'⏱️ Time: <strong>{stats["remaining"]}s</strong> &nbsp;|&nbsp; '
                f'🔄 Reps: <strong>{stats["count"]}</strong> &nbsp;|&nbsp; '
                f'✊ Start with a <strong>Closed Fist</strong>'
            )
        elif stats["remaining"] > 0 and not stats["finished"]:
            status_html = (
                f'⏱️ Time: <strong>{stats["remaining"]}s</strong> &nbsp;|&nbsp; '
                f'🔄 Reps: <strong>{stats["count"]}</strong> &nbsp;|&nbsp; '
                f'🖐️ State: <strong>{state_label}</strong>'
            )
        else:
            status_html = (
                f'✅ <strong>TIME\'S UP!</strong> &nbsp;|&nbsp; '
                f'🔄 Total Reps: <strong>{stats["count"]}</strong>'
            )

        header_box.html(
            f"""
            <div class="studio-header" style="flex-direction: column; align-items: stretch; gap: 10px;">
                <div style="display: flex; justify-content: space-between; align-items: center; width: 100%;">
                    <div class="studio-title">
                        <span class="live-indicator"></span>
                        <span>Live Hand-Landmark Camera Feed</span>
                    </div>
                    <span class="studio-hint">Click <strong>START</strong> below to activate camera</span>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.08);">
                    <span class="studio-hint">{status_html}</span>
                    <span class="studio-hint" style="color: #facc15;">Flexion Count: <strong>{stats["count"]}</strong></span>
                </div>
            </div>
            """
        )

    render_studio_header()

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

    st.html(
        """
        <div class="calibration-strip">
            <div class="calib-item">📏 <strong>Distance:</strong> 50–60 cm from lens</div>
            <div class="calib-item">💡 <strong>Lighting:</strong> Bright, front-facing light</div>
            <div class="calib-item">🖐️ <strong>Position:</strong> Keep full palm inside frame</div>
        </div>
        """
    )

    score_box = st.empty()

    def sync_session_history(stats):
        sid = stats.get("session_id")
        if not sid:
            return
        history = st.session_state.setdefault("flexion_session_history", [])
        for entry in history:
            if entry["session_id"] == sid:
                entry["count"] = stats.get("count", 0)
                entry["duration"] = stats.get("elapsed", 0)
                return
        history.append(
            {
                "session_id": sid,
                "count": stats.get("count", 0),
                "duration": stats.get("elapsed", 0),
            }
        )

    def render_score_summary():
        history = st.session_state.setdefault("flexion_session_history", [])
        cell_style = "padding: 8px 12px; border: 1px solid rgba(255,255,255,0.16);"

        if history:
            rows_html = ""
            for idx, entry in enumerate(history, start=1):
                rows_html += f"""
                <tr>
                    <td style="{cell_style}"><strong>{idx}</strong></td>
                    <td style="{cell_style}">{entry["count"]}</td>
                    <td style="{cell_style}">{entry["duration"]}s</td>
                </tr>
                """
            total_reps = sum(s["count"] for s in history)
            best_reps = max(s["count"] for s in history)
        else:
            rows_html = f"""
            <tr>
                <td style="{cell_style}"><strong>1</strong></td>
                <td style="{cell_style}">0</td>
                <td style="{cell_style}">0s</td>
            </tr>
            """
            total_reps = 0
            best_reps = 0

        score_box.html(
            f"""
            <div class="studio-header" style="margin-top: 0.75rem; flex-direction: column; align-items: stretch; gap: 10px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span class="studio-hint" style="color: #facc15;">🏆 Best Reps: <strong>{best_reps}</strong></span>
                    <span class="studio-hint" style="color: #38bdf8;">📊 Session Count: <strong>{len(history)}</strong></span>
                </div>
                <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 0.92rem; color: #f8fafc;">
                    <thead>
                        <tr style="background: rgba(255,255,255,0.05); color: #cbd5e1;">
                            <th style="{cell_style}">session</th>
                            <th style="{cell_style}">reps</th>
                            <th style="{cell_style}">duration</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows_html}
                        <tr style="background: rgba(56, 189, 248, 0.08);">
                            <td style="{cell_style}"><strong>Total Reps</strong></td>
                            <td colspan="2" style="{cell_style} color: #38bdf8;"><strong>{total_reps}</strong></td>
                        </tr>
                    </tbody>
                </table>
            </div>
            """
        )

    render_score_summary()

    def try_save_completed_session(stats, fallback_duration=0, ):
        sid = stats.get("session_id")
        if not sid or sid in st.session_state.flexion_saved_sessions:
            return

        duration_seconds = int(stats.get("elapsed") or fallback_duration)
        session_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        patient_id = st.session_state.get("patient_info", {}).get("patient_id")

        st.session_state.flexion_saved_sessions.add(sid)

        if patient_id is not None:
            saved = save_session(
                patient_id=patient_id,
                exercise_id=EXERCISE_ID,
                hand_side=HAND_SIDE,
                duration_seconds=duration_seconds,
                date=session_date,
            )
            if saved:
                st.success(
                    f"Session saved! Duration: {duration_seconds}s • Reps: {stats.get('count', 0)}"
                )

                save_flexion(saved, stats.get('count'))


            else:
                st.error("Could not save session to the database.")
        else:
            st.warning("Session finished, but patient_id was not found in session state.")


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

# Track session start when camera starts playing
if ctx.state.playing and not st.session_state.flexion_session_active:
    st.session_state.flexion_session_active = True
    st.session_state.flexion_session_start_wall = time.time()

# Update header and score table live while camera is running; stops cleanly when you click STOP
while ctx.state.playing:
    if ctx.video_processor:
        stats = ctx.video_processor.get_values()
        st.session_state.flexion_last_stats = stats
        sync_session_history(stats)
        render_studio_header()
        render_score_summary()

        # Save once if the countdown reaches 0 while still playing
        if stats.get("finished"):
            try_save_completed_session(stats, )
    time.sleep(0.5)

# Save session if user clicked STOP before the timer hit 0
if not ctx.state.playing and st.session_state.flexion_session_active:
    elapsed_wall = 0
    if st.session_state.flexion_session_start_wall is not None:
        elapsed_wall = int(round(time.time() - st.session_state.flexion_session_start_wall))

    st.session_state.flexion_session_active = False
    st.session_state.flexion_session_start_wall = None

    try_save_completed_session(
        st.session_state.flexion_last_stats,
        fallback_duration=elapsed_wall,
    )