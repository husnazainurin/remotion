from pathlib import Path
import streamlit as st

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="FAQs | ReMOTION",
    layout="wide",
)

# ============================================================
# PATH & CSS CONFIGURATION
# ============================================================

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
CSS_PATH = ROOT_DIR / "css" / "faqs.css"


def load_css(file_path: Path):
    """Load an external CSS stylesheet into Streamlit."""
    if file_path.exists():
        css_content = file_path.read_text(encoding="utf-8")
        st.html(f"<style>{css_content}</style>")


load_css(CSS_PATH)

# ============================================================
# FAQ DATA
# ============================================================

FAQ_CATEGORIES = [
    {
        "number": "01",
        "title": "Getting Started & Equipment",
        "items": [
            {
                "question": "What equipment do I need to use ReMOTION?",
                "answer": (
                    "You only need a laptop or desktop computer with a working webcam "
                    "and an internet connection. No wearable sensors, gloves, or physical "
                    "markers are required."
                ),
            },
            {
                "question": "How should I set up my camera and lighting for accurate tracking?",
                "answer": (
                    "Sit in a well-lit room with light facing your hands rather than behind you. "
                    "Position your hand roughly 50 to 60 cm from the webcam against a plain "
                    "background, and keep your full hand and wrist visible inside the camera frame."
                ),
            },
            {
                "question": "Can I use ReMOTION on a mobile phone or tablet?",
                "answer": (
                    "ReMOTION is designed primarily for desktop and laptop web browsers to ensure "
                    "a wide camera field of view and stable real-time hand landmark processing."
                ),
            },
        ],
    },
    {
        "number": "02",
        "title": "Rehabilitation Exercises & Tracking",
        "items": [
            {
                "question": "What exercises are currently supported?",
                "answer": (
                    "ReMOTION currently provides two guided modules: Hand Strengthening "
                    "(full-hand opening and closing for finger flexion and grip strength) and "
                    "Hand Opposition (thumb-to-fingertip touch sequence for fine motor coordination)."
                ),
            },
            {
                "question": "How does ReMOTION evaluate my hand movements?",
                "answer": (
                    "The platform uses markerless computer vision to detect 21 hand landmarks "
                    "in real time, measuring joint angles, range of motion, and fingertip distances "
                    "to count valid repetitions and assess movement consistency."
                ),
            },
            {
                "question": "What if the system does not detect my hand or miscounts a repetition?",
                "answer": (
                    "Pause briefly, spread your fingers so all five digits are clearly visible "
                    "without overlapping, and perform each movement slowly through its full "
                    "range of motion."
                ),
            },
        ],
    },
    {
        "number": "03",
        "title": "Physiotherapist Connection & Care Modes",
        "items": [
            {
                "question": "Do I need a physiotherapist to use ReMOTION?",
                "answer": (
                    "No. You can practice independently in Home-Rehabilitation Mode to track your "
                    "own sessions, or link your profile to a supervising physiotherapist at any time."
                ),
            },
            {
                "question": "How do I link my account to my physiotherapist?",
                "answer": (
                    "Open your Patient Profile, scroll to the Care Team & Data Privacy section, "
                    "enter the referral code provided by your physiotherapist, and select Link Physiotherapist."
                ),
            },
            {
                "question": "What information can my physiotherapist see?",
                "answer": (
                    "Once linked, your physiotherapist can review your completed sessions, "
                    "repetition counts, and movement assessment scores to monitor your recovery."
                ),
            },
        ],
    },
    {
        "number": "04",
        "title": "Safety, Medical Disclaimer & Privacy",
        "items": [
            {
                "question": "What should I do if I feel pain or discomfort during an exercise?",
                "answer": (
                    "Stop the exercise immediately and rest. ReMOTION is an exercise assessment "
                    "support tool and does not replace professional medical advice—consult your "
                    "doctor or physiotherapist before resuming."
                ),
            },
            {
                "question": "Is my webcam video recorded or saved?",
                "answer": (
                    "Webcam frames are processed in real time solely to extract hand landmark "
                    "coordinates and compute exercise metrics. Raw video footage is not stored "
                    "or shared."
                ),
            },
        ],
    },
]

# ============================================================
# HERO HEADER
# ============================================================

st.html(
    """
    <section class="faq-hero">
        <div class="faq-eyebrow">HELP &amp; SUPPORT</div>
        <h1 class="faq-title">
            Frequently Asked <span class="gradient-text">Questions.</span>
        </h1>
        <p class="faq-subtitle">
            Everything you need to know about camera setup, hand tracking,
            physiotherapist linking, and safety on ReMOTION.
        </p>
    </section>
    """
)

# ============================================================
# FAQ CATEGORIES & EXPANDERS
# ============================================================

for category in FAQ_CATEGORIES:
    st.html(
        f"""
        <div class="faq-category-header">
            <span class="category-number">{category["number"]}</span>
            <h2>{category["title"]}</h2>
        </div>
        """
    )

    for item in category["items"]:
        with st.expander(item["question"]):
            st.markdown(f"<p class='faq-answer'>{item['answer']}</p>", unsafe_allow_html=True)

# ============================================================
# BOTTOM CALLOUT
# ============================================================

st.html(
    """
    <div class="faq-contact-card">
        <h3>Still have questions?</h3>
        <p>Our care support team is ready to help with your rehabilitation setup, device calibration, or referral code.</p>
    </div>
    """
)

if st.button("Contact Us →", key="btn_faq_contact", use_container_width=True):
    st.session_state["scroll_to_contact"] = True
    st.switch_page("view/home.py")  # Update path if home.py is in your root folder (e.g., "home.py")
