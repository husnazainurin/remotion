import sys
import time
from datetime import datetime
from pathlib import Path
import streamlit.components.v1 as components

import cv2
import streamlit as st
from streamlit_webrtc import webrtc_streamer

st.set_page_config(
    page_title="Bubble Pop Opposition | ReMOTION",
    layout="wide",
)

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.services.bubble_pop_processor import BubblePopVideoProcessor
from src.services.permissions import PATIENT, require_role
from database.patients import save_session

# Role authentication
user = require_role([PATIENT])


class MirroredBubblePopProcessor(BubblePopVideoProcessor):
    """Mirrors the incoming webcam frame before processing so HUD text remains un-mirrored."""

    def recv(self, frame):
        img = frame.to_ndarray(format="bgr24")
        img = cv2.flip(img, 1)
        mirrored_frame = frame.from_ndarray(img, format="bgr24")
        return super().recv(mirrored_frame)


def load_css(file_name: str):
    css_path = ROOT_DIR / "css" / file_name
    if css_path.exists():
        st.html(f"<style>{css_path.read_text(encoding='utf-8')}</style>")


load_css("profile.css")
load_css("exercise.css")


def render_game_audio(pop_count: int, is_playing: bool, muted: bool = False):
    """
    Plays a synthesized bubble 'POP!' SFX whenever pop_count increases,
    and runs a gentle royalty-free Web Audio synth loop while playing.
    """
    components.html(
        f"""
        <script>
        (function() {{
            const popCount = {pop_count};
            const isPlaying = {"true" if is_playing else "false"};
            const muted = {"true" if muted else "false"};

            // Persist AudioContext & last pop count on parent window across Streamlit updates
            const win = window.parent;
            if (!win._remotionAudioCtx) {{
                const AudioCtx = win.AudioContext || win.webkitAudioContext;
                if (AudioCtx) {{
                    win._remotionAudioCtx = new AudioCtx();
                }}
            }}
            const ctx = win._remotionAudioCtx;
            if (!ctx) return;

            if (ctx.state === "suspended" && isPlaying && !muted) {{
                ctx.resume().catch(() => {{}});
            }}

            // 1. Bubble POP Sound Effect (triggered on new pop)
            if (win._lastPopCount === undefined) {{
                win._lastPopCount = popCount;
            }}
            if (popCount > win._lastPopCount && !muted) {{
                const now = ctx.currentTime;
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();

                // Quick upward pitch chirp = classic cartoon bubble pop
                osc.type = "sine";
                osc.frequency.setValueAtTime(320, now);
                osc.frequency.exponentialRampToValueAtTime(980, now + 0.09);

                gain.gain.setValueAtTime(0.35, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.11);

                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start(now);
                osc.stop(now + 0.12);
            }}
            win._lastPopCount = popCount;

            // 2. Gentle Royalty-Free Background Loop (Pentatonic Marimba Plucks)
            if (isPlaying && !muted) {{
                if (!win._remotionBgmInterval) {{
                    // C Major Pentatonic notes (Hz) - uplifting & calm for rehab
                    const notes = [261.63, 293.66, 329.63, 392.00, 440.00, 523.25, 392.00, 329.63];
                    let step = 0;

                    win._remotionBgmInterval = win.setInterval(() => {{
                        if (!win._remotionAudioCtx || win._remotionAudioCtx.state !== "running") return;
                        const t = win._remotionAudioCtx.currentTime;
                        const osc = win._remotionAudioCtx.createOscillator();
                        const gain = win._remotionAudioCtx.createGain();

                        osc.type = "triangle";
                        osc.frequency.setValueAtTime(notes[step % notes.length], t);

                        gain.gain.setValueAtTime(0.045, t); // Soft background volume
                        gain.gain.exponentialRampToValueAtTime(0.0008, t + 0.35);

                        osc.connect(gain);
                        gain.connect(win._remotionAudioCtx.destination);
                        osc.start(t);
                        osc.stop(t + 0.36);
                        step++;
                    }}, 420);
                }}
            }} else {{
                if (win._remotionBgmInterval) {{
                    win.clearInterval(win._remotionBgmInterval);
                    win._remotionBgmInterval = null;
                }}
            }}
        }})();
        </script>
        """,
        height=0,
        width=0,
    )


st.html(
    """
    <style>
        iframe[title*="webrtc"] {
            min-height: 60px !important;
        }
    </style>
    """
)

EXERCISE_ID = 2  # Set to your Thumb Opposition exercise_id in DB
HAND_SIDE = "right"
GAME_DURATION = 60

if "bubble_last_stats" not in st.session_state:
    st.session_state.bubble_last_stats = {
        "session_id": None,
        "remaining": GAME_DURATION,
        "elapsed": 0,
        "score": 0,
        "reps": 0,
        "state": "OPPOSE",
        "target": "Waiting...",
        "finished": False,
    }

if "bubble_saved_sessions" not in st.session_state:
    st.session_state.bubble_saved_sessions = set()

if "bubble_session_active" not in st.session_state:
    st.session_state.bubble_session_active = False

if "bubble_session_start_wall" not in st.session_state:
    st.session_state.bubble_session_start_wall = None


st.html(
    """
    <div class="exercise-hero">
        <div class="exercise-hero-content">
            <div>
                <span class="module-pill">Thumb Opposition &amp; Reposition Game</span>
                <h1>Color-Coded Bubble Pop</h1>
                <p>Touch your thumb to the matching fingertip color to pop each bubble, then open your thumb wide to spawn the next target.</p>
            </div>
        </div>
    </div>
    """
)

camera_col, guide_col = st.columns([7, 5], gap="large")

with camera_col:
    header_box = st.empty()
    audio_box = st.empty()

    def render_game_header():
        stats = st.session_state.bubble_last_stats
        header_box.html(
            f"""
            <div class="studio-header" style="flex-direction: column; align-items: stretch; gap: 10px;">
                <div style="display: flex; justify-content: space-between; align-items: center; width: 100%;">
                    <div class="studio-title">
                        <span class="live-indicator"></span>
                        <span>Bubble Pop Arena</span>
                    </div>
                    <span class="studio-hint" style="color: #facc15;">🏆 Score: <strong>{stats["score"]}</strong></span>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.08);">
                    <span class="studio-hint">
                        ⏱️ Time: <strong>{stats["remaining"]}s</strong> &nbsp;|&nbsp;
                        🫧 Popped: <strong>{stats["reps"]}</strong>
                    </span>
                    <span class="studio-hint" style="color: #38bdf8;">Target: <strong>{stats["target"]}</strong></span>
                </div>
            </div>
            """
        )

    render_game_header()

    ctx = webrtc_streamer(
        key="bubble_pop_game",
        video_processor_factory=lambda: MirroredBubblePopProcessor(duration=GAME_DURATION),
        media_stream_constraints={
            "video": {
                "width": {"ideal": 1280},
                "height": {"ideal": 720},
            },
            "audio": False,
        },
        async_processing=True,
    )

    def try_save_completed_session(stats, fallback_duration=0):
        sid = stats.get("session_id")
        if not sid or sid in st.session_state.bubble_saved_sessions:
            return

        duration_seconds = int(stats.get("elapsed") or fallback_duration)
        session_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        patient_id = st.session_state.get("patient_info", {}).get("patient_id")

        st.session_state.bubble_saved_sessions.add(sid)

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
                    f"Session saved! Score: {stats.get('score', 0)} • "
                    f"Bubbles Popped: {stats.get('reps', 0)}"
                )
            else:
                st.error("Could not save session to the database.")
        else:
            st.warning("Session finished, but patient_id was not found in session state.")


with guide_col:

    mute_audio = st.toggle("🔇 Mute Game Audio", value=False)
    st.html(
        """
        <div class="guide-card">
            <div class="info-card-header">
                <span class="info-icon info-icon-primary">🫧</span>
                <div>
                    <h4>Color Code &amp; Rules</h4>
                    <span class="info-subtitle">Match each bubble color with the right finger</span>
                </div>
            </div>

            <div class="step-list">
                <div class="step-item">
                    <div class="step-num" style="background: #facc15; color: #0f172a;">1</div>
                    <div class="step-text">
                        <strong>Yellow Bubble → Thumb to Index Finger</strong>
                        <span>Touch thumb tip cleanly to your index fingertip.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num" style="background: #38bdf8; color: #0f172a;">2</div>
                    <div class="step-text">
                        <strong>Sky Blue Bubble → Thumb to Middle Finger</strong>
                        <span>Touch thumb tip cleanly to your middle fingertip.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num" style="background: #4ade80; color: #0f172a;">3</div>
                    <div class="step-text">
                        <strong>Green Bubble → Thumb to Ring Finger</strong>
                        <span>Touch thumb tip cleanly to your ring fingertip.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num" style="background: #f472b6; color: #0f172a;">4</div>
                    <div class="step-text">
                        <strong>Pink Bubble → Thumb to Pinky Finger</strong>
                        <span>Touch thumb tip cleanly to your pinky fingertip, then open wide (Untouched) to spawn the next bubble.</span>
                    </div>
                </div>
            </div>
        </div>
        """
    )

# Track session start
if ctx.state.playing and not st.session_state.bubble_session_active:
    st.session_state.bubble_session_active = True
    st.session_state.bubble_session_start_wall = time.time()

while ctx.state.playing:
    if ctx.video_processor:
        stats = ctx.video_processor.get_values()
        st.session_state.bubble_last_stats = stats
        render_game_header()

        with audio_box:
            render_game_audio(
                pop_count=stats.get("reps", 0),
                is_playing=not stats.get("finished", False),
                muted=mute_audio,
            )

        if stats.get("finished"):
            try_save_completed_session(stats)
    time.sleep(0.3)

with audio_box:
    render_game_audio(pop_count=0, is_playing=False, muted=True)

if not ctx.state.playing and st.session_state.bubble_session_active:
    elapsed_wall = 0
    if st.session_state.bubble_session_start_wall is not None:
        elapsed_wall = int(round(time.time() - st.session_state.bubble_session_start_wall))

    st.session_state.bubble_session_active = False
    st.session_state.bubble_session_start_wall = None

    try_save_completed_session(
        st.session_state.bubble_last_stats,
        fallback_duration=elapsed_wall,
    )