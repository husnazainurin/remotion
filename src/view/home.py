import base64
from pathlib import Path
import streamlit as st
from database.users import get_leaderboard_scores
from view.chatbot import render_chatbot
from css.css_loader import load_css


# ============================================================
# PATH CONFIGURATION
# ============================================================

# Keep this consistent with your existing project structure.
ROOT_DIR = Path(__file__).resolve().parent.parent.parent



# Image assets location
IMAGE_DIR = ROOT_DIR / "assets" / "images"

# ============================================================
# Styling sheet for home
HOME = ROOT_DIR / "css" / "home_style.css"
load_css(HOME)



# ============================================================
# IMAGE HELPER
# ============================================================

def image_to_base64(image_path: Path):
    """
    Convert a local image into a base64 string.

    This allows local images to be displayed inside
    custom HTML components.
    """

    if not image_path.exists():
        return None

    with open(image_path, "rb") as image_file:
        encoded_image = base64.b64encode(
            image_file.read()
        ).decode("utf-8")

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

# ============================================================
# UNIFIED HERO BANNER + LEADERBOARD ARENA SECTION
# ============================================================

banner_image = render_image(
    IMAGE_DIR / "mainpage_banner.png",
    "ReMOTION rehabilitation application preview",
)


def build_podium_board(records):
    if not records:
        return '<div class="lb-empty">No scores recorded yet. Be the first to play!</div>'

    # Always show slots in podium order: #2 (left), #1 (center), #3 (right)
    podium_order = [2, 1, 3]
    podium_html = '<div class="podium-row">'

    for rank in podium_order:
        if len(records) >= rank:
            player = records[rank - 1]
            username = str(player["username"])
            score = int(player["score"])
            initial = username[:1].upper()
            podium_html += f"""
                <div class="podium-card rank-{rank}">
                    <div class="podium-badge badge-{rank}">{rank}</div>
                    <div class="podium-avatar avatar-{rank}">{initial}</div>
                    <div class="podium-name" title="{username}">{username}</div>
                    <div class="podium-score">{score}</div>
                </div>
            """
        else:
            podium_html += f"""
                <div class="podium-card rank-{rank} empty-slot">
                    <div class="podium-badge badge-{rank}">{rank}</div>
                    <div class="podium-avatar empty-avatar">?</div>
                    <div class="podium-name">Open Spot</div>
                    <div class="podium-score">—</div>
                </div>
            """
    podium_html += "</div>"

    # Runner-up rows (#4, #5, #6)
    runners_html = ""
    if len(records) > 3:
        runners_html = '<div class="runner-list">'
        for idx, player in enumerate(records[3:6], start=4):
            username = str(player["username"])
            score = int(player["score"])
            initial = username[:1].upper()
            runners_html += f"""
                <div class="runner-row">
                    <div class="runner-left">
                        <span class="runner-rank">{idx}</span>
                        <span class="runner-avatar">{initial}</span>
                        <span class="runner-name">{username}</span>
                    </div>
                    <div class="runner-score">{score}</div>
                </div>
            """
        runners_html += "</div>"

    return podium_html + runners_html


try:
    leaderboard_data = get_leaderboard_scores()
except Exception:
    leaderboard_data = {"balloon": [], "bubble": []}

balloon_board_html = build_podium_board(leaderboard_data["balloon"])
bubble_board_html = build_podium_board(leaderboard_data["bubble"])

st.html(
    f"""
    <div class="hero-arena-master">

        <!-- Abstract Ambient Mesh & Glowing Rings -->
        <svg class="master-abstract-bg" viewBox="0 0 1440 1200" fill="none" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none">
            <defs>
                <linearGradient id="waveGrad1" x1="0" y1="0" x2="1440" y2="1200" gradientUnits="userSpaceOnUse">
                    <stop offset="0%" stop-color="#9498FF" stop-opacity="0.30"/>
                    <stop offset="50%" stop-color="#777CE8" stop-opacity="0.08"/>
                    <stop offset="100%" stop-color="#FFC694" stop-opacity="0.28"/>
                </linearGradient>
                <pattern id="dotGrid" width="38" height="38" patternUnits="userSpaceOnUse">
                    <circle cx="2" cy="2" r="1.2" fill="#9498FF" fill-opacity="0.20"/>
                </pattern>
            </defs>

            <rect width="1440" height="1200" fill="url(#dotGrid)"/>
            <path d="M-100 580 C 340 440, 720 760, 1540 520" stroke="url(#waveGrad1)" stroke-width="2.5"/>
            <path d="M-100 660 C 400 510, 780 840, 1540 610" stroke="url(#waveGrad1)" stroke-width="1.5"/>
            <path d="M-100 1020 C 420 1160, 960 800, 1540 1000" stroke="url(#waveGrad1)" stroke-width="2"/>
            <circle cx="1280" cy="640" r="200" stroke="#FFC694" stroke-opacity="0.14" stroke-width="1.5"/>
            <circle cx="1280" cy="640" r="135" stroke="#9498FF" stroke-opacity="0.16" stroke-width="1" stroke-dasharray="6 6"/>
            <circle cx="150" cy="1040" r="220" stroke="#9498FF" stroke-opacity="0.14" stroke-width="1.5"/>
        </svg>

        <!-- 1. HERO BANNER -->
        <section class="banner-section">

            <div class="banner-content">

                <div class="banner-eyebrow">
                    YOUR JOURNEY BEGINS HERE
                </div>

                <h1 class="banner-title">
                    Recovery,
                    <br>
                    <span class="gradient-text">reimagined.</span>
                </h1>

                <div class="banner-caption">
                    <span>Because everyone deserves a second chance.</span>
                </div>

                <p class="banner-description">
                    ReMOTION is an intelligent rehabilitation platform
                    designed to support hand exercise assessment through
                    markerless gesture recognition and movement analysis.
                </p>

                <div class="banner-buttons">

                    <a href="#about" class="primary-button">
                        Discover ReMOTION
                        <span>↗</span>
                    </a>

                    <a href="#developers" class="secondary-button">
                        Meet the team
                    </a>

                </div>

            </div>

            <div class="banner-visual">

                <div class="visual-glow"></div>

                <div class="banner-image-container">
                    {banner_image}
                </div>

                <div class="floating-label label-top">
                    <span class="label-icon">✦</span>
                    <div>
                        <strong>Intelligent Assessment</strong>
                        <small>Movement analysis</small>
                    </div>
                </div>

                <div class="floating-label label-bottom">
                    <span class="label-icon peach-icon">↗</span>
                    <div>
                        <strong>Quantified Progress</strong>
                        <small>Exercise monitoring</small>
                    </div>
                </div>

                <div class="visual-number">
                    <span>R</span>
                </div>

            </div>

        </section>

        <!-- 2. LEADERBOARD ARENA -->
        <section class="leaderboard-arena-wrap" id="leaderboard">
            <div class="arena-inner-content">
                <div class="section-label">
                    <span class="section-number">01</span>
                    <span>LEADERBOARD ARENA</span>
                </div>

                <div class="section-heading-row">
                    <div>
                        <h2 class="section-title">
                            Top <span class="gradient-text">performers.</span>
                        </h2>
                        <p class="section-subtitle">
                            Dare to challenge the best? Beat the clock and take the #1 spot.
                        </p>
                    </div>
                </div>

                <div class="arena-grid">

                    <div class="arena-panel">
                        <div class="arena-panel-header">
                            <div class="arena-title-group">
                                <div class="arena-icon">🎈</div>
                                <div>
                                    <h3>Balloon Pump</h3>
                                    <p>Hand Flexion &amp; Extension</p>
                                </div>
                            </div>
                            <span class="arena-pill">TOP 6</span>
                        </div>
                        {balloon_board_html}
                    </div>

                    <div class="arena-panel">
                        <div class="arena-panel-header">
                            <div class="arena-title-group">
                                <div class="arena-icon peach">🫧</div>
                                <div>
                                    <h3>Bubble Pop</h3>
                                    <p>Thumb Opposition</p>
                                </div>
                            </div>
                            <span class="arena-pill peach">TOP 6</span>
                        </div>
                        {bubble_board_html}
                    </div>

                </div>
            </div>
        </section>

    </div>
    """
)

render_chatbot()
# ============================================================
# INTRODUCTION SECTION
# ============================================================
st.html(
    """
    <section class="about-section reveal" id="about">

        <div class="section-label">
            <span class="section-number">02</span>
            <span>ABOUT THE PROJECT</span>
        </div>

        <div class="about-grid">

            <div class="about-heading">
                <h2>
                    Movement is more
                    <span class="gradient-text">than motion.</span>
                </h2>
            </div>

            <div class="about-content">

                <p class="about-lead">
                    A smarter approach to rehabilitation,
                    built around meaningful movement.
                </p>

                <p class="about-description">
                    ReMOTION aims to makes hand physical therapy simpler, 
                    more engaging, and accessible from home.

                    Using just a standard webcam, our smart web platform
                    tracks your hand movements in real time, guides you
                    through interactive therapy exercises, and turns daily
                    recovery into a motivating, game-like experience. All of
                    these while keeping your progress safely tracked in the cloud. 
                </p>

                <div class="feature-list">

                <details class="feature-item" name="remotion-features">
                <summary class="feature-header">
                <span class="feature-index">02</span>
                <span>Real-time, markerless hand tracking</span>
                <span class="feature-arrow">↗</span>
                </summary>
                <div class="feature-details">
                <p>Uses your standard webcam to capture hand landmarks via <strong>MediaPipe</strong> and classify gestures with a trained <strong>Support Vector Machine (SVM)</strong> model with no wearable sensors required.</p>
                <ul class="feature-bullets">
                <li><strong>Exercise Modules:</strong> Hand Flexion &amp; Extension, and Thumb Opposition &amp; Repositioning.</li>
                <li><strong>Validated Accuracy:</strong> MediaPipe-SVM outperformed MediaPipe-LSTM in comparative testing with <strong>99.86% accuracy</strong> and <strong>4.37% MAPE</strong>.</li>
                </ul>
                </div>
                </details>

                <details class="feature-item" name="remotion-features">
                <summary class="feature-header">
                <span class="feature-index">02</span>
                <span>Fun, Guided Exercises</span>
                <span class="feature-arrow">↗</span>
                </summary>
                <div class="feature-details">
                <p>Turns repetitive physical therapy into interactive <strong>1-minute mini-games</strong> designed to boost motivation and keep users consistent throughout recovery:</p>
                <ul class="feature-bullets">
                <li><strong>Balloon Pump (Hand Flexion &amp; Extension):</strong> Extending the palm inflates a virtual balloon and every 5 pumps pops it, earning points for each pump and pop.</li>
                <li><strong>Bubble Pop (Thumb Opposition):</strong> On-screen cues highlight a target finger; pinching that finger with the thumb pops the bubble to score points.</li>
                </ul>
                </div>
                </details>

                <details class="feature-item" name="remotion-features">
                <summary class="feature-header">
                <span class="feature-index">03</span>
                <span>Cloud Progress Tracking</span>
                <span class="feature-arrow">↗</span>
                </summary>
                <div class="feature-details">
                <p>Powered by <strong>Azure SQL</strong>, every patient's exercise results are securely stored and synced in real time to support seamless remote care:</p>
                <ul class="feature-bullets">
                <li><strong>Real-Time Therapist Monitoring:</strong> Allows assigned therapists to track and review patient recovery progress remotely at any time.</li>
                <li><strong>Fewer Clinic Visits:</strong> Reduces the need for frequent in-person meetups, making rehabilitation more convenient and accessible for both patients and therapists.</li>
                </ul>
                </div>
                </details>

                </div>

            </div>

        </div>

    </section>
    """
)


# ============================================================
# DEVELOPERS SECTION
# ============================================================

st.html(
    """
    <section class="developers-section reveal" id="developers">

        <div class="section-label">
            <span class="section-number">03</span>
            <span>THE PEOPLE BEHIND REMOTION</span>
        </div>

        <div class="section-heading-row">

            <div>
                <h2 class="section-title">
                    Meet the <span class="gradient-text">team.</span>
                </h2>

                <p class="section-subtitle">
                    Three minds. One shared vision.
                </p>
            </div>

        </div>

    </section>
    """
)


# Developer information.
# Replace the names, roles, and images below.

developers = [
    {
        "name": "Nurul Husna binti Zainurin",
        "role": "Final Year Student, KICT, IIUM, Gombak",
        "image": "dev_husna.png",
        "position": "Developer"
    },
    {
        "name": "Norhanim Fatihah binti Ahmad",
        "role": "Final Year Student, KICT, IIUM, Gombak",
        "image": "dev_hanim.png",
        "position": "Developer"
    },
    {
        "name": "Ts. Dr. Ahmad Anwar bin Zainuddin",
        "role": "Asst. Professor, KICT, IIUM, Gombak",
        "image": "sv_dranwar.png",
        "position": "Supervisor"
    }

    
]


dev_columns = st.columns(4, gap="large")
fill_column = [dev_columns[0], dev_columns[1], dev_columns[2]]

for column, developer in zip(fill_column, developers):
    with column:

        developer_image = render_image(
            IMAGE_DIR / developer["image"],
            developer["name"],
        )

        st.html(
            f"""

            <div class = "developer-card-eyebrow">
                                {developer['position']}
            </div>
            
            <div class="developer-card reveal">

                <div class="developer-image-wrapper">
                    {developer_image}

                </div>


                <div class="developer-information">

                    <div>
                        <h3>{developer["name"]}</h3>
                        <p>{developer["role"]}</p>
                    </div>

                </div>

            </div>
            """,
        )


# ============================================================
# COLLABORATORS SECTION
# ============================================================

collab_photos = [
    {"image": "colab.jpeg", "caption": "Institut Endokrin, Hospital Putrajaya"},
    {"image": "collab2.jpeg", "caption": "Clinical Consultation Session"},
    {"image": "collab3.jpeg", "caption": "System Discussion & Requirement Review"},
    {"image": "collab4.jpg", "caption": "Initial Visit"},
]

photos_html = ""
for photo in collab_photos:
    img_tag = render_image(IMAGE_DIR / photo["image"], photo["caption"])
    photos_html += f"""
        <div class="collab-photo-card">
            {img_tag}
            <div class="collab-photo-badge">{photo["caption"]}</div>
        </div>
    """
st.html(
    f"""
    <section class="collaborators-section reveal" id="collaborators">

        <div class="section-label">
            <span class="section-number">04</span>
            <span>OUR COLLABORATORS</span>
        </div>

        <div class="collaborator-container">

            <div class="collaborator-text">

                <h2>
                    Better together.
                </h2>

                <p>
                    ReMOTION is developed in collaboration with clinical specialists at
                    <strong>Institut Endokrin, Hospital Putrajaya</strong>, aligning our
                    automated hand exercises and remote progress tracking with real-world
                    rehabilitation practices.
                </p>

                <div class="collaborator-caption">
                    COLLABORATION &nbsp; / &nbsp; RESEARCH &nbsp; / &nbsp; IMPACT
                </div>

            </div>

            <div class="collaborator-gallery count-{len(collab_photos)}">
                {photos_html}
            </div>

        </div>

    </section>
    """,
)


# ============================================================
# FOOTER
# ============================================================

st.html(
    """
    <footer id="contact-us" class="home-footer">

        <div class="footer-brand">
            <span class="footer-symbol">R</span>
            <span>ReMOTION</span>
        </div>

        <p>
            Need help with your rehabilitation setup or referral code? Reach out to our care support team.
        </p>

        <div class="footer-contact">
            <span>📧 <a href="mailto:h.zainurin@student.iium.edu.my">h.zainurin@student.iium.edu.my</a></span>
            <span>📧 <a href="mailto:norhanim.ahmad@student.iium.edu.my">norhanim.ahmad@student.iium.edu.my</a></span>
            <span>📞 +6011-3725 0955</span>
            <span>🕒 Mon – Fri, 9:00 AM – 6:00 PM</span>
        </div>

        <span class="footer-year">
            © 2026 ReMOTION • All Rights Reserved
        </span>

    </footer>
    """
)

if st.session_state.pop("scroll_to_contact", False):
    st.components.v1.html(
        """
        <script>
            const target = window.parent.document.getElementById("contact-us");
            if (target) {
                target.scrollIntoView({ behavior: "smooth" });
            }
        </script>
        """,
        height=0,
    )