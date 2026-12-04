"""
app_pages/login.py
-------------------
The login card shown on the first (splash) page. It has two modes:

    Sign In  -> email + password
    Sign Up  -> name + email + password + confirm password

The real work (database, password hashing) is done in utils/auth.py.
This file only draws the forms and reacts to the buttons.
"""

import streamlit as st

from utils import auth

MODES = ["Sign In", "Sign Up"]


# ----------------------------------------------------------------------
# Styling (only drawn on the splash page, where this card lives)
# ----------------------------------------------------------------------
_LOGIN_CSS = """
<style>
    /* Hide Streamlit's own toolbar / rainbow bar on the login screen */
    [data-testid="stToolbar"], [data-testid="stDecoration"] { display: none !important; }

    /* Make the hero title block more compact so the card fits on a laptop screen */
    .splash-eyebrow { margin-bottom: 0.8rem !important; padding: 5px 16px !important; }
    .splash-title { font-size: clamp(1.7rem, 2.6vw, 2.25rem) !important; margin-bottom: 0.5rem !important; }
    .splash-subtitle { font-size: 1rem !important; margin-bottom: 0.4rem !important; }

    /* ---------- Sign In | Sign Up switch (segmented control) ---------- */
    div[data-testid="stRadio"] { max-width: 440px; margin: 0 auto 0.8rem auto; }
    div[data-testid="stRadio"] div[role="radiogroup"] {
        display: flex !important;
        gap: 4px;
        padding: 4px;
        background: rgba(255,255,255,0.10);
        border: 1px solid rgba(255,255,255,0.20);
        border-radius: 999px;
        backdrop-filter: blur(6px);
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"] {
        flex: 1 1 0;
        justify-content: center;
        margin: 0 !important;
        padding: 9px 0 !important;
        background: transparent !important;
        border: none !important;
        border-radius: 999px !important;
        cursor: pointer;
        transition: background 0.15s ease;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child { display: none !important; }
    div[data-testid="stRadio"] label[data-baseweb="radio"] p {
        color: #cfe3ee !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
        text-align: center;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"]:hover { background: rgba(255,255,255,0.10) !important; }
    div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
        background: #ffffff !important;
        box-shadow: 0 2px 10px rgba(0,0,0,0.25);
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) p { color: #0b3d59 !important; }

    /* ---------- The card ---------- */
    div[data-testid="stForm"] {
        width: 100%;
        box-sizing: border-box;
        max-width: 440px;
        margin: 0 auto;
        background: #ffffff !important;
        border: none !important;
        border-radius: 22px !important;
        padding: 1.5rem 1.9rem 1.3rem 1.9rem !important;
        box-shadow: 0 28px 60px rgba(0,0,0,0.45), 0 0 0 1px rgba(255,255,255,0.10) !important;
    }
    div[data-testid="stForm"] [data-testid="stVerticalBlock"] { gap: 0.75rem !important; }
    .login-head { text-align: center; margin-bottom: 0.7rem; }
    .login-icon {
        width: 44px; height: 44px; margin: 0 auto 0.55rem auto;
        border-radius: 14px;
        background: linear-gradient(135deg, #0b7285 0%, #7048e8 100%);
        display: flex; align-items: center; justify-content: center;
        box-shadow: 0 8px 18px rgba(112,72,232,0.35);
    }
    .login-title { font-size: 1.35rem; font-weight: 800; color: #0b3d59; margin: 0; }
    .login-sub { font-size: 0.9rem; color: #5b7280; margin-top: 0.2rem; }

    /* Labels and input boxes */
    div[data-testid="stForm"] label p { color: #0b3d59 !important; font-weight: 600 !important; font-size: 0.88rem !important; }
    div[data-testid="stForm"] div[data-baseweb="input"] {
        background: #f3f8fb !important;
        border: 1.5px solid #d6e4ea !important;
        border-radius: 10px !important;
        transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    div[data-testid="stForm"] div[data-baseweb="input"]:focus-within {
        border-color: #0b7285 !important;
        background: #ffffff !important;
        box-shadow: 0 0 0 3px rgba(11,114,133,0.15) !important;
    }
    div[data-testid="stForm"] div[data-baseweb="base-input"] { background: transparent !important; }
    div[data-testid="stForm"] input { color: #0b3d59 !important; }
    div[data-testid="stForm"] input::placeholder { color: #8aa0ad !important; }
    div[data-testid="stForm"] [data-testid="stCaptionContainer"] { color: #5b7280 !important; }

    /* The submit button */
    div[data-testid="stForm"] .stFormSubmitButton > button,
    div[data-testid="stForm"] button[kind="secondaryFormSubmit"],
    div[data-testid="stForm"] button[kind="primaryFormSubmit"] {
        background: linear-gradient(135deg, #0b7285 0%, #7048e8 100%) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 12px !important;
        min-height: 3rem;
        font-size: 1rem !important;
        box-shadow: 0 8px 18px rgba(112,72,232,0.30) !important;
    }
    div[data-testid="stForm"] .stFormSubmitButton > button:hover { filter: brightness(1.08); transform: translateY(-1px); }
    div[data-testid="stForm"] .stFormSubmitButton > button p { color: #ffffff !important; font-weight: 700 !important; }

    /* Messages (success / error) sit on the dark page, so give them solid
       light backgrounds - Streamlit's default see-through ones are unreadable here */
    div[data-testid="stAlert"] { max-width: 440px; margin: 0.9rem auto 0 auto; }
    div[data-testid="stAlert"] [data-testid="stAlertContainer"] {
        border-radius: 12px; border: 1px solid transparent;
        box-shadow: 0 8px 20px rgba(0,0,0,0.25);
    }
    div[data-testid="stAlert"] p { font-weight: 600 !important; }
    div[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) [data-testid="stAlertContainer"] {
        background: #fdecec !important; border-color: #f3b4b4 !important;
    }
    div[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) p { color: #9b1c1c !important; }
    div[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) [data-testid="stAlertContainer"] {
        background: #e7f7ee !important; border-color: #a8dfc0 !important;
    }
    div[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) p { color: #14532d !important; }

    .login-foot {
        max-width: 440px; margin: 0.8rem auto 0 auto; text-align: center;
        font-size: 0.78rem; color: rgba(255,255,255,0.62) !important;
    }
</style>
"""

_ICON = (
    '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="white" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M12 3l7 3v5c0 4.5-3 8.2-7 10-4-1.8-7-5.5-7-10V6l7-3z"/>'
    '<path d="M9 12l2 2 4-4"/></svg>'
)


def _card_header(title: str, subtitle: str):
    """Icon + title at the top of the white card."""
    st.markdown(
        f"""
        <div class="login-head">
            <div class="login-icon">{_ICON}</div>
            <div class="login-title">{title}</div>
            <div class="login-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ----------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------
def _go_to_mode(mode: str):
    """Asks the page to switch to another mode on the next rerun.

    We can't change the radio's value after it is drawn, so we leave a
    note here and render_login() applies it BEFORE drawing the radio."""
    st.session_state["auth_goto"] = mode


def _login_success(user: dict):
    """Remember who logged in and move on to the real app."""
    st.session_state["user"] = user
    st.session_state["app_stage"] = "app"
    st.session_state["active_page"] = "Home"
    st.session_state.pop("auth_notice", None)


# ----------------------------------------------------------------------
# The two forms
# ----------------------------------------------------------------------
def _sign_in_form():
    notice = st.session_state.pop("auth_notice", None)
    if notice:
        st.success(notice)

    with st.form("signin_form"):
        _card_header("Welcome back", "Sign in to continue to your Digital Twin dashboard.")
        email = st.text_input("Email", placeholder="you@example.com")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        submitted = st.form_submit_button("Sign In", use_container_width=True)

    if submitted:
        ok, message, user = auth.sign_in(email, password)
        if ok:
            _login_success(user)
            st.rerun()
        else:
            st.error(message)


def _sign_up_form():
    with st.form("signup_form"):
        _card_header("Create your account", "It takes less than a minute.")
        name = st.text_input("Full name", placeholder="Your name")
        email = st.text_input("Email", placeholder="you@example.com")
        password = st.text_input("Password", type="password", placeholder="Create a password")
        confirm = st.text_input("Confirm password", type="password", placeholder="Re-enter the password")
        st.caption("At least 8 characters, with upper and lower case letters and a number.")
        submitted = st.form_submit_button("Create Account", use_container_width=True)

    if submitted:
        ok, message = auth.sign_up(name, email, password, confirm)
        if ok:
            st.session_state["auth_notice"] = message
            _go_to_mode("Sign In")
            st.rerun()
        else:
            st.error(message)


# ----------------------------------------------------------------------
# Public function used by splash.py
# ----------------------------------------------------------------------
def render_login():
    """Draws the login card (Sign In / Sign Up)."""
    st.markdown(_LOGIN_CSS, unsafe_allow_html=True)
    st.session_state.setdefault("auth_mode", "Sign In")
    if "auth_goto" in st.session_state:
        st.session_state["auth_mode"] = st.session_state.pop("auth_goto")

    # No st.columns here: splash.py already places this card in a centered column.
    mode = st.radio(
        "Account action",
        MODES,
        key="auth_mode",
        horizontal=True,
        label_visibility="collapsed",
    )
    if mode == "Sign In":
        _sign_in_form()
    else:
        _sign_up_form()

    st.markdown(
        '<div class="login-foot">Passwords are stored as salted hashes. Educational project.</div>',
        unsafe_allow_html=True,
    )
