import streamlit as st


# Role definitions
THERAPIST = 1
PATIENT = 2
ADMIN = 3



def require_login():

    user = st.session_state.get("user")

    if not user:
        st.error("Please log in to access this page.")
        st.switch_page("view/logIn.py")
        st.stop()

    return user


def require_role(allowed_roles):

    user = require_login()

    if user["role_id"] not in allowed_roles:

        st.error(
            "You do not have permission to access this page."
        )

        st.switch_page("view/profile.py")
        st.stop()

    return user