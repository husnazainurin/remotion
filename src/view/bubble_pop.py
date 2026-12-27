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
from database.patients import save_bubble_score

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
        @keyframes finishCardPop {
            0% { transform: translateY(10px) scale(0.97); opacity: 0; }
            100% { transform: translateY(0) scale(1); opacity: 1; }
        }
        .finish-card {
            margin-top: 16px;
            padding: 22px 24px;
            border-radius: 16px;
            background: linear-gradient(135deg, rgba(16, 185, 129, 0.16), rgba(56, 189, 248, 0.12));
            border: 1px solid rgba(52, 211, 153, 0.4);
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.25);
            animation: finishCardPop 0.4s ease-out;
        }
        .finish-stats {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 12px;
            margin-top: 16px;
        }
        .finish-stat {
            background: rgba(15, 23, 42, 0.55);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 12px;
            padding: 12px;
            text-align: center;
        }
        .finish-stat-label {
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #94a3b8;
        }
        .finish-stat-value {
            font-size: 1.35rem;
            font-weight: 800;
            margin-top: 4px;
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

    result_box = st.empty()

    def render_finish_card(username: str, score: int, pops: int, duration_seconds: int):
        result_box.html(
            f"""
            <div class="finish-card">
                <div style="display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;">
                    <div>
                        <div style="font-size: 0.78rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; color: #6ee7b7;">
                            ✅ Progress Saved
                        </div>
                        <h3 style="margin: 4px 0 2px 0; color: #f8fafc;">Great job, {username}!</h3>
                        <p style="margin: 0; font-size: 0.9rem; color: #cbd5e1;">
                            You completed your Bubble Pop session. Click <strong>START</strong> whenever you're ready for another round.
                        </p>
                    </div>
                </div>

                <div class="finish-stats">
                    <div class="finish-stat">
                        <div class="finish-stat-label">Final Score</div>
                        <div class="finish-stat-value" style="color: #facc15;">{score}</div>
                    </div>
                    <div class="finish-stat">
                        <div class="finish-stat-label">Bubbles Popped</div>
                        <div class="finish-stat-value" style="color: #38bdf8;">{pops}</div>
                    </div>
                    <div class="finish-stat">
                        <div class="finish-stat-label">Duration</div>
                        <div class="finish-stat-value" style="color: #4ade80;">{duration_seconds}s</div>
                    </div>
                </div>
            </div>
            """
        )

    def try_save_completed_session(stats, fallback_duration=0):
        sid = stats.get("session_id")
        if not sid or sid in st.session_state.bubble_saved_sessions:
            return

        duration_seconds = int(stats.get("elapsed") or fallback_duration)
        score = int(stats.get("score", 0))
        pops = int(stats.get("reps", 0))

        # Retrieve username from the logged-in user stored by logIn.py
        current_user = st.session_state.get("user") or {}
        username = current_user.get("username")

        st.session_state.bubble_saved_sessions.add(sid)

        if username:
            try:
                save_bubble_score(username=username, score=score)
                render_finish_card(username, score, pops, duration_seconds)
                st.balloons()
            except Exception as e:
                result_box.error(f"Could not save session to the database: {e}")
        else:
            result_box.warning("Session finished, but username was not found in `st.session_state['user']`.")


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
    result_box.empty()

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