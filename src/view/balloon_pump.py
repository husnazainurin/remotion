import sys
import time
from datetime import datetime
from pathlib import Path
import cv2

import streamlit as st
from streamlit_webrtc import webrtc_streamer
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Balloon Pump Challenge | ReMOTION",
    layout="wide",
)

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.services.video_processor import FlexionVideoProcessor
from src.services.permissions import PATIENT, require_role
from database.patients import save_balloon_score

user = require_role([PATIENT])


class BalloonFlexionProcessor(FlexionVideoProcessor):
    """Wraps FlexionVideoProcessor without modifying video_processor.py."""

    def _draw_balloon_overlay(self, img):
        h, w = img.shape[:2]
        pumps_to_pop = PUMPS_TO_POP
        palette = [
            (68, 68, 239),   # Ruby (BGR)
            (248, 189, 56),  # Cyan
            (247, 85, 168),  # Violet
            (94, 197, 34),   # Emerald
            (11, 158, 245),  # Gold
        ]

        with self._lock:
            count = self.count

        popped = count // pumps_to_pop
        current_pumps = count % pumps_to_pop
        just_popped = count > 0 and current_pumps == 0
        display_pumps = pumps_to_pop if just_popped else current_pumps

        color_idx = (popped - 1 if just_popped else popped) % len(palette)
        color = palette[color_idx]

        # Position balloon in the upper-right area of the video frame
        bx = int(w * 0.80)
        by = int(h * 0.42)
        max_radius = int(min(w, h) * 0.16)
        min_radius = int(max_radius * 0.35)
        radius = int(min_radius + (max_radius - min_radius) * (display_pumps / pumps_to_pop))

        # Outer goal ring
        cv2.circle(img, (bx, by), max_radius, (220, 220, 220), 2)

        if just_popped:
            cv2.circle(img, (bx, by), max_radius + 14, color, 4)
            cv2.putText(
                img,
                f"POP! +{POP_BONUS_POINTS}",
                (bx - 65, by + 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.85,
                (255, 255, 255),
                3,
            )
        else:
            # Balloon string
            cv2.line(img, (bx, by + radius), (bx, by + radius + 55), (203, 213, 225), 2)

            # Translucent balloon fill + solid border
            overlay = img.copy()
            cv2.circle(overlay, (bx, by), radius, color, -1)
            cv2.addWeighted(overlay, 0.72, img, 0.28, 0, img)
            cv2.circle(img, (bx, by), radius, (255, 255, 255), 2)

            # Pump progress label inside balloon
            label = f"{display_pumps}/{pumps_to_pop}"
            ts = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)[0]
            cv2.putText(
                img,
                label,
                (bx - ts[0] // 2, by + ts[1] // 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2,
            )

    def recv(self, frame):
        # Run the original FlexionVideoProcessor logic untouched
        out_frame = super().recv(frame)
        img = out_frame.to_ndarray(format="bgr24")
        self._draw_balloon_overlay(img)
        return out_frame.from_ndarray(img, format="bgr24")


def load_css(file_name):
    css_path = ROOT_DIR / "css" / file_name
    if css_path.exists():
        st.html(f"<style>{css_path.read_text(encoding='utf-8')}</style>")


load_css("profile.css")
load_css("exercise.css")


def render_balloon_audio(pumps_total: int, balloons_popped: int, is_playing: bool, muted: bool = False):
    """
    Plays a synthesized air-pump swoosh on every completed pump, a celebratory
    pop burst when the balloon pops, and a gentle royalty-free synth loop.
    """
    components.html(
        f"""
        <script>
        (function() {{
            const pumpsTotal = {pumps_total};
            const balloonsPopped = {balloons_popped};
            const isPlaying = {"true" if is_playing else "false"};
            const muted = {"true" if muted else "false"};

            const win = window.parent;
            if (!win._remotionBalloonAudioCtx) {{
                const AudioCtx = win.AudioContext || win.webkitAudioContext;
                if (AudioCtx) {{
                    win._remotionBalloonAudioCtx = new AudioCtx();
                }}
            }}
            const ctx = win._remotionBalloonAudioCtx;
            if (!ctx) return;

            if (ctx.state === "suspended" && isPlaying && !muted) {{
                ctx.resume().catch(() => {{}});
            }}

            if (win._lastPumpsTotal === undefined) win._lastPumpsTotal = pumpsTotal;
            if (win._lastBalloonsPopped === undefined) win._lastBalloonsPopped = balloonsPopped;

            // 1. Celebratory POP sound + chime when balloon reaches 5/5 pumps
            if (balloonsPopped > win._lastBalloonsPopped && !muted) {{
                const now = ctx.currentTime;

                // Pop snap
                const popOsc = ctx.createOscillator();
                const popGain = ctx.createGain();
                popOsc.type = "sine";
                popOsc.frequency.setValueAtTime(300, now);
                popOsc.frequency.exponentialRampToValueAtTime(950, now + 0.08);
                popGain.gain.setValueAtTime(0.35, now);
                popGain.gain.exponentialRampToValueAtTime(0.001, now + 0.10);
                popOsc.connect(popGain);
                popGain.connect(ctx.destination);
                popOsc.start(now);
                popOsc.stop(now + 0.11);

                // Bonus arpeggio chime
                const notes = [523.25, 659.25, 783.99, 1046.50];
                notes.forEach((freq, idx) => {{
                    const osc = ctx.createOscillator();
                    const gain = ctx.createGain();
                    osc.type = "triangle";
                    osc.frequency.setValueAtTime(freq, now + 0.06 + idx * 0.05);
                    gain.gain.setValueAtTime(0.22, now + 0.06 + idx * 0.05);
                    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.06 + idx * 0.05 + 0.18);
                    osc.connect(gain);
                    gain.connect(ctx.destination);
                    osc.start(now + 0.06 + idx * 0.05);
                    osc.stop(now + 0.06 + idx * 0.05 + 0.19);
                }});
            }} else if (pumpsTotal > win._lastPumpsTotal && !muted) {{
                // 2. Air inflate swoosh on each single pump
                const now = ctx.currentTime;
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = "sine";
                osc.frequency.setValueAtTime(180, now);
                osc.frequency.exponentialRampToValueAtTime(420, now + 0.14);
                gain.gain.setValueAtTime(0.25, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start(now);
                osc.stop(now + 0.16);
            }}

            win._lastPumpsTotal = pumpsTotal;
            win._lastBalloonsPopped = balloonsPopped;

            // 3. Gentle Royalty-Free Background Loop
            if (isPlaying && !muted) {{
                if (!win._remotionBalloonBgm) {{
                    const notes = [261.63, 329.63, 392.00, 329.63, 293.66, 349.23, 440.00, 349.23];
                    let step = 0;

                    win._remotionBalloonBgm = win.setInterval(() => {{
                        if (!win._remotionBalloonAudioCtx || win._remotionBalloonAudioCtx.state !== "running") return;
                        const t = win._remotionBalloonAudioCtx.currentTime;
                        const osc = win._remotionBalloonAudioCtx.createOscillator();
                        const gain = win._remotionBalloonAudioCtx.createGain();

                        osc.type = "triangle";
                        osc.frequency.setValueAtTime(notes[step % notes.length], t);

                        gain.gain.setValueAtTime(0.04, t);
                        gain.gain.exponentialRampToValueAtTime(0.0008, t + 0.36);

                        osc.connect(gain);
                        gain.connect(win._remotionBalloonAudioCtx.destination);
                        osc.start(t);
                        osc.stop(t + 0.37);
                        step++;
                    }}, 440);
                }}
            }} else {{
                if (win._remotionBalloonBgm) {{
                    win.clearInterval(win._remotionBalloonBgm);
                    win._remotionBalloonBgm = null;
                }}
            }}
        }})();
        </script>
        """,
        height=0,
        width=0,
    )


# Prevent the WebRTC START/STOP bar from ever collapsing to 0px height & add animations
st.html(
    """
    <style>
        iframe[title*="webrtc"] {
            min-height: 60px !important;
        }
        @keyframes circlePopBurst {
            0% { transform: scale(0.75); opacity: 0.3; }
            55% { transform: scale(1.12); opacity: 1; }
            100% { transform: scale(1.0); opacity: 1; }
        }
        .circle-pop-anim {
            transform-origin: center;
            animation: circlePopBurst 0.45s cubic-bezier(0.22, 1, 0.36, 1);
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

# --- Game Configuration ---
EXERCISE_ID = 1
HAND_SIDE = "right"
EXERCISE_DURATION = 60  # seconds
PUMPS_TO_POP = 5        # Number of completed flexion gestures required to reach the goal ring & pop
POINTS_PER_PUMP = 10    # Score awarded per gesture
POP_BONUS_POINTS = 50   # Bonus score awarded each time the balloon pops

BALLOON_PALETTE = [
    {"main": "#ef4444", "glow": "rgba(239, 68, 68, 0.35)", "highlight": "#fca5a5", "name": "Ruby"},
    {"main": "#38bdf8", "glow": "rgba(56, 189, 248, 0.35)", "highlight": "#bae6fd", "name": "Cyan"},
    {"main": "#a855f7", "glow": "rgba(168, 85, 247, 0.35)", "highlight": "#e9d5ff", "name": "Violet"},
    {"main": "#22c55e", "glow": "rgba(34, 197, 94, 0.35)", "highlight": "#bbf7d0", "name": "Emerald"},
    {"main": "#f59e0b", "glow": "rgba(245, 158, 11, 0.35)", "highlight": "#fde68a", "name": "Gold"},
]


def calculate_game_metrics(gesture_count: int) -> dict:
    """Convert raw flexion gesture count into Balloon Pump Challenge game attributes."""
    balloons_popped = gesture_count // PUMPS_TO_POP
    current_pumps = gesture_count % PUMPS_TO_POP
    just_popped = gesture_count > 0 and current_pumps == 0
    score = (gesture_count * POINTS_PER_PUMP) + (balloons_popped * POP_BONUS_POINTS)

    display_pumps = PUMPS_TO_POP if just_popped else current_pumps
    inflation_pct = int((display_pumps / PUMPS_TO_POP) * 100)

    color_idx = (balloons_popped - 1 if just_popped else balloons_popped) % len(BALLOON_PALETTE)
    balloon_color = BALLOON_PALETTE[color_idx]

    return {
        "pumps_total": gesture_count,
        "current_pumps": current_pumps,
        "display_pumps": display_pumps,
        "inflation_pct": inflation_pct,
        "balloons_popped": balloons_popped,
        "score": score,
        "just_popped": just_popped,
        "balloon_color": balloon_color,
    }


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

if "flexion_high_score" not in st.session_state:
    st.session_state.flexion_high_score = 0

if "flexion_saved_sessions" not in st.session_state:
    st.session_state.flexion_saved_sessions = set()

if "flexion_session_active" not in st.session_state:
    st.session_state.flexion_session_active = False

if "flexion_session_start_wall" not in st.session_state:
    st.session_state.flexion_session_start_wall = None


st.html(
    f"""
    <div class="exercise-hero">
        <div class="exercise-hero-content">
            <div>
                <span class="module-pill">Gamified Hand Strengthening • Full-Hand Flexion</span>
                <h1>🎈 Balloon Pump Challenge</h1>
                <p>Each full hand open-and-close gesture expands the circle toward the outer goal ring. Hit <strong>{PUMPS_TO_POP} pumps</strong> to pop it for a <strong>+{POP_BONUS_POINTS} pt bonus</strong>!</p>
            </div>
        </div>
    </div>
    """
)

camera_col, game_col = st.columns([6, 6], gap="large")

with camera_col:
    header_box = st.empty()
    audio_box = st.empty()

    def render_studio_header():
        stats = st.session_state.flexion_last_stats
        game = calculate_game_metrics(stats.get("count", 0))
        state_label = stats["hand_state"].capitalize() if stats["hand_state"] else "Waiting"

        if not stats["started"]:
            status_html = (
                f'⏱️ Time: <strong>{stats["remaining"]}s</strong> &nbsp;|&nbsp; '
                f'✊ Start with a <strong>Closed Fist</strong>'
            )
        elif stats["remaining"] > 0 and not stats["finished"]:
            status_html = (
                f'⏱️ Time: <strong>{stats["remaining"]}s</strong> &nbsp;|&nbsp; '
                f'🖐️ Hand State: <strong>{state_label}</strong>'
            )
        else:
            status_html = (
                f'🏁 <strong>TIME\'S UP!</strong> &nbsp;|&nbsp; '
                f'🎈 Balloons Popped: <strong>{game["balloons_popped"]}</strong>'
            )

        header_box.html(
            f"""
            <div class="studio-header" style="flex-direction: column; align-items: stretch; gap: 10px;">
                <div style="display: flex; justify-content: space-between; align-items: center; width: 100%;">
                    <div class="studio-title">
                        <span class="live-indicator"></span>
                        <span>Live Hand-Landmark Camera</span>
                    </div>
                    <span class="studio-hint">Click <strong>START</strong> below to play</span>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.08);">
                    <span class="studio-hint">{status_html}</span>
                    <span class="studio-hint" style="color: #facc15; font-size: 1rem;">⭐ Score: <strong>{game["score"]} pts</strong></span>
                </div>
            </div>
            """
        )

    render_studio_header()

    ctx = webrtc_streamer(
        key="hand_tracking",
        video_processor_factory=BalloonFlexionProcessor,
        media_stream_constraints={
            "video": {
                "width": {"ideal": 640},
                "height": {"ideal": 480},
            },
            "audio": False,
        },
        async_processing=True,
    )

    result_box = st.empty()

    st.html(
        """
        <div class="calibration-strip">
            <div class="calib-item">📏 <strong>Distance:</strong> 50–60 cm from lens</div>
            <div class="calib-item">💡 <strong>Lighting:</strong> Bright, front-facing light</div>
            <div class="calib-item">🖐️ <strong>Position:</strong> Keep full palm inside frame</div>
        </div>
        """
    )

    def render_finish_card(username: str, score: int, balloons_popped: int, duration_seconds: int):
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
                            You completed your Balloon Pump Challenge. Click <strong>START</strong> whenever you're ready for another round.
                        </p>
                    </div>
                </div>

                <div class="finish-stats">
                    <div class="finish-stat">
                        <div class="finish-stat-label">Final Score</div>
                        <div class="finish-stat-value" style="color: #facc15;">{score} pts</div>
                    </div>
                    <div class="finish-stat">
                        <div class="finish-stat-label">Balloons Popped</div>
                        <div class="finish-stat-value" style="color: #38bdf8;">{balloons_popped}</div>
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
        if not sid or sid in st.session_state.flexion_saved_sessions:
            return

        duration_seconds = int(stats.get("elapsed") or fallback_duration)
        game = calculate_game_metrics(stats.get("count", 0))
        final_score = game["score"]
        balloons_popped = game["balloons_popped"]

        # Retrieve username from the logged-in user stored by logIn.py
        current_user = st.session_state.get("user") or {}
        username = current_user.get("username")

        st.session_state.flexion_saved_sessions.add(sid)

        if username:
            try:
                save_balloon_score(username=username, score=final_score)
                render_finish_card(username, final_score, balloons_popped, duration_seconds)
                st.balloons()
            except Exception as e:
                result_box.error(f"Could not save game score to the database: {e}")
        else:
            result_box.warning("Round finished, but no logged-in user (`st.session_state['user']['username']`) was found.")


with game_col:

    mute_audio = st.toggle("🔇 Mute Sound Effects & Music", value=False)
    balloon_box = st.empty()

    def render_balloon_circle():
        stats = st.session_state.flexion_last_stats
        game = calculate_game_metrics(stats.get("count", 0))

        # Track highest score achieved across rounds in this session
        if game["score"] > st.session_state.flexion_high_score:
            st.session_state.flexion_high_score = game["score"]

        color = game["balloon_color"]
        pumps = game["display_pumps"]
        pct = game["inflation_pct"]

        # Balloon geometry: grows upward from the knot, one step per completed pump
        knot_x, knot_y = 140, 232
        scale = 0.36 + 0.64 * (pumps / PUMPS_TO_POP)
        prev_scale = 0.36 + 0.64 * (max(pumps - 1, 0) / PUMPS_TO_POP)
        body = "M140 232 C104 214 52 172 52 114 C52 62 91 26 140 26 C189 26 228 62 228 114 C228 172 176 214 140 232 Z"
        uid = f"{color['name']}-{game['pumps_total']}"

        styles = f"""
        <style>
            @keyframes grow-{uid} {{
                from {{ transform: scale({prev_scale:.3f}); }}
                to {{ transform: scale({scale:.3f}); }}
            }}
            @keyframes rise-{uid} {{
                0% {{ opacity: 0; transform: translateY(12px); }}
                25% {{ opacity: 1; }}
                100% {{ opacity: 0; transform: translateY(-34px); }}
            }}
            @keyframes sway-{uid} {{
                from {{ transform: rotate(-2.5deg); }}
                to {{ transform: rotate(2.5deg); }}
            }}
        </style>
        """
        string = (
            f'<path d="M{knot_x} 246 C126 260 156 272 138 296" fill="none" '
            f'stroke="#cbd5e1" stroke-width="2" stroke-linecap="round" />'
        )
        knot = f'<path d="M140 230 L129 246 Q140 241 151 246 Z" fill="{color["main"]}" />'

        if game["just_popped"]:
            svg_circle = f"""
            {styles}
            <svg width="280" height="300" viewBox="0 0 280 300" class="circle-pop-anim">
                <!-- Burst rays -->
                <g stroke="{color['highlight']}" stroke-width="5" stroke-linecap="round">
                    <path d="M140 38 V14 M208 62 L228 42 M236 124 H264 M208 188 L228 208 M72 188 L52 208 M44 124 H16 M72 62 L52 42" />
                </g>
                <!-- Torn balloon pieces -->
                <g fill="{color['main']}">
                    <path d="M62 82 q26 -22 40 4 q-18 -2 -22 22 z" />
                    <path d="M184 66 q30 2 30 32 q-12 -16 -34 -8 z" />
                    <path d="M56 156 q4 30 34 30 q-16 -10 -10 -30 z" />
                    <path d="M214 148 q8 28 -22 40 q8 -16 -8 -30 z" />
                </g>
                {knot}{string}
                <text x="140" y="126" text-anchor="middle" fill="#ffffff" font-size="38" font-weight="900" font-family="sans-serif">POP! 💥</text>
                <text x="140" y="156" text-anchor="middle" fill="#facc15" font-size="17" font-weight="800" font-family="sans-serif">+{POINTS_PER_PUMP + POP_BONUS_POINTS} PTS</text>
            </svg>
            """
        else:
            pumps_left = PUMPS_TO_POP - pumps
            label_y = knot_y - int(118 * scale) + 6
            points_float = ""
            if pumps > 0:
                points_float = (
                    f'<text x="236" y="70" text-anchor="middle" fill="#facc15" font-size="24" '
                    f'font-weight="900" font-family="sans-serif" opacity="0" '
                    f'style="animation: rise-{uid} 1.2s ease-out forwards;">+{POINTS_PER_PUMP}</text>'
                )

            svg_circle = f"""
            {styles}
            <svg width="280" height="300" viewBox="0 0 280 300">
                <defs>
                    <radialGradient id="skin-{uid}" cx="35%" cy="30%" r="75%">
                        <stop offset="0%" stop-color="{color['highlight']}" />
                        <stop offset="45%" stop-color="{color['main']}" />
                        <stop offset="100%" stop-color="{color['main']}" stop-opacity="0.82" />
                    </radialGradient>
                </defs>

                <!-- Dashed goal outline (full-size balloon) -->
                <path d="{body}" fill="none" stroke="rgba(255,255,255,0.35)" stroke-width="3" stroke-dasharray="8 6" />

                <g style="transform-origin: {knot_x}px {knot_y}px; animation: sway-{uid} 2.4s ease-in-out infinite alternate;">
                    <g style="transform-origin: {knot_x}px {knot_y}px; transform: scale({scale:.3f});
                              animation: grow-{uid} 0.45s cubic-bezier(0.34, 1.56, 0.64, 1);">
                        <path d="{body}" fill="url(#skin-{uid})" />
                        <!-- Glossy reflection -->
                        <path d="M78 112 C78 80 98 54 124 47" fill="none" stroke="#ffffff" stroke-width="10" stroke-linecap="round" opacity="0.5" />
                        <circle cx="78" cy="132" r="5" fill="#ffffff" opacity="0.5" />
                    </g>
                    <text x="140" y="{label_y}" text-anchor="middle" fill="#ffffff" font-size="18" font-weight="800" font-family="sans-serif">{pct}%</text>
                    {knot}{string}
                </g>
                {points_float}
            </svg>
            """

        balloon_box.html(
            f"""
            <div class="guide-card" style="text-align: center;">
                <div class="info-card-header" style="justify-content: space-between; text-align: left;">
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <span class="info-icon info-icon-primary">🎈</span>
                        <div>
                            <h4>Balloon Expansion Arena</h4>
                            <span class="info-subtitle">Reach the dashed goal ring to pop (+{POINTS_PER_PUMP} pts/pump)</span>
                        </div>
                    </div>
                    <span style="background: rgba(250, 204, 21, 0.15); color: #facc15; padding: 5px 12px; border-radius: 999px; font-weight: 700; font-size: 0.85rem;">
                        Goal: {pumps} / {PUMPS_TO_POP}
                    </span>
                </div>

                <!-- Game Scoreboard Cards -->
                <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; text-align: center;">
                    <div style="background: rgba(255,255,255,0.04); padding: 10px 8px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.08);">
                        <div style="font-size: 0.72rem; color: #94a3b8; text-transform: uppercase;">Score</div>
                        <div style="font-size: 1.25rem; font-weight: 800; color: #facc15;">{game["score"]}</div>
                    </div>
                    <div style="background: rgba(255,255,255,0.04); padding: 10px 8px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.08);">
                        <div style="font-size: 0.72rem; color: #94a3b8; text-transform: uppercase;">Popped</div>
                        <div style="font-size: 1.25rem; font-weight: 800; color: #38bdf8;">🎈 {game["balloons_popped"]}</div>
                    </div>
                    <div style="background: rgba(255,255,255,0.04); padding: 10px 8px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.08);">
                        <div style="font-size: 0.72rem; color: #94a3b8; text-transform: uppercase;">High Score</div>
                        <div style="font-size: 1.25rem; font-weight: 800; color: #4ade80;">🏆 {st.session_state.flexion_high_score}</div>
                    </div>
                </div>
            </div>
            """
        )

    render_balloon_circle()

    st.html(
        """
        <div class="info-card" style="margin-top: 1.25rem;">
            <div class="info-card-header">
                <span class="info-icon info-icon-secondary">🕹️</span>
                <div>
                    <h4>How to Play</h4>
                    <span class="info-subtitle">1 Full Open-and-Close Cycle = 1 Expansion</span>
                </div>
            </div>
            <p style="margin-bottom: 0.4rem;">1. <strong>Open wide:</strong> Spread all five fingers apart facing the camera.</p>
            <p style="margin-bottom: 0.4rem;">2. <strong>Curl &amp; squeeze:</strong> Close your hand into a gentle fist.</p>
            <p style="margin-bottom: 0;">3. <strong>Release:</strong> Open your hand back up to expand the circle toward the goal ring!</p>
        </div>
        """
    )

# Track session start when camera starts playing
if ctx.state.playing and not st.session_state.flexion_session_active:
    st.session_state.flexion_session_active = True
    st.session_state.flexion_session_start_wall = time.time()
    result_box.empty()

last_audio_sig = None

# Update header, balloon, and audio live while camera is running
while ctx.state.playing:
    if ctx.video_processor:
        stats = ctx.video_processor.get_values()
        st.session_state.flexion_last_stats = stats
        render_studio_header()
        render_balloon_circle()

        game = calculate_game_metrics(stats.get("count", 0))
        is_active = not stats.get("finished", False)

        # Only re-render audio iframe when pump count, pop count, status, or mute changes
        audio_sig = (game["pumps_total"], game["balloons_popped"], is_active, mute_audio)
        if audio_sig != last_audio_sig:
            last_audio_sig = audio_sig
            with audio_box:
                render_balloon_audio(
                    pumps_total=game["pumps_total"],
                    balloons_popped=game["balloons_popped"],
                    is_playing=is_active,
                    muted=mute_audio,
                )

        if stats.get("finished"):
            try_save_completed_session(stats)
    time.sleep(0.35)

# Save session and stop background music if user clicked STOP
if not ctx.state.playing and st.session_state.flexion_session_active:
    elapsed_wall = 0
    if st.session_state.flexion_session_start_wall is not None:
        elapsed_wall = int(round(time.time() - st.session_state.flexion_session_start_wall))

    st.session_state.flexion_session_active = False
    st.session_state.flexion_session_start_wall = None

    with audio_box:
        render_balloon_audio(pumps_total=0, balloons_popped=0, is_playing=False, muted=True)

    try_save_completed_session(
        st.session_state.flexion_last_stats,
        fallback_duration=elapsed_wall,
    )