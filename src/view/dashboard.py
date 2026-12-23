import streamlit as st
import pandas as pd
from pathlib import Path

from database.therapists import get_patients_data, get_therapist_account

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
load_css("theme.css")


# def load_sessions():
#     '''Load session data of patients assigned to the therapist'''

# st.session_state['user'] = {'user_id': 1, 'username': 'therapist1', 'passkey': 'pass', 'role_id': 1}
# therapist_info = {
#     'therapist_id' :1,
#     'user_id' : 1,
#     'referral_code' : 'PHY676767',
#     'full_name': 'Dr. Abu bin Abidin'
# }


def overview_page():

    col1, col2,col3, col4 = st.columns(4)

    with col1:
        st.html(
            '''
            <div class="KPI-card">
                <h2 class = "KPI-text">3</h2>
                <p class = "KPI-caption">Assigned Patients</p>
            </div>
            '''
        )
    with col2:
        st.html(
            '''
            <div class="KPI-card">
                <h2 class = "KPI-text">3</h2>
                <p class = "KPI-caption">New Recorded Sessions</p>
            </div>
            '''
        )


    with col3:
            st.html(
                '''
                <div class="KPI-card">
                    <h2 class = "KPI-text">3</h2>
                    <p class = "KPI-caption">Requires Attention</p>
                </div>
                '''
            )
    with col4:
        st.html(
            '''
            <div class="KPI-card">
                <h2 class = "KPI-text">0</h2>
                <p class = "KPI-caption">Achieve Daily Target</p>
            </div>
            '''
        )

    st.html(
        '''
            <h1 class = "title">Patient's List</title>

            '''
    )

    st.dataframe(patients)
        

def individual_page():
    st.write("Individual content goes here.")



# Session state guard
if "user" in st.session_state and st.session_state["user"] is not None and st.session_state["user"]['role_id'] == 1:

    user = st.session_state["user"]
    therapist_info = get_therapist_account(user['user_id'])

    patients = (get_patients_data(therapist_info['referral_code']))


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

    # Default active tab
    if "active_tab" not in st.session_state:
        st.session_state.active_tab = "overview"

    # Tab buttons row
    col1, col2, _ = st.columns([1, 1, 8])

    with col1:
        if st.button(
            "Overview",
            type="primary" if st.session_state.active_tab == "overview" else "secondary",
            use_container_width=True
        ):
            st.session_state.active_tab = "overview"
            st.rerun()

    with col2:
        if st.button(
            "Individual",
            type="primary" if st.session_state.active_tab == "individual" else "secondary",
            use_container_width=True
        ):
            st.session_state.active_tab = "individual"
            st.rerun()


    if st.session_state.active_tab == "overview":
        overview_page()
        

    elif st.session_state.active_tab == "individual":
        individual_page()

        


    







