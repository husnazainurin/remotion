import html
import base64
from pathlib import Path

import streamlit as st

from database.patients import (
    get_patient_info,
    update_patient_referral_code,
    get_rom,
    get_patient_feedback,
)
from database.therapists import get_therapist
from services.permissions import PATIENT, require_role


user = require_role([PATIENT])

st.session_state["patient_info"] = get_patient_info(st.session_state["user"]["user_id"])
patient_id = st.session_state["patient_info"]["patient_id"]
rom = get_rom(patient_id)

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
IMAGE_DIR = ROOT_DIR / "assets" / "images"


def image_to_base64(image_path: Path):
    """Convert a local image into a base64 string for custom HTML components."""
    if not image_path.exists():
        return None

    with open(image_path, "rb") as image_file:
        encoded_image = base64.b64encode(image_file.read()).decode("utf-8")

    extension = image_path.suffix.lower()
    mime_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }
    mime_type = mime_types.get(extension, "image/jpeg")
    return f"data:{mime_type};base64,{encoded_image}"


def render_image(image_path: Path, alt_text: str = ""):
    """Return an HTML image tag if the image exists."""
    image_data = image_to_base64(image_path)
    if image_data:
        return f"""
            <img
                src="{image_data}"
                alt="{alt_text}"
                class="custom-image"
            >
        """
    return """
        <div class="image-placeholder">
            <span>IMAGE PLACEHOLDER</span>
        </div>
    """


@st.dialog("Session Feedback")
def show_feedback_dialog(session_date, feedback_text):
    """Pop-out modal displaying therapist feedback for a single session."""
    st.caption(f"Session Date: {session_date}")
    st.markdown("---")
    st.write(feedback_text)
    if st.button("Close", use_container_width=True):
        st.rerun()


exercise1_image = render_image(
    IMAGE_DIR / "hand-strengthening.png",
    "Hand Strengthening Exercise",
)
exercise2_image = render_image(
    IMAGE_DIR / "hand-opposition.png",
    "Hand Opposition Exercise",
)

# Page Configuration
st.set_page_config(
    page_title="Patient Profile | ReMOTION",
    layout="wide",
)


def load_css(file_name):
    """Load an external CSS stylesheet."""
    css_path = Path(__file__).resolve().parent.parent.parent / "css" / file_name
    if css_path.exists():
        css_content = css_path.read_text(encoding="utf-8")
        st.html(f"<style>{css_content}</style>")


load_css("profile.css")

# Session State Guard
if "user" in st.session_state and st.session_state["user"] is not None:
    user = st.session_state["user"]

    if st.session_state["patient_info"]["therapist_id"] is not None:
        care_mode = "Therapist-Supervised"
    else:
        care_mode = "Independent Home Rehab"

    # Patient Profile Hero Card
    st.html(
        f"""
        <div class="hero-card">
            <div class="profile-header">
                <div class="profile-identity">
                    <div class="hero-text">
                        <h1>{st.session_state['patient_info']['patient_name']}</h1>
                        <p>Welcome to ReMOTION! Review your care setup and select a rehabilitation module below.</p>
                    </div>
                </div>
            </div>
        </div>
        """
    )

    # ── Therapist Feedback by Session ────────────────────────────────────────
    st.html('<div class="section-title">Therapist Feedback by Session</div>')
    feedback_list = get_patient_feedback(patient_id)

    if feedback_list:
        for idx, entry in enumerate(feedback_list):
            session_date = entry["date"]
            feedback_text = entry["feedback"]
            safe_date = html.escape(str(session_date))

            with st.container():
                info_col, btn_col = st.columns([4, 1], vertical_alignment="center")
                with info_col:
                    st.html(
                        f"""
                        <div class="info-card" style="margin-bottom: 0.75rem;">
                            <div class="info-card-header" style="margin-bottom: 0;">
                                <span class="info-icon info-icon-primary">💬</span>
                                <div>
                                    <h4>Session on {safe_date}</h4>
                                    <span class="info-subtitle">Therapist feedback available</span>
                                </div>
                            </div>
                        </div>
                        """
                    )
                with btn_col:
                    if st.button("See Feedback", key=f"btn_feedback_{idx}", use_container_width=True):
                        show_feedback_dialog(session_date, feedback_text)
    else:
        st.html(
            """
            <div class="info-card" style="margin-bottom: 1.5rem;">
                <div class="info-card-header">
                    <span class="info-icon info-icon-primary">💬</span>
                    <div>
                        <h4>No Feedback Yet</h4>
                        <span class="info-subtitle">Your physiotherapist's session feedback will appear here once added.</span>
                    </div>
                </div>
            </div>
            """
        )

    # ── 6. Rehabilitation Modules Section ────────────────────────────────────
    st.html('<div class="section-title">Assigned Rehabilitation Modules</div>')

    # Check if at least one joint value (excluding patient_id) is not None
    has_rom = bool(rom) and any(
        value is not None
        for key, value in rom.items()
        if key != "patient_id"
    )

    with st.container():
        if not has_rom:
            st.html(
                f"""
                <div class="exercise-card">
                    <div class="card-body">
                        <h3>Measure your Range of Motion</h3>
                        <p>It seems like you have not initialize your Range of Motion yet. Start now to get tailored prescription!</p>
                        <div class="card-meta">
                            <span>🎯 Target: ROM Estimation</span>
                        </div>
                    </div>
                </div>
                """
            )
        else:
            st.html(
                f"""
                <div class="exercise-card">
                    <div class="card-body">
                        <h3>Update ROM</h3>
                        <p>Feeling like you're improving? Test and update your ROM here!</p>
                        <div class="card-meta">
                            <span>🎯 Target: ROM Estimation</span>
                        </div>
                    </div>
                </div>
                """
            )

        if st.button("Start ROM Test", key="btn_rom", use_container_width=True):
            st.switch_page("view/rom_estimation.py")

    left_col, right_col = st.columns(2, gap="large")

    # Hand Strengthening
    with left_col:
        st.html(
            f"""
            <div class="exercise-card">
                <div class="card-img-wrapper">
                    {exercise1_image}
                    <span class="tag tag-primary">Module 01 • Grip &amp; Flexion</span>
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
            f"""
            <div class="exercise-card">
                <div class="card-img-wrapper">
                    <span class="tag tag-secondary">Module 02 • Fine Motor</span>
                    {exercise2_image}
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
        if st.button("Start Hand Opposition ", key="btn_opposition", use_container_width=True):
            st.switch_page("view/hand-opposition.py")

    # ── 7. Care Team & Data Privacy Section ──────────────────────────────────
    st.html('<div class="section-title" style="margin-top: 2.25rem;">Care Team &amp; Data Privacy</div>')
    therapist_col, privacy_col = st.columns([3, 2], gap="large")

    with therapist_col:
        if st.session_state["patient_info"]["therapist_id"]:
            safe_therapist_name = html.escape(str(st.session_state["patient_info"]["therapist_name"]))
            safe_ref_code = html.escape(str(st.session_state["patient_info"]["referral_code"]))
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
                    matched = get_therapist(cleaned_code)
                    if matched:
                        update_patient_referral_code(user["user_id"], cleaned_code)
                        st.session_state["user"]["referral_code"] = cleaned_code
                        st.rerun()
                    else:
                        st.error("Invalid referral code. Please check with your physiotherapist.")
else:
    st.error("An error has occured. Please log in again :(")