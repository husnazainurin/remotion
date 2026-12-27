import sys
import threading
import time
from pathlib import Path

import cv2
import streamlit as st
from streamlit_webrtc import VideoProcessorBase, webrtc_streamer
from datetime import datetime

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from assets.model.landmarker import HandLandmarkerProcessor
from assets.model.opposition_recognizer import OppositionGestureProcessor
from database.patients import save_session, save_opposition
from services.permissions import PATIENT, require_role


user = require_role([PATIENT])

st.set_page_config(
    page_title="Thumb Opposition | ReMOTION",
    layout="wide",
)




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

EXERCISE_DURATION = 30  # Change to 60 for 1 minute
GESTURE_SEQUENCE = ["Index", "Middle", "Ring", "Pinky"]

KAPANDJI_SCORES = {
    "Index": 3,
    "Middle": 4,
    "Ring": 5,
    "Pinky": 6,
}
MAX_KAPANDJI = max(KAPANDJI_SCORES.values())

if "last_stats" not in st.session_state:
    st.session_state.last_stats = {
        "remaining": EXERCISE_DURATION,
        "cycles": 0,
        "next": GESTURE_SEQUENCE[0],
        "counts": {"Index": 0, "Middle": 0, "Ring": 0, "Pinky": 0},
        "peak_score": 0,
        "average_score":0.0,
    }

if"session_history" not in st.session_state:
        st.session_state.session_history = []



st.html(
    """
    <div class="exercise-hero">
        <div class="exercise-hero-content">
            <div>
                <span class="module-pill">Full-Hand Coordination &amp; Dexterity</span>
                <h1>Thumb Opposition Exercise</h1>
                <p>Touch the tip of your thumb to each fingertip in sequence—index, middle, ring, and pinky finger—continuously for 1 minute.</p>
            </div>
        </div>
    </div>
    """
)

camera_col, guide_col = st.columns([7, 5], gap="large")

with camera_col:
    header_box = st.empty()

    def render_studio_header():
        stats = st.session_state.last_stats
        c = stats["counts"]

        timer_html = (
            f'⏱️ Time: <strong>{stats["remaining"]}s</strong> &nbsp;|&nbsp; '
            f'🔄 Cycles: <strong>{stats["cycles"]}</strong> &nbsp;|&nbsp; '
            f'👉 Next: <strong>{stats["next"]}</strong>'
            if stats["remaining"] > 0
            else f'✅ <strong>TIME\'S UP!</strong> &nbsp;|&nbsp; 🔄 Total Cycles: <strong>{stats["cycles"]}</strong>'
        )

        counts_html = (
            f'Idx: <strong>{c["Index"]}</strong> &nbsp;·&nbsp; '
            f'Mid: <strong>{c["Middle"]}</strong> &nbsp;·&nbsp; '
            f'Ring: <strong>{c["Ring"]}</strong> &nbsp;·&nbsp; '
            f'Pky: <strong>{c["Pinky"]}</strong>'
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
                    <span class="studio-hint">{timer_html}</span>
                    <span class="studio-hint" style="color: #facc15;">{counts_html}</span>
                </div>
            </div>
            """
        )

    render_studio_header()

    @st.cache_resource
    def get_processor():
        landmarker = HandLandmarkerProcessor()
        classifier = OppositionGestureProcessor(confidence_threshold=0.99)
        return landmarker, classifier

    class VideoProcessor(VideoProcessorBase):
        def __init__(self):
            self.landmarker, self.classifier = get_processor()
            self.lock = threading.Lock()
            self.session_id = str(time.time())

            self.start_time = None
            self.remaining = EXERCISE_DURATION
            self.counts = {"Index": 0, "Middle": 0, "Ring": 0, "Pinky": 0}
            self.cycle_peaks = []
            self.current_cycle_max = 0
            self.peak_score = 0
            self.cycles = 0
            self.step = 0

            self.candidate_gesture = None
            self.candidate_frames = 0
            self.active_gesture = None

        def get_stats(self):
            with self.lock:
                if self.cycles > 0:
                    effective_cycles = self.cycles
                    average_score = round(sum(self.cycle_peaks) / self.cycles, 2)
                elif self.peak_score > 0:
                    effective_cycles = 1 if self.remaining == 0 else 0
                    average_score = round(float(self.peak_score), 2)
                else:
                    effective_cycles = 0
                    average_score = 0.0

                recovery_percentage = (
                    round((average_score / 6 ) * 100, 1)
                )

                return {
                    "session_id": self.session_id,
                    "remaining": self.remaining,
                    "cycles": effective_cycles,
                    "next": GESTURE_SEQUENCE[self.step],
                    "counts": dict(self.counts),
                    "peak_score": self.peak_score,
                    "average_score": average_score,
                    "recovery_percentage": recovery_percentage,
                }

        def recv(self, frame):
            img = frame.to_ndarray(format="bgr24")
    
            annotated_frame, result = self.landmarker.process_frame(img)

            #Start timer on first frame and count down
            now = time.time()
            with self.lock:
                if self.start_time is None:
                    self.start_time = now
                self.remaining = max(0, int(EXERCISE_DURATION - (now - self.start_time)))
                time_left = self.remaining

            #Initialize defaults so frames without a hand never crash
            display_text = "No hand"
            text_color = (0, 0, 255)
            raw_gesture = None

            if result and result.hand_landmarks:
                gesture_name, confidence = self.classifier.predict(result.hand_landmarks[0])
                if gesture_name == "Uncertain":
                    display_text = f"Uncertain ({confidence * 100:.1f}%)"
                    text_color = (0, 165, 255)
                elif gesture_name:
                    display_text = f"{gesture_name} ({confidence * 100:.1f}%)"
                    text_color = (0, 255, 0)
                    for g in GESTURE_SEQUENCE:
                        if g.lower() in gesture_name.lower():
                            raw_gesture = g
                            break

            #Debounce and count gestures + cycles while timer is active
            if time_left > 0:
                with self.lock:
                    if raw_gesture == self.candidate_gesture:
                        self.candidate_frames += 1
                    else:
                        self.candidate_gesture = raw_gesture
                        self.candidate_frames = 1

                    if self.candidate_frames >= 3 and raw_gesture != self.active_gesture:
                        self.active_gesture = raw_gesture
                        if raw_gesture is not None:
                            self.counts[raw_gesture] += 1
                            score = KAPANDJI_SCORES[raw_gesture]
                            self.peak_score = max(self.peak_score, score)

                            if raw_gesture == GESTURE_SEQUENCE[self.step]:
                                self.current_cycle_max = max(self.current_cycle_max, score)
                                self.step += 1
                                if self.step == 4:
                                    self.cycles += 1
                                    self.cycle_peaks.append(self.current_cycle_max)
                                    self.current_cycle_max = 0
                                    self.step = 0
                            elif raw_gesture == "Index":
                                self.step = 1
                                self.current_cycle_max = score

            #Draw hand detection label on video frame
            cv2.putText(
                annotated_frame,
                display_text,
                (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                text_color,
                2,
                cv2.LINE_AA,
            )

            return frame.from_ndarray(annotated_frame, format="bgr24")

    ctx = webrtc_streamer(
        key="hand_tracking_v4",
        video_processor_factory=VideoProcessor,
        media_stream_constraints={
            "video": True,
            "audio": False,
        },
        async_processing=True,
    )

    st.html(
        """
        <div class="calibration-strip">
            <div class="calib-item">📏 <strong>Distance:</strong> 40–60 cm from lens</div>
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
        history =st.session_state.setdefault("session_history", [])
        for entry in history:
            if entry["session_id"] == sid:
                entry["counts"] = dict(stats["counts"])
                entry["peak_score"] = stats.get("peak_score", 0)
                entry["average_score"] = stats.get("average_score", 0.0)
                return
        history.append(
            {
                "session_id": sid,
                "counts": dict(stats["counts"]),
                "peak_score": stats.get("peak_score", 0),
                "average_score": stats.get("average_score", 0.0),
            }
        )

    def render_score_summary():
        history = st.session_state.setdefault("session_history", [])
        cell_style = "padding: 8px 12px; border: 1px solid rgba(255,255,255,0.16);"

        if history:
            rows_html = ""
            for idx, entry in enumerate(history, start=1):
                c = entry["counts"]
                rows_html += f"""
                <tr>
                    <td style="{cell_style}"><strong>{idx}</strong></td>
                    <td style="{cell_style}">{c["Index"]}</td>
                    <td style="{cell_style}">{c["Middle"]}</td>
                    <td style="{cell_style}">{c["Ring"]}</td>
                    <td style="{cell_style}">{c["Pinky"]}</td>
                </tr>
                """
            overall_avg = round(
                sum(s["average_score"] for s in history) / len(history), 2
            )
            overall_peak = max(s["peak_score"] for s in history)
        else:
            rows_html = f"""
            <tr>
                <td style="{cell_style}"><strong>1</strong></td>
                <td style="{cell_style}">0</td>
                <td style="{cell_style}">0</td>
                <td style="{cell_style}">0</td>
                <td style="{cell_style}">0</td>
            </tr>
            """
            overall_avg = 0.0
            overall_peak = 0

        recovery_pct = (
            round((overall_avg / 6) * 100, 1)
        )

        score_box.html(
            f"""
            <div class="studio-header" style="margin-top: 0.75rem; flex-direction: column; align-items: stretch; gap: 10px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span class="studio-hint" style="color: #facc15;">🏆 Peak Score (MKITO): <strong>{overall_peak} / {MAX_KAPANDJI}</strong></span>
                    <span class="studio-hint" style="color: #38bdf8;">📊 Session Count: <strong>{len(history)}</strong></span>
                </div>
                <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 0.92rem; color: #f8fafc;">
                    <thead>
                        <tr style="background: rgba(255,255,255,0.05); color: #cbd5e1;">
                            <th style="{cell_style}">session</th>
                            <th style="{cell_style}">index</th>
                            <th style="{cell_style}">middle</th>
                            <th style="{cell_style}">ring</th>
                            <th style="{cell_style}">pinky</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows_html}
                        <tr style="background: rgba(56, 189, 248, 0.08);">
                            <td style="{cell_style}"><strong>Average score</strong></td>
                            <td colspan="4" style="{cell_style} color: #38bdf8;"><strong>{overall_avg}</strong></td>
                        </tr>
                        <tr style="background: rgba(52, 211, 153, 0.08);">
                            <td style="{cell_style}"><strong>Recovery percentage</strong></td>
                            <td colspan="4" style="{cell_style} color: #34d399;"><strong>{recovery_pct}%</strong></td>
                        </tr>
                    </tbody>
                </table>
            </div>
            """
        )
        return history

    history = render_score_summary()

    save_btn = st.button('Save Sessions', key = 'save_btn', width = 'stretch')

    if save_btn:

        for session in history:
            session_id = save_session(
                patient_id = st.session_state['patient_info']['patient_id'], 
                exercise_id = 2, 
                hand_side = 'right', 
                duration_seconds = 30, 
                date = datetime.now()
                )

            save_opposition(session_id = session_id, 
                index_count= session['counts']['Index'],
                middle_count= session['counts']['Middle'],
                ring_count= session['counts']['Ring'],
                pinky_count= session['counts']['Pinky'],
                avg_score= session['average_score']
            )

            st.success('Successfully saved you sessions!')

            st.session_state.pop("session_history", None)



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
                        <strong>Thumb to Index Finger</strong>
                        <span>Start with an open palm facing the camera, then touch the tip of your thumb to the tip of your index finger.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">2</div>
                    <div class="step-text">
                        <strong>Thumb to Middle Finger</strong>
                        <span>Release back slightly and touch the tip of your thumb to the tip of your middle finger.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">3</div>
                    <div class="step-text">
                        <strong>Thumb to Ring Finger</strong>
                        <span>Move smoothly to touch the tip of your thumb to the tip of your ring finger.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">4</div>
                    <div class="step-text">
                        <strong>Thumb to Pinky Finger</strong>
                        <span>Touch the tip of your thumb to the tip of your pinky finger, open your palm, and repeat the cycle for <strong>1 minute</strong>.</span>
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

#Update header live while camera is running; stops cleanly when you click STOP
while ctx.state.playing:
    if ctx.video_processor:
        stats = ctx.video_processor.get_stats()
        st.session_state.last_stats = stats
        sync_session_history(stats)
        render_studio_header()
        render_score_summary()
    time.sleep(0.5)