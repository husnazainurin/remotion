import streamlit as st
from pathlib import Path
import sys

st.set_page_config(page_title="ReMOTION", page_icon=":raised_hand:", layout="wide")


ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

user = st.session_state.get("user")
is_logged_in = user is not None
is_therapist = is_logged_in and user.get("role_id") == 1


home_page = st.Page("view/home.py", title="Home", icon=":material/home:", default=True)
logIn_page = st.Page(
    "view/logIn.py",
    title="Login",
    icon=":material/login:",
    visibility="hidden" if is_logged_in else "visible",
)
signUp_page = st.Page("view/signUp.py", title="Sign Up", visibility="hidden")
faqs_page = st.Page("view/faqs.py", title="FAQs", icon=":material/help:")
profile_page = st.Page(
    "view/profile.py",
    title="Profile",
    icon=":material/person:",
    visibility="visible" if (is_logged_in and not is_therapist) else "hidden",
)
hand_strengthening_page = st.Page(
    "view/hand-strengthening.py",
    title="Hand Strengthening",
    visibility="hidden",
)



hand_opposition_page = st.Page(
    "view/hand-opposition.py",
    title="Hand Opposition",
    visibility="hidden", 
)

rom_estimation_page = st.Page(
    "view/rom_estimation.py",
    title="ROM Estimation",
    visibility="hidden", 
)

log_out_page = st.Page(
    'view/log_out.py',
    title = 'Log Out',
    visibility= 'visible' if (is_logged_in) else 'hidden',
)

dashboard_page = st.Page("view/overview_dashboard.py", title="Dashboard", visibility="visible" if (is_logged_in and is_therapist) else "hidden")
report = st.Page("view/individual_report.py", title="Report", visibility = 'hidden')

bubble = st.Page("view/bubble_pop.py", title="Bubble Pop Game", icon="🫧", visibility="visible" if (is_logged_in and not is_therapist) else "hidden")
balloon = st.Page("view/balloon_pump.py", title="Balloon Pump Game", icon="🎈", visibility="visible" if (is_logged_in and not is_therapist) else "hidden")

pg = st.navigation(
    [
        home_page,
        logIn_page,
        signUp_page,
        profile_page,
        dashboard_page,
        report,
        hand_strengthening_page,
        hand_opposition_page,
        rom_estimation_page,
        faqs_page,
        log_out_page,
        bubble,
        balloon
    ],
    position="top",
)
pg.run()