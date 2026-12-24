from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import streamlit as st
from google import genai

from database.patients import get_rom, add_feedback


def load_css(file_name):
    """Load an external CSS stylesheet."""
    css_path = ROOT_DIR / "css" / file_name
    if css_path.exists():
        st.html(f"<style>{css_path.read_text(encoding='utf-8')}</style>")


def format_val(val):
    """Format numeric values safely for display."""
    if pd.isna(val) or val is None:
        return "—"
    return f"{float(val):.1f}°"


def get_tam(*values):
    """Calculate Total Active Motion (sum of joint ROMs for a finger)."""
    valid = [float(v) for v in values if v is not None and not pd.isna(v)]
    return f"{sum(valid):.1f}°" if valid else "—"


def make_feedback_friendly(raw_feedback: str) -> str:
    """Rewrite therapist feedback into a short friendly one-liner + clear highlights."""
    client = genai.Client(api_key=st.secrets["gemini_api"]["api_key"])
    prompt = f"""
Rewrite the following hand rehabilitation therapist feedback into a warm, encouraging, patient-friendly message.
Keep it brief and strictly follow this format:
- Start with ONE encouraging sentence summarizing the feedback.
- Follow with 2 to 3 short, clear bullet-point highlights (starting with "•").
Do not add extra headings, disclaimers, or lengthy paragraphs.

Therapist notes:
{raw_feedback}
"""
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    return response.text.strip()


@st.dialog("Session Feedback")
def feedback_dialog(patient_id, session_datetime, session_label, existing_feedback=""):
    st.caption(f"Session: {session_label}")

    state_key = f"draft_feedback_{patient_id}_{session_label}"
    if state_key not in st.session_state:
        st.session_state[state_key] = existing_feedback

    feedback_text = st.text_area(
        "Therapist Feedback",
        value=st.session_state[state_key],
        height=140,
        placeholder="e.g., Good improvement in index flexion, keep practicing opposition reps daily.",
    )
    st.session_state[state_key] = feedback_text

    col_ai, col_save = st.columns(2)

    with col_ai:
        if st.button("✨ Make Friendlier (AI)", use_container_width=True):
            if not feedback_text.strip():
                st.warning("Please enter some feedback first.")
            else:
                with st.spinner("Rewriting..."):
                    try:
                        st.session_state[state_key] = make_feedback_friendly(feedback_text)
                        st.rerun(scope="fragment")
                    except Exception as e:
                        st.error(f"Gemini API error: {e}")

    with col_save:
        if st.button("Save Feedback", type="primary", use_container_width=True):
            if not st.session_state[state_key].strip():
                st.warning("Feedback cannot be empty.")
            else:
                success = add_feedback(
                    patient_id,
                    session_datetime,
                    st.session_state[state_key].strip(),
                )
                if success:
                    st.success("Feedback saved!")
                    del st.session_state[state_key]
                    st.rerun()
                else:
                    st.error("Failed to update feedback in the database.")


load_css("theme.css")
load_css("dashboard.css")

user = st.session_state.get("user")
if user is not None and user["role_id"] == 1:
    if "report" not in st.session_state:
        st.warning("No patient selected.")
        st.stop()

    report = st.session_state["report"]
    patient_id = report["patient_id"]
    patient_name = report["name"]
    raw_sessions = report["sessions"].copy()

    # Keep only real session rows (patients with 0 sessions still have 1 LEFT JOIN row)
    sessions = raw_sessions.dropna(subset=["session_datetime"]).copy()
    if not sessions.empty:
        sessions["session_datetime"] = pd.to_datetime(sessions["session_datetime"])
        sessions = sessions.sort_values("session_datetime", ascending=False)

    rom_data = get_rom(patient_id)

    # Profile banner
    st.html(
        f"""
        <div class="hero-card">
            <div class="hero-header">
                <div class="hero-identity">
                    <div class="hero-text">
                        <h1>{patient_name}</h1>
                    </div>
                </div>
            </div>
        </div>
        """
    )

    # ── 1. SESSION OVERVIEW KPIs ─────────────────────────────────────────────
    st.html('<h1 class="title">Rehabilitation Overview</h1>')

    total_sessions = len(sessions)
    last_session = (
        sessions["session_datetime"].iloc[0].strftime("%d %b %Y")
        if total_sessions > 0
        else "—"
    )
    total_minutes = (
        round(sessions["duration_seconds"].fillna(0).sum() / 60, 1)
        if total_sessions > 0
        else 0.0
    )
    avg_duration = (
        round(sessions["duration_seconds"].dropna().mean(), 1)
        if total_sessions > 0 and sessions["duration_seconds"].notna().any()
        else 0.0
    )

    if total_sessions > 0 and "hand_side" in sessions.columns:
        sides = sessions["hand_side"].fillna("").str.lower()
        left_count = int((sides == "left").sum())
        right_count = int((sides == "right").sum())
        hand_split = f"{left_count}L / {right_count}R"
    else:
        hand_split = "—"

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.html(
            f"""
            <div class="KPI-card" style="background-color: #ffffff; border-radius: 18px; padding: 0.75rem 1.5rem; box-shadow: 0 20px 45px rgba(0, 0, 0, 0.35); margin-top: 2rem; margin-bottom: 2.25rem; height: 120px; display: flex; flex-direction: column; justify-content: center; box-sizing: border-box;">
                <div class="KPI-text" style="color: #000000 !important; font-size: xx-large; font-weight: 700; margin-bottom: 0.25rem; display: block; opacity: 1 !important;">{total_sessions}</div>
                <div class="KPI-caption" style="color: #000000 !important; font-size: medium; display: block; opacity: 1 !important; visibility: visible !important; margin: 0;">Total Sessions</div>
            </div>
            """
        )

    with col2:
        st.html(
            f"""
            <div class="KPI-card" style="background-color: #ffffff; border-radius: 18px; padding: 0.75rem 1.5rem; box-shadow: 0 20px 45px rgba(0, 0, 0, 0.35); margin-top: 2rem; margin-bottom: 2.25rem; height: 120px; display: flex; flex-direction: column; justify-content: center; box-sizing: border-box;">
                <div class="KPI-text" style="color: #000000 !important; font-size: x-large; font-weight: 700; margin-bottom: 0.25rem; display: block; opacity: 1 !important;">{last_session}</div>
                <div class="KPI-caption" style="color: #000000 !important; font-size: medium; display: block; opacity: 1 !important; visibility: visible !important; margin: 0;">Last Session</div>
            </div>
            """
        )

    with col3:
        st.html(
            f"""
            <div class="KPI-card" style="background-color: #ffffff; border-radius: 18px; padding: 0.75rem 1.5rem; box-shadow: 0 20px 45px rgba(0, 0, 0, 0.35); margin-top: 2rem; margin-bottom: 2.25rem; height: 120px; display: flex; flex-direction: column; justify-content: center; box-sizing: border-box;">
                <div class="KPI-text" style="color: #000000 !important; font-size: xx-large; font-weight: 700; margin-bottom: 0.25rem; display: block; opacity: 1 !important;">{total_minutes}</div>
                <div class="KPI-caption" style="color: #000000 !important; font-size: medium; display: block; opacity: 1 !important; visibility: visible !important; margin: 0;">Total Time (min)</div>
            </div>
            """
        )

    with col4:
        st.html(
            f"""
            <div class="KPI-card" style="background-color: #ffffff; border-radius: 18px; padding: 0.75rem 1.5rem; box-shadow: 0 20px 45px rgba(0, 0, 0, 0.35); margin-top: 2rem; margin-bottom: 2.25rem; height: 120px; display: flex; flex-direction: column; justify-content: center; box-sizing: border-box;">
                <div class="KPI-text" style="color: #000000 !important; font-size: xx-large; font-weight: 700; margin-bottom: 0.25rem; display: block; opacity: 1 !important;">{avg_duration}s</div>
                <div class="KPI-caption" style="color: #000000 !important; font-size: medium; display: block; opacity: 1 !important; visibility: visible !important; margin: 0;">Avg Session Duration</div>
            </div>
            """
        )

    with col5:
        st.html(
            f"""
            <div class="KPI-card" style="background-color: #ffffff; border-radius: 18px; padding: 0.75rem 1.5rem; box-shadow: 0 20px 45px rgba(0, 0, 0, 0.35); margin-top: 2rem; margin-bottom: 2.25rem; height: 120px; display: flex; flex-direction: column; justify-content: center; box-sizing: border-box;">
                <div class="KPI-text" style="color: #000000 !important; font-size: xx-large; font-weight: 700; margin-bottom: 0.25rem; display: block; opacity: 1 !important;">{hand_split}</div>
                <div class="KPI-caption" style="color: #000000 !important; font-size: medium; display: block; opacity: 1 !important; visibility: visible !important; margin: 0;">Hand Split (L / R)</div>
            </div>
            """
        )

    # ── 2. LATEST RANGE OF MOTION ────────────────────────────────────────────
    st.html('<h1 class="title">Latest Range of Motion Record</h1>')

    thumb_mcp, thumb_ip = rom_data["thumb_mcp"], rom_data["thumb_ip"]
    idx_mcp, idx_pip, idx_dip = rom_data["index_mcp"], rom_data["index_pip"], rom_data["index_dip"]
    mid_mcp, mid_pip, mid_dip = rom_data["middle_mcp"], rom_data["middle_pip"], rom_data["middle_dip"]
    ring_mcp, ring_pip, ring_dip = rom_data["ring_mcp"], rom_data["ring_pip"], rom_data["ring_dip"]
    pinky_mcp, pinky_pip, pinky_dip = rom_data["pinky_mcp"], rom_data["pinky_pip"], rom_data["pinky_dip"]

    st.markdown(
        f"""
    | Finger | MCP (°) | PIP (°) | DIP/IP (°) | TAM (°) |
    | :--- | :---: | :---: | :---: | :---: |
    | Index | {format_val(idx_mcp)} | {format_val(idx_pip)} | {format_val(idx_dip)} | {get_tam(idx_mcp, idx_pip, idx_dip)} |
    | Middle | {format_val(mid_mcp)} | {format_val(mid_pip)} | {format_val(mid_dip)} | {get_tam(mid_mcp, mid_pip, mid_dip)} |
    | Ring | {format_val(ring_mcp)} | {format_val(ring_pip)} | {format_val(ring_dip)} | {get_tam(ring_mcp, ring_pip, ring_dip)} |
    | Pinky | {format_val(pinky_mcp)} | {format_val(pinky_pip)} | {format_val(pinky_dip)} | {get_tam(pinky_mcp, pinky_pip, pinky_dip)} |
    | Thumb | {format_val(thumb_mcp)} | — | {format_val(thumb_ip)} | {get_tam(thumb_mcp, thumb_ip)} |
    """
    )

    # ── 3. EXERCISE PERFORMANCE & PROGRESS ───────────────────────────────────
    if total_sessions > 0:
        st.html('<h1 class="title">Exercise Performance</h1>')

        total_grip = int(sessions["grip_count"].fillna(0).sum()) if "grip_count" in sessions.columns else 0
        total_idx = int(sessions["index_count"].fillna(0).sum()) if "index_count" in sessions.columns else 0
        total_mid = int(sessions["middle_count"].fillna(0).sum()) if "middle_count" in sessions.columns else 0
        total_ring = int(sessions["ring_count"].fillna(0).sum()) if "ring_count" in sessions.columns else 0
        total_pinky = int(sessions["pinky_count"].fillna(0).sum()) if "pinky_count" in sessions.columns else 0

        e1, e2, e3, e4, e5 = st.columns(5)
        metrics = [
            (e1, total_grip, "Total Grip Reps"),
            (e2, total_idx, "Index Opposition Reps"),
            (e3, total_mid, "Middle Opposition Reps"),
            (e4, total_ring, "Ring Opposition Reps"),
            (e5, total_pinky, "Pinky Opposition Reps"),
        ]
        for col, value, label in metrics:
            with col:
                st.html(
                    f"""
                    <div class="KPI-card" style="background-color: #ffffff; border-radius: 18px; padding: 0.75rem 1.5rem; box-shadow: 0 20px 45px rgba(0, 0, 0, 0.35); margin-top: 2rem; margin-bottom: 2.25rem; height: 120px; display: flex; flex-direction: column; justify-content: center; box-sizing: border-box;">
                        <div class="KPI-text" style="color: #000000 !important; font-size: xx-large; font-weight: 700; margin-bottom: 0.25rem; display: block; opacity: 1 !important;">{value}</div>
                        <div class="KPI-caption" style="color: #000000 !important; font-size: medium; display: block; opacity: 1 !important; visibility: visible !important; margin: 0;">{label}</div>
                    </div>
                    """
                )

        # ── 4. SESSION LOG ───────────────────────────────────────────────────
        st.html('<h1 class="title">Session History</h1>')

        col_widths = [1.5, 1.8, 0.8, 1.0, 0.7, 0.7, 0.7, 0.7, 0.7, 1.4]
        headers = [
            "Date & Time",
            "Exercise",
            "Hand",
            "Duration (s)",
            "Grip",
            "Index",
            "Middle",
            "Ring",
            "Pinky",
            "Feedback",
        ]

        header_cols = st.columns(col_widths)
        for h_col, title in zip(header_cols, headers):
            h_col.markdown(f"**{title}**")

        st.markdown("---")

        for idx, row in sessions.iterrows():
            r_cols = st.columns(col_widths, vertical_alignment="center")

            dt_str = (
                row["session_datetime"].strftime("%d %b %Y, %H:%M")
                if pd.notna(row["session_datetime"])
                else "—"
            )
            exercise = (
                row["exercise_name"]
                if "exercise_name" in sessions.columns and pd.notna(row["exercise_name"])
                else "—"
            )
            hand = (
                str(row["hand_side"]).capitalize()
                if "hand_side" in sessions.columns and pd.notna(row["hand_side"])
                else "—"
            )
            duration = (
                f"{int(row['duration_seconds'])}"
                if "duration_seconds" in sessions.columns and pd.notna(row["duration_seconds"])
                else "—"
            )

            def safe_int(col_name):
                if col_name in sessions.columns and pd.notna(row[col_name]):
                    return str(int(row[col_name]))
                return "—"

            r_cols[0].write(dt_str)
            r_cols[1].write(exercise)
            r_cols[2].write(hand)
            r_cols[3].write(duration)
            r_cols[4].write(safe_int("grip_count"))
            r_cols[5].write(safe_int("index_count"))
            r_cols[6].write(safe_int("middle_count"))
            r_cols[7].write(safe_int("ring_count"))
            r_cols[8].write(safe_int("pinky_count"))

            with r_cols[9]:
                existing_fb = (
                    row["feedback"]
                    if "feedback" in sessions.columns and pd.notna(row["feedback"])
                    else ""
                )
                btn_label = "Edit Feedback" if existing_fb else "Add Feedback"
                if st.button(btn_label, key=f"feedback_btn_{idx}", use_container_width=True):
                    feedback_dialog(patient_id, row["session_datetime"], dt_str, existing_fb)

            st.markdown(
                "<hr style='margin: 0.25rem 0; border-color: rgba(255,255,255,0.1);'>",
                unsafe_allow_html=True,
            )
    else:
        st.info("This patient has no recorded exercise sessions yet.")
else:
    st.warning("Please log in as a therapist to view this page.")