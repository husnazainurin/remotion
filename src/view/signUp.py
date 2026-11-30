import streamlit as st
from pathlib import Path


from database.users import create_account, get_list_users
from database.therapists import get_referral_list


# Page configuration
st.set_page_config(
    page_title="Sign Up | ReMOTION",
    page_icon="🤚",
    layout="wide",
)


# Load external styling sheet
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


load_css("signUp.css")

# Branding header
st.html(
    """
    <div class="signup-brand">

        <div class="brand-symbol">R</div>

        <div class="brand-name">
            Re<span>MOTION</span>
        </div>

    </div>
    """
)


# Horizontal layout
left_space, signup_column, right_space = st.columns(
    [1, 1.2, 1]
)


with signup_column:

    # Heading
    st.html(
        """
        <div class="signup-heading">

            <div class="signup-eyebrow">
                Nice to meet you!
            </div>

            <h1>
                Create your
                <br>
                <span class="gradient-text">
                    ReMOTION account.
                </span>
            </h1>

            <p>
                Because you deserve a second chance.
            </p>

        </div>
        """
    )


    # Registration container
    with st.container (key='form', border= True):

        # Detail form
        with st.form("signup_form"):

            full_name = st.text_input(
                "Full name",
                placeholder="Enter your full name",
            )

            username = st.text_input(
                "Username",
                placeholder="Choose a username",
            )

            password = st.text_input(
                "Password",
                placeholder="Create a password",
                type="password",
            )

            confirm_password = st.text_input(
                "Confirm password",
                placeholder="Re-enter your password",
                type="password",
            )

            referral_code = None

            referral_code = st.text_input(
                "Therapist referral code (optional)",
                placeholder="Enter your therapist's referral code",
            )


            # Submit button
            signup_button = st.form_submit_button(
                "Create account",
                use_container_width=True,
            )


        # Login redirection
        st.html(
            """
            <div class="login-caption">
                Already have an account?
            </div>
            """
        )

        login_button = st.button(
            "Log in instead",
            use_container_width=True,
            key='login_button',
        )


# VALIDATION
if signup_button:
    errors = []

    # Validate required fields are filled

    if not full_name.strip():
        errors.append("Please enter your full name.")

    if not username.strip():
        errors.append("Please enter a username.")

    if not password:
        errors.append("Please enter a password.")


    # Validate usernames length and is unique
    if username.strip():

        if len(username.strip()) < 4:
            errors.append(
                "Username must contain at least 4 characters."
            )

        if len(username.strip()) > 50:
            errors.append(
                "Username cannot exceed 50 characters."
            )




    # Validate password length and confirmation
    if password:
        if len(password) < 8:
            errors.append(
                "Password must contain at least 8 characters."
            )

        if password != confirm_password:
            errors.append(
                "Passwords do not match."
            )


    # Validate name length
    if full_name.strip() and len(full_name.strip()) > 100:
        errors.append(
            "Full name cannot exceed 100 characters."
        )


    

    # Create account if no error

    if not errors:
        try:

            new_user_id = create_account(
                username=username.strip(),
                password=password.strip(),
                role_id=2, # Patient
                full_name=full_name.strip(),
                referral_code= referral_code.strip() if referral_code.strip() else None
                )


            st.success(
                "Your account has been created successfully!"
            )

            st.session_state["registration_complete"] = True


            st.balloons()


        except ValueError as e:

            st.error(str(e))


        except Exception as e:

            st.error(
                "Something went wrong while creating your account. "
                "Please try again."
            )

            # Log the actual exception 
            print(f"Registration error: {e}")


    else:
        for error in errors:
            st.error(error)


# Redirect to login after registration is complete
if login_button:

    st.switch_page("view/logIn.py")


if st.session_state.get("registration_complete", False):

    if st.button("Continue to log in", use_container_width=True):

        st.session_state.pop("registration_complete", None)

        st.switch_page("view/logIn.py")
