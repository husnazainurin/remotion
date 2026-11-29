import html
import streamlit as st
from pathlib import Path
from database.patients import update_patient_referral_code
from database.therapists import get_therapist_for_patient, get_therapist_by_referral_code

# 1. Page Configuration (Must be first)
st.set_page_config(
    page_title="Patient Profile | ReMOTION",
    layout="wide",
)

# 2. Load External CSS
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

load_css("profile.css")

# 3. Session State Guard
if "user" in st.session_state and st.session_state["user"] is not None:
    user = st.session_state["user"]

    # Fetch linked physiotherapist from database
    therapist = get_therapist_for_patient(user["user_id"])

    # Prepare display values safely
    raw_username = user.get("username", "Patient")
    safe_username = html.escape(str(raw_username))
    safe_user_id = html.escape(str(user.get("user_id", "")))
    initials = "".join([part[0].upper() for part in str(raw_username).split()[:2]]) or "PT"
    care_mode = "Therapist-Supervised" if therapist else "Independent Home Rehab"

    # 4. Top Header Bar
    top_left, top_right = st.columns([6, 1], vertical_alignment="center")
    with top_left:
        st.html('<span class="brand-badge">✦ ReMOTION • Patient Profile</span>')
    with top_right:
        if st.button("Log Out", key="logout_btn", use_container_width=True):
            st.session_state["user"] = None
            st.rerun()

    # 5. Patient Profile Hero Card
    st.html(
        f"""
        <div class="hero-card">
            <div class="profile-header">
                <div class="profile-identity">
                    <div class="avatar-circle">{initials}</div>
                    <div class="hero-text">
                        <div class="profile-badges">
                            <span class="role-pill">Patient Account</span>
                            <span class="id-pill">ID: #{safe_user_id}</span>
                        </div>
                        <h1>{safe_username}</h1>
                        <p>Welcome to ReMOTION! Review your care setup and select a rehabilitation module below.</p>
                    </div>
                </div>
                <div class="profile-summary-box">
                    <div class="summary-item">
                        <span class="summary-label">Rehab Mode</span>
                        <span class="summary-value">{care_mode}</span>
                    </div>
                </div>
            </div>
        </div>
        """
    )

    # 6. Rehabilitation Modules Section
    st.html('<div class="section-title">Assigned Rehabilitation Modules</div>')
    left_col, right_col = st.columns(2, gap="large")

    # Hand Strengthening
    with left_col:
        st.html(
            """
            <div class="exercise-card">
                <div class="card-img-wrapper">
                    <span class="tag tag-primary">Module 01 • Grip &amp; Flexion</span>
                    <img src="https://cdn.aarp.net/content/dam/aarpe/en/home/health/healthy-living/exercises-prevent-arthritis/_jcr_content/root/container_main/container_body_main/container_body3/container_body_cf/body_three_cf_one/par6/articlecontentfragme/cfimage.coreimg.50.932.jpeg/content/dam/aarp/health/conditions_treatments/2021/12/1140-finger-spread.jpg" alt="Hand Strengthening" />
                </div>
                <div class="card-body">
                    <h3>Hand Strengthening</h3>
                    <p>Full-hand opening and closing movement to improve finger flexion and grip strength.</p>
                    <div class="card-meta">
                        <span>🎯 Target: Finger Flexion</span>
                    </div>
                </div>
            </div>
            """
        )
        if st.button("Start Hand Strengthening", key="btn_strengthening", use_container_width=True):
            st.switch_page("view/hand-strengthening.py")

    # Hand Opposition
    with right_col:
        st.html(
            """
            <div class="exercise-card">
                <div class="card-img-wrapper">
                    <span class="tag tag-secondary">Module 02 • Fine Motor</span>
                    <img src="https://www.aarp.org/content/dam/aarp/health/conditions_treatments/2021/12/1140-finger-touch.jpg" alt="Hand Opposition" />
                </div>
                <div class="card-body">
                    <h3>Hand Opposition</h3>
                    <p>Thumb-to-fingertip touch sequence to restore fine motor coordination and dexterity.</p>
                    <div class="card-meta">
                        <span>🎯 Target: Thumb Opposition</span>
                    </div>
                </div>
            </div>
            """
        )
        if st.button("Start Hand Opposition", key="btn_opposition", use_container_width=True):
            st.switch_page("view/hand-opposition.py")

    # 7. Care Team & Data Privacy Section
    st.html('<div class="section-title" style="margin-top: 2.25rem;">Care Team &amp; Data Privacy</div>')
    therapist_col, privacy_col = st.columns([3, 2], gap="large")

    with therapist_col:
        if therapist:
            safe_therapist_name = html.escape(str(therapist["therapist_name"]))
            safe_ref_code = html.escape(str(therapist["referral_code"]))
            st.html(
                f"""
                <div class="info-card">
                    <div class="info-card-header">
                        <span class="info-icon info-icon-primary">🩺</span>
                        <div>
                            <h4>{safe_therapist_name}</h4>
                            <span class="info-subtitle">Assigned Physiotherapist • Referral Code: <strong>{safe_ref_code}</strong></span>
                        </div>
                    </div>
                    <p><strong>Progress Synced:</strong> Your quantitative exercise scores and repetitions are shared automatically with your physiotherapist.</p>
                </div>
                """
            )
        else:
            st.html(
                """
                <div class="info-card" style="border-bottom-left-radius: 0; border-bottom-right-radius: 0; border-bottom: none; padding-bottom: 1rem;">
                    <div class="info-card-header">
                        <span class="info-icon info-icon-primary">🩺</span>
                        <div>
                            <h4>No Assigned Physiotherapist</h4>
                            <span class="info-subtitle">Independent Home-Rehabilitation Mode</span>
                        </div>
                    </div>
                    <p>Have a clinic referral code? Link your physiotherapist below so your repetition counts and exercise scores sync with your care provider.</p>
                </div>
                """
            )
            with st.form("link_therapist_form"):
                new_code = st.text_input(
                    "Referral Code",
                    placeholder="e.g., PHY676767",
                    label_visibility="collapsed",
                )
                if st.form_submit_button("Link Physiotherapist", use_container_width=True):
                    cleaned_code = new_code.strip()
                    matched = get_therapist_by_referral_code(cleaned_code)
                    if matched:
                        update_patient_referral_code(user["user_id"], cleaned_code)
                        st.session_state["user"]["referral_code"] = cleaned_code
                        st.rerun()
                    else:
                        st.error("Invalid referral code. Please check with your physiotherapist.")


else:
    st.error("An error has occured. Please log in again :(")