from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import streamlit as st

from database.patients import get_rom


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


load_css("dashboard.css")
load_css("theme.css")

user = st.session_state.get("user")
if user is not None and user["role_id"] == 1:
    if "report" not in st.session_state:
        st.warning("No patient selected.")
        if st.button("Back to Overview"):
            st.switch_page("view/overview_dashboard.py")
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

    if st.button("← Back to Overview"):
        st.switch_page("view/overview_dashboard.py")

    # Profile banner
    st.html(
        f"""
        <div class="hero-card">
            <div class="hero-header">
                <div class="hero-identity">
                    <div class="hero-text">
                        <h1>{patient_name}</h1>
                        <p>Patient ID: {patient_id} · Individual rehabilitation progress and ROM summary.</p>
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
        sessions["session_datetime"].iloc[0].strftime("%Y-%m-%d")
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
            <div class="KPI-card">
                <h2 class="KPI-text">{total_sessions}</h2>
                <p class="KPI-caption">Total Sessions</p>
            </div>
            """
        )

    with col2:
        st.html(
            f"""
            <div class="KPI-card">
                <h2 class="KPI-text">{last_session}</h2>
                <p class="KPI-caption">Last Session</p>
            </div>
            """
        )

    with col3:
        st.html(
            f"""
            <div class="KPI-card">
                <h2 class="KPI-text">{total_minutes}</h2>
                <p class="KPI-caption">Total Time (min)</p>
            </div>
            """
        )

    with col4:
        st.html(
            f"""
            <div class="KPI-card">
                <h2 class="KPI-text">{avg_duration}s</h2>
                <p class="KPI-caption">Avg Session Duration</p>
            </div>
            """
        )

    with col5:
        st.html(
            f"""
            <div class="KPI-card">
                <h2 class="KPI-text">{hand_split}</h2>
                <p class="KPI-caption">Hand Split (L / R)</p>
            </div>
            """
        )

    # ── 2. LATEST RANGE OF MOTION ────────────────────────────────────────────
    st.html('<h1 class="title">Latest Range of Motion Record</h1>')

    if rom_data:
        # Handle dict or list-of-dicts return format from get_rom()
        r = rom_data[0] if isinstance(rom_data, list) else rom_data

        thumb_mcp, thumb_ip = r.get("thumb_mcp"), r.get("thumb_ip")
        idx_mcp, idx_pip, idx_dip = r.get("index_mcp"), r.get("index_pip"), r.get("index_dip")
        mid_mcp, mid_pip, mid_dip = r.get("middle_mcp"), r.get("middle_pip"), r.get("middle_dip")
        ring_mcp, ring_pip, ring_dip = r.get("ring_mcp"), r.get("ring_pip"), r.get("ring_dip")
        pinky_mcp, pinky_pip, pinky_dip = r.get("pinky_mcp"), r.get("pinky_pip"), r.get("pinky_dip")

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
    else:
        st.info("No Range of Motion (ROM) record found for this patient yet.")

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
                    <div class="KPI-card">
                        <h2 class="KPI-text">{value}</h2>
                        <p class="KPI-caption">{label}</p>
                    </div>
                    """
                )

        # Progress over time chart
        chart_cols = [
            c for c in ["grip_count", "index_count", "middle_count", "ring_count", "pinky_count"]
            if c in sessions.columns
        ]
        if chart_cols:
            chart_df = (
                sessions[["session_datetime"] + chart_cols]
                .sort_values("session_datetime")
                .set_index("session_datetime")
            )
            st.line_chart(chart_df)

        # ── 4. SESSION LOG ───────────────────────────────────────────────────
        st.html('<h1 class="title">Session History</h1>')

        display_cols = [
            c for c in [
                "session_datetime",
                "exercise_name",
                "hand_side",
                "duration_seconds",
                "grip_count",
                "index_count",
                "middle_count",
                "ring_count",
                "pinky_count",
            ]
            if c in sessions.columns
        ]
        st.dataframe(
            sessions[display_cols],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("This patient has no recorded exercise sessions yet.")
else:
    st.warning("Please log in as a therapist to view this page.")