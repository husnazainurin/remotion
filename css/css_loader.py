import streamlit as st
from pathlib import Path

def load_css(file_path: Path):
    """Load an external CSS file into Streamlit."""

    if file_path.exists():
        css_content = file_path.read_text(encoding="utf-8")

        st.markdown(
            f"<style>{css_content}</style>",
            unsafe_allow_html=True,
        )
    else:
        st.warning(f"CSS file not found: {file_path}")