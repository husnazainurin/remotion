from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from database.therapists import get_patients_data, get_therapist_account
from database.users import get_user_by_username


def load_css(file_name):
    """Load an external CSS stylesheet."""
    css_path = ROOT_DIR / "css" / file_name
    if css_path.exists():
        st.html(f"<style>{css_path.read_text(encoding='utf-8')}</style>")


load_css("dashboard.css")
load_css("theme.css")

# Temporary dev login (remove when real auth is active)
st.session_state["user"] = get_user_by_username("therapist1")

user = st.session_state.get("user")
if user is not None and user["role_id"] == 1:
    therapist_info = get_therapist_account(user["user_id"])
    st.session_state["therapist_info"] = therapist_info

    patients = get_patients_data(therapist_info["referral_code"])

    # Profile banner
    st.html(
        f"""
        <div class="hero-card">
            <div class="hero-header">
                <div class="hero-identity">
                    <div class="hero-text">
                        <h1>{therapist_info['full_name']}</h1>
                        <p>Welcome to ReMOTION! Please view your patients' session report below.</p>
                    </div>
                </div>
            </div>
        </div>
        """
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.html(
            f"""
            <div class="KPI-card">
                <h2 class="KPI-text">{patients['patient_id'].nunique()}</h2>
                <p class="KPI-caption">Assigned Patients</p>
            </div>
            """
        )

    st.html('<h1 class="title">Patient\'s List</h1>')

    unique_patients = (
        patients[["patient_id", "name"]]
        .drop_duplicates(subset=["patient_id"])
        .reset_index(drop=True)
    )

    for _, row in unique_patients.iterrows():
        if st.button(
            row["name"],
            key=f"patient_{row['patient_id']}",
            use_container_width=True,
        ):
            patient_id = int(row["patient_id"])
            st.session_state["report"] = {
                "patient_id": patient_id,
                "name": row["name"],
                "sessions": patients[patients["patient_id"] == patient_id].copy(),
            }
            st.switch_page("view/individual_report.py")
else:
    st.warning("Please log in as a therapist to view this page.")