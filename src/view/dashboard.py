import streamlit as st
import pandas as pd
from datetime import date, timedelta
from pathlib import Path

# Load External CSS
def load_css(file_name):
    """Load an external CSS stylesheet."""
    css_path = (
        Path(__file__).resolve().parent.parent.parent
        / "css"
        / file_name
    )
    if css_path.exists():
        css_content = css_path.read_text(encoding="utf-8")
        st.html(f"<style>{css_content}</style>")

load_css("dashboard.css")


# ---------------------------------------------------------------------
# DEMO DATA
# ---------------------------------------------------------------------
def _build_demo_data():
    today = date.today()

    patients = [
        {"patient_id": 101, "full_name": "Aiman Hakim", "care_mode": "Therapist-Supervised"},
        {"patient_id": 102, "full_name": "Nur Aisyah", "care_mode": "Therapist-Supervised"},
        {"patient_id": 103, "full_name": "Daniel Lee", "care_mode": "Therapist-Supervised"},
        {"patient_id": 104, "full_name": "Siti Mariam", "care_mode": "Therapist-Supervised"},
        {"patient_id": 105, "full_name": "Muhammad Irfan", "care_mode": "Therapist-Supervised"},
    ]

    # Each opposition exercise has four separate counts:
    # index, middle, ring and little finger touching the thumb.
    base_values = {
        101: (18, [16, 15, 13, 12]),
        102: (22, [20, 18, 17, 15]),
        103: (14, [13, 11, 10, 9]),
        104: (25, [23, 22, 19, 18]),
        105: (17, [15, 14, 12, 11]),
    }

    sessions = []
    for patient in patients:
        patient_id = patient["patient_id"]
        grip_base, opposition_base = base_values[patient_id]

        for session_number in range(6):
            session_date = today - timedelta(days=(35 - session_number * 6))
            progression = session_number * 2

            sessions.append({
                "session_id": f"{patient_id}-{session_number + 1}",
                "patient_id": patient_id,
                "session_date": session_date,
                "hand_grip_count": max(0, grip_base - 5 + progression),
                "opposition_index": max(0, opposition_base[0] - 4 + progression),
                "opposition_middle": max(0, opposition_base[1] - 4 + progression),
                "opposition_ring": max(0, opposition_base[2] - 4 + progression),
                "opposition_little": max(0, opposition_base[3] - 4 + progression),
                "duration_minutes": 12 + (session_number % 3) * 2,
                "therapist_notes": (
                    "Good effort. Continue practising controlled movements."
                    if session_number % 2 == 0
                    else "Some fatigue observed. Maintain a comfortable pace."
                ),
            })

    return patients, sessions


def load_therapist_data():
    """
    Replace this function with your database retrieval logic.

    It should return:
        patients: list[dict]
        sessions: list[dict]

    Important:
    - Filter patients using the logged-in therapist's therapist_id.
    - Never return every patient's records to every therapist.
    - Each session should include patient_id, session_date,
      hand_grip_count, opposition_index, opposition_middle,
      opposition_ring and opposition_little.
    """
    return _build_demo_data()


# ---------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------
def _format_count(value):
    return f"{int(value):,}" if pd.notna(value) else "—"


def _get_patient_sessions(patient_id, sessions):
    df = pd.DataFrame(sessions)
    if df.empty:
        return df

    df["session_date"] = pd.to_datetime(df["session_date"])
    df = df[df["patient_id"] == patient_id].sort_values("session_date")
    return df


def _latest_session(patient_id, sessions):
    patient_sessions = _get_patient_sessions(patient_id, sessions)
    if patient_sessions.empty:
        return None
    return patient_sessions.iloc[-1]


def _opposition_total(row):
    columns = [
        "opposition_index",
        "opposition_middle",
        "opposition_ring",
        "opposition_little",
    ]
    return sum(int(row.get(column, 0) or 0) for column in columns)


def _render_metric(label, value, detail, icon):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-top">
                <span class="metric-label">{label}</span>
                <span class="metric-icon">{icon}</span>
            </div>
            <div class="metric-value">{value}</div>
            <div class="metric-detail">{detail}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_section_heading(title, description=None):
    description_html = (
        f'<div class="section-description">{description}</div>'
        if description else ""
    )
    st.markdown(
        f"""
        <div class="section-heading">
            <div class="section-title">{title}</div>
            {description_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_patient_row(patient, sessions):
    latest = _latest_session(patient["patient_id"], sessions)

    if latest is None:
        grip = "—"
        opposition = "—"
        last_session = "No sessions yet"
    else:
        grip = _format_count(latest["hand_grip_count"])
        opposition = _format_count(_opposition_total(latest))
        last_session = pd.to_datetime(latest["session_date"]).strftime("%d %b %Y")

    with st.container():
        st.markdown('<div class="patient-row">', unsafe_allow_html=True)
        col_name, col_grip, col_opposition, col_date = st.columns([2.3, 1, 1.2, 1.2])

        with col_name:
            st.markdown(
                f"""
                <div class="patient-name">{patient['full_name']}</div>
                <div class="patient-subtitle">{patient.get('care_mode', 'Patient')}</div>
                """,
                unsafe_allow_html=True,
            )
        with col_grip:
            st.markdown(
                f'<div class="row-stat"><span>Hand grip</span><strong>{grip}</strong></div>',
                unsafe_allow_html=True,
            )
        with col_opposition:
            st.markdown(
                f'<div class="row-stat"><span>Opposition total</span><strong>{opposition}</strong></div>',
                unsafe_allow_html=True,
            )
        with col_date:
            st.markdown(
                f'<div class="row-stat"><span>Last session</span><strong class="date-value">{last_session}</strong></div>',
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------
# OVERVIEW PAGE
# ---------------------------------------------------------------------
def render_overview(patients, sessions):
    sessions_df = pd.DataFrame(sessions)

    if not sessions_df.empty:
        sessions_df["session_date"] = pd.to_datetime(sessions_df["session_date"])
        latest_date = sessions_df["session_date"].max()
        week_start = pd.Timestamp(date.today() - timedelta(days=6))
        sessions_this_week = int((sessions_df["session_date"] >= week_start).sum())

        latest_per_patient = (
            sessions_df.sort_values("session_date")
            .groupby("patient_id", as_index=False)
            .tail(1)
        )
        avg_grip = latest_per_patient["hand_grip_count"].mean() if not latest_per_patient.empty else 0

        opposition_columns = [
            "opposition_index",
            "opposition_middle",
            "opposition_ring",
            "opposition_little",
        ]
        if not latest_per_patient.empty:
            latest_per_patient = latest_per_patient.copy()
            latest_per_patient["opposition_total"] = latest_per_patient[opposition_columns].sum(axis=1)
            avg_opposition = latest_per_patient["opposition_total"].mean()
        else:
            avg_opposition = 0
    else:
        sessions_this_week = 0
        avg_grip = 0
        avg_opposition = 0

    st.markdown('<div class="eyebrow">THERAPIST WORKSPACE</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-heading">Patient overview</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-intro">A snapshot of your patients’ rehabilitation activity and progress.</div>',
        unsafe_allow_html=True,
    )

    # KPI cards
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        _render_metric("My patients", len(patients), "Patients under your care", "♙")
    with k2:
        _render_metric("Sessions this week", sessions_this_week, "Recorded in the last 7 days", "▦")
    with k3:
        _render_metric("Average hand grip", f"{avg_grip:.1f}", "Latest session per patient", "✊")
    with k4:
        _render_metric("Average opposition", f"{avg_opposition:.1f}", "Combined four-finger count", "✋")

    st.markdown("<div class='section-spacer'></div>", unsafe_allow_html=True)


    # Patient list
    _render_section_heading(
        "Your patients",
        "Latest hand exercise counts for each patient",
    )

    st.markdown(
        """
        <div class="patient-list-header">
            <span>Patient</span>
            <span>Hand grip</span>
            <span>Opposition total</span>
            <span>Last session</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if patients:
        for patient in patients:
            _render_patient_row(patient, sessions)
    else:
        st.markdown(
            '<div class="empty-state">You do not have any patients linked to your account yet.</div>',
            unsafe_allow_html=True,
        )

    st.caption(
        "Opposition total is the sum of index, middle, ring and little-finger opposition counts. "
        "Review the individual report for the separate finger counts."
    )


# ---------------------------------------------------------------------
# INDIVIDUAL PATIENT REPORT
# ---------------------------------------------------------------------
def render_individual_report(patients, sessions):
    st.markdown('<div class="eyebrow">PATIENT RECORDS</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-heading">Individual patient report</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-intro">Search for a patient or select a name to review their rehabilitation history.</div>',
        unsafe_allow_html=True,
    )

    if not patients:
        st.markdown(
            '<div class="empty-state">No patients are currently linked to your account.</div>',
            unsafe_allow_html=True,
        )
        return

    if "selected_patient_id" not in st.session_state:
        st.session_state.selected_patient_id = patients[0]["patient_id"]

    patient_by_id = {p["patient_id"]: p for p in patients}
    if st.session_state.selected_patient_id not in patient_by_id:
        st.session_state.selected_patient_id = patients[0]["patient_id"]

    left_col, right_col = st.columns([0.85, 2.15], gap="large")

    with left_col:
        _render_section_heading("Patient directory", "Select a patient to open their report")

        search = st.text_input(
            "Search patient",
            placeholder="Search by patient name...",
            label_visibility="collapsed",
            key="patient_search",
        )

        filtered_patients = [
            p for p in patients
            if search.lower() in p["full_name"].lower()
        ]

        st.markdown(
            f'<div class="directory-count">{len(filtered_patients)} patient(s)</div>',
            unsafe_allow_html=True,
        )

        if not filtered_patients:
            st.markdown('<div class="empty-state compact">No matching patients found.</div>', unsafe_allow_html=True)

        for patient in filtered_patients:
            is_selected = patient["patient_id"] == st.session_state.selected_patient_id
            button_type = "primary" if is_selected else "secondary"

            if st.button(
                patient["full_name"],
                key=f"patient_select_{patient['patient_id']}",
                type=button_type,
                use_container_width=True,
            ):
                st.session_state.selected_patient_id = patient["patient_id"]
                st.rerun()

    with right_col:
        selected_patient = patient_by_id[st.session_state.selected_patient_id]
        patient_sessions = _get_patient_sessions(selected_patient["patient_id"], sessions)

        st.markdown(
            f"""
            <div class="report-profile">
                <div class="profile-avatar">{selected_patient['full_name'][:1].upper()}</div>
                <div>
                    <div class="report-patient-name">{selected_patient['full_name']}</div>
                    <div class="report-patient-meta">{selected_patient.get('care_mode', 'Patient')} · Patient ID: {selected_patient['patient_id']}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if patient_sessions.empty:
            st.markdown(
                '<div class="empty-state">There are no recorded rehabilitation sessions for this patient yet.</div>',
                unsafe_allow_html=True,
            )
            return

        latest = patient_sessions.iloc[-1]
        first = patient_sessions.iloc[0]
        latest_opposition = _opposition_total(latest)

        # Summary metrics
        m1, m2, m3 = st.columns(3)
        with m1:
            _render_metric("Total sessions", len(patient_sessions), "All recorded sessions", "▦")
        with m2:
            _render_metric("Latest hand grip", _format_count(latest["hand_grip_count"]), "Repetitions", "✊")
        with m3:
            _render_metric("Latest opposition", _format_count(latest_opposition), "All four fingers combined", "✋")

        st.markdown("<div class='section-spacer'></div>", unsafe_allow_html=True)

        # Progress charts
        _render_section_heading("Exercise progress", "Historical counts across recorded sessions")

        grip_chart = patient_sessions.set_index("session_date")[["hand_grip_count"]].rename(
            columns={"hand_grip_count": "Hand grip"}
        )
        st.line_chart(grip_chart, height=220, use_container_width=True)

        opposition_columns = [
            "opposition_index",
            "opposition_middle",
            "opposition_ring",
            "opposition_little",
        ]
        opposition_chart = patient_sessions.set_index("session_date")[opposition_columns].rename(
            columns={
                "opposition_index": "Index finger",
                "opposition_middle": "Middle finger",
                "opposition_ring": "Ring finger",
                "opposition_little": "Little finger",
            }
        )
        st.line_chart(opposition_chart, height=240, use_container_width=True)

        # Latest session breakdown
        st.markdown("<div class='section-spacer'></div>", unsafe_allow_html=True)
        _render_section_heading("Latest session breakdown", "Most recent recorded exercise counts")

        b1, b2, b3, b4, b5 = st.columns(5)
        breakdown = [
            ("Hand grip", latest["hand_grip_count"]),
            ("Index", latest["opposition_index"]),
            ("Middle", latest["opposition_middle"]),
            ("Ring", latest["opposition_ring"]),
            ("Little", latest["opposition_little"]),
        ]
        for col, (label, value) in zip([b1, b2, b3, b4, b5], breakdown):
            with col:
                st.markdown(
                    f"""
                    <div class="exercise-stat">
                        <div class="exercise-stat-label">{label}</div>
                        <div class="exercise-stat-value">{_format_count(value)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        # Session history
        st.markdown("<div class='section-spacer'></div>", unsafe_allow_html=True)
        _render_section_heading("Session history", "All previous sessions, newest first")

        history = patient_sessions.sort_values("session_date", ascending=False).copy()
        history["Date"] = history["session_date"].dt.strftime("%d %b %Y")
        history["Hand grip"] = history["hand_grip_count"].astype(int)
        history["Index"] = history["opposition_index"].astype(int)
        history["Middle"] = history["opposition_middle"].astype(int)
        history["Ring"] = history["opposition_ring"].astype(int)
        history["Little"] = history["opposition_little"].astype(int)
        history["Duration"] = history["duration_minutes"].astype(str) + " min"

        display_columns = ["Date", "Hand grip", "Index", "Middle", "Ring", "Little", "Duration"]
        st.dataframe(
            history[display_columns],
            use_container_width=True,
            hide_index=True,
        )

        # Notes from the latest session
        if latest.get("therapist_notes"):
            st.markdown("<div class='section-spacer'></div>", unsafe_allow_html=True)
            _render_section_heading("Latest therapist notes")
            st.markdown(
                f'<div class="notes-card">{latest["therapist_notes"]}</div>',
                unsafe_allow_html=True,
            )

        st.caption(
            f"First recorded session: {pd.to_datetime(first['session_date']).strftime('%d %b %Y')} "
            f"· Most recent session: {pd.to_datetime(latest['session_date']).strftime('%d %b %Y')}"
        )




if "therapist_dashboard_view" not in st.session_state:
    st.session_state.therapist_dashboard_view = "overview"

patients, sessions = load_therapist_data()

# Therapist Profile Hero Card
st.html(
    f"""
    <div class="hero-card">
        <div class="profile-header">
            <div class="profile-identity">
                <div class="hero-text">
                    <h1>Dr. Abu bin Abidin</h1>
                    <p>Please view your patients report below.</p>
                </div>
            </div>
            
        </div>
    </div>
    """
)

# Top page switcher
current_view = st.session_state.therapist_dashboard_view

st.markdown('<div class="dashboard-shell">', unsafe_allow_html=True)
nav_left, nav_right = st.columns(2, gap="small")

with nav_left:
    if st.button(
        "▦   Patient overview",
        key="nav_patient_overview",
        type="primary" if current_view == "overview" else "secondary",
        use_container_width=True,
    ):
        st.session_state.therapist_dashboard_view = "overview"
        st.rerun()

with nav_right:
    if st.button(
        "▤   Individual reports",
        key="nav_individual_reports",
        type="primary" if current_view == "individual" else "secondary",
        use_container_width=True,
    ):
        st.session_state.therapist_dashboard_view = "individual"
        st.rerun()

st.markdown("</div>", unsafe_allow_html=True)
st.markdown("<div class='dashboard-divider'></div>", unsafe_allow_html=True)

if current_view == "overview":
    render_overview(patients, sessions)
else:
    render_individual_report(patients, sessions)

