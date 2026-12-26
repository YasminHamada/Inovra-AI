
import streamlit as st
from pathlib import Path
from ui.upload import render_upload
from ui.invoice_review import render_invoice_review
from ui.analysis_report import render_price_analysis
from ui.style import render_brand, render_sidebar_status


st.set_page_config(
    page_title="Inovra AI",
    page_icon="🧾",
    layout="wide"
)

st.markdown(
    """
    <style>
    /* Header takes the same color as the page */
    [data-testid="stHeader"] {
        background: transparent !important;
    }

    /* Hide Deploy button and the three-dots menu */
    [data-testid="stAppDeployButton"],
    [data-testid="stMainMenu"] {
        display: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# 1. Load Custom Theme
# --------------------------------------------------

css_file = Path(__file__).parent / "style.css"

with open(css_file, encoding="utf-8") as f:
    st.markdown(
        f"<style>{f.read()}</style>",
        unsafe_allow_html=True
    )


# --------------------------------------------------
# 2. Initialize Session State
# --------------------------------------------------

default_values = {
    "invoice_data": None,
    "invoice_pages": [],
    "review_invoice": None,
    "extraction_validation": None,
    "math_validation": None,
    "approval_status": False,
    "approved_invoice": None,
    "approved_with_errors": False,
    "selected_page": "Upload Invoice"
}

for key, value in default_values.items():

    if key not in st.session_state:
        st.session_state[key] = value


# --------------------------------------------------
# 3. Sidebar Navigation
# --------------------------------------------------

pages = [
    "Upload Invoice",
    "Invoice Review",
    "Price Analysis"
]


def on_nav_change():

    st.session_state["selected_page"] = (
        st.session_state["main_navigation"]
    )


# Sync only for programmatic navigation
# (when another page changes selected_page)

if (
    st.session_state.get("main_navigation")
    != st.session_state["selected_page"]
):

    st.session_state["main_navigation"] = (
        st.session_state["selected_page"]
    )


icons = {
    "Upload Invoice": ":material/upload_file:",
    "Invoice Review": ":material/fact_check:",
    "Price Analysis": ":material/monitoring:",
}

with st.sidebar:

    render_brand()
    render_sidebar_status()

    st.radio(
        "Navigation",
        pages,
        key="main_navigation",
        on_change=on_nav_change,
        format_func=lambda p: f"{icons[p]}  {p}",
        label_visibility="collapsed"
    )

# --------------------------------------------------
# 4. Main Application
# --------------------------------------------------

page = st.session_state["selected_page"]


if page == "Upload Invoice":

    render_upload()


elif page == "Invoice Review":

    render_invoice_review()


elif page == "Price Analysis":

    render_price_analysis()
