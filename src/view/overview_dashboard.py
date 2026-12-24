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


load_css("theme.css")
load_css("dashboard.css")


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
            <div class="KPI-card" style="background-color: #ffffff; border-radius: 18px; padding: 0.75rem 1.5rem; box-shadow: 0 20px 45px rgba(0, 0, 0, 0.35); margin-top: 2rem; margin-bottom: 2.25rem; height: 120px; display: flex; flex-direction: column; justify-content: center; box-sizing: border-box;">
                <div class="KPI-text" style="color: #000000 !important; font-size: xx-large; font-weight: 700; margin-bottom: 0.25rem; display: block; opacity: 1 !important;">{patients['patient_id'].nunique()}</div>
                <div class="KPI-caption" style="color: #000000 !important; font-size: medium; display: block; opacity: 1 !important; visibility: visible !important; margin: 0;">Assigned Patients</div>
            </div>
            """
        )

    st.html('<h1 class="title">Patient\'s List</h1>')

    unique_patients = (
        patients[["patient_id", "name"]]
        .drop_duplicates(subset=["patient_id"])
        .reset_index(drop=True)
    )

    col_widths = [1.0, 4.0, 1.5]
    headers = ["Patient ID", "Patient Name", "Action"]

    header_cols = st.columns(col_widths)
    for h_col, title in zip(header_cols, headers):
        h_col.markdown(f"**{title}**")

    st.markdown("---")

    for _, row in unique_patients.iterrows():
        r_cols = st.columns(col_widths, vertical_alignment="center")
        patient_id = int(row["patient_id"])

        r_cols[0].write(str(patient_id))
        r_cols[1].write(row["name"])

        with r_cols[2]:
            if st.button(
                "View Report",
                key=f"patient_{patient_id}",
                use_container_width=True,
            ):
                st.session_state["report"] = {
                    "patient_id": patient_id,
                    "name": row["name"],
                    "sessions": patients[patients["patient_id"] == patient_id].copy(),
                }
                st.switch_page("view/individual_report.py")

        st.markdown(
            "<hr style='margin: 0.25rem 0; border-color: rgba(255,255,255,0.1);'>",
            unsafe_allow_html=True,
        )
else:
    st.warning("Please log in as a therapist to view this page.")