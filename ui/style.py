import pandas as pd
import streamlit as st
from html import escape


NOTICE_COLORS = {
    "info": ("#0F766E", "#FFFFFF"),
    "success": ("#15803D", "#F0FDF4"),
    "error": ("#B91C1C", "#FEF2F2"),
    "warning": ("#B45309", "#FFFBEB"),
}

STATUS_STYLES = {
    "Price Increased": ("▲", "#B91C1C", "#FEF2F2"),
    "Price Decreased": ("▼", "#15803D", "#F0FDF4"),
    "No Change": ("●", "#0F766E", "#E3F1EE"),
    "Unmatched Item": ("?", "#B45309", "#FFFBEB"),
}


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');

/* Page */
[data-testid="stHeader"] { background:transparent !important; }
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"] { display:none !important; }
h1, h2, h3, .hero, .card { font-family:'Poppins',sans-serif !important; }

/* Header */
.hero { display:flex; align-items:center; gap:20px; padding:28px 32px; border-radius:18px;
        background:linear-gradient(135deg,#0F766E,#102D31); margin-bottom:24px; }
.logo { width:64px; height:64px; border-radius:16px; background:#fff; color:#0F766E;
        display:flex; align-items:center; justify-content:center;
        font-size:40px; font-weight:700; flex-shrink:0; }
.hero-title { color:#fff; font-size:30px; font-weight:700; }
.hero-sub { color:#CDE7E3; font-size:15px; }

/* Step cards */
.cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr));
         gap:16px; margin-top:24px; }
.card { background:#fff; border:1px solid #D5E8E5; border-radius:14px; padding:20px;
        color:#12302C; font-size:14px; }
.num { width:32px; height:32px; border-radius:50%; background:#E3F1EE; color:#0F766E;
       display:flex; align-items:center; justify-content:center; font-weight:600;
       margin-bottom:10px; }

/* Tables */
[data-testid="stDataFrame"] { border:1px solid #BFDDD8; border-radius:14px; overflow:hidden;
        box-shadow:0 4px 16px rgba(15,118,110,.08); }

/* Sidebar brand */
.brand { display:flex; align-items:center; gap:12px; padding-bottom:20px; margin-bottom:12px;
        border-bottom:1px solid rgba(255,255,255,.12); font-family:'Poppins',sans-serif; }
.brand-logo { width:46px; height:46px; border-radius:13px; flex-shrink:0; color:#fff;
        background:linear-gradient(135deg,#2DD4BF,#0F766E); display:flex;
        align-items:center; justify-content:center; font-size:28px; }
.brand-name { color:#fff; font-size:21px; font-weight:700; }
.brand-sub { color:#9FC7C1; font-size:11px; }

/* Sidebar navigation */
[data-testid="stSidebar"] div[role="radiogroup"] { gap:8px; }
[data-testid="stSidebar"] div[role="radiogroup"] label {
        width:100%; margin:0; padding:11px 14px; border-radius:12px;
        cursor:pointer; transition:all .2s; }
[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child,
[data-testid="stSidebar"] div[role="radiogroup"] label div:has(+ div p),
[data-testid="stSidebar"] div[role="radiogroup"] label div:has(+ input + div) { display:none; }
[data-testid="stSidebar"] div[role="radiogroup"] label p {
        font-family:'Poppins',sans-serif; font-size:15px; color:#D7ECE9; }
[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
        background:rgba(255,255,255,.08); }
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) { background:#0F766E; }
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
        color:#fff; font-weight:600; }

/* Cards */
.st-key-info_card, .st-key-items_card, .st-key-save_card {
        background:#fff; border:1px solid #D5E8E5 !important; border-radius:18px;
        border-top:5px solid #0F766E !important; padding:24px;
        box-shadow:0 6px 20px rgba(15,118,110,.08); }
.st-key-info_card h3, .st-key-items_card h3, .st-key-save_card h3 {
        color:#0F766E; font-size:22px; }
.st-key-info_card label p { font-weight:600; color:#35615C; font-size:13px; }
.st-key-info_card input { background:#F2F8F6 !important; }

/* Buttons */
.st-key-update_btn button,
.st-key-check_btn button,
.st-key-save_btn button {
        height:52px !important; min-height:52px !important;
        border-radius:12px !important; font-weight:600; }
.st-key-update_btn button { background:#fff; color:#0F766E; border:2px solid #0F766E; }
.st-key-update_btn button:hover { background:#E3F1EE; }
</style>
"""


def render_brand():
    """Sidebar logo. Also loads the CSS for every page."""
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        '<div class="brand"><div class="brand-logo">✚</div><div>'
        '<div class="brand-name">Inovra AI</div>'
        '<div class="brand-sub">Intelligent Invoice Processing</div></div></div>',
        unsafe_allow_html=True,
    )


def render_header(
    title="Inovra AI",
    subtitle="Upload a supplier invoice to extract its data and analyze its prices.",
):
    st.markdown(
        '<div class="hero"><div class="logo">✚</div><div>'
        f'<div class="hero-title">{title}</div>'
        f'<div class="hero-sub">{subtitle}</div></div></div>',
        unsafe_allow_html=True,
    )


def render_steps():
    steps = [
        ("Upload", "Add a PDF or image of the invoice."),
        ("Review", "Check the extracted items and totals."),
        ("Analyze", "Compare prices and spot differences."),
    ]
    cards = "".join(
        f'<div class="card"><div class="num">{i}</div><b>{title}</b><br>{text}</div>'
        for i, (title, text) in enumerate(steps, 1)
    )
    st.markdown(f'<div class="cards">{cards}</div>', unsafe_allow_html=True)


def render_notice(icon, title, text, kind="info"):
    color, background = NOTICE_COLORS[kind]
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:14px;background:{background};'
        f'border:1px solid {color}33;border-left:5px solid {color};'
        'border-radius:12px;padding:14px 18px;margin-bottom:12px;">'
        f'<div style="width:34px;height:34px;border-radius:50%;background:{color};'
        'color:#fff;display:flex;align-items:center;justify-content:center;'
        f'font-weight:600;flex-shrink:0;">{escape(str(icon))}</div>'
        '<div>'
        f'<div style="font-weight:600;font-size:15px;color:{color};">{escape(str(title))}</div>'
        f'<div style="font-size:13px;color:#334155;">{escape(str(text))}</div>'
        '</div></div>',
        unsafe_allow_html=True,
    )


def _stat_cards(items):
    """items: list of (label, value, color, background)"""
    cards = "".join(
        f'<div style="background:{bg};border:1px solid #D5E8E5;border-top:4px solid {color};'
        'border-radius:14px;padding:16px 18px;">'
        f'<div style="font-size:13px;color:#52706C;">{escape(str(label))}</div>'
        f'<div style="font-size:28px;font-weight:700;color:{color};">{escape(str(value))}</div>'
        '</div>'
        for label, value, color, bg in items
    )
    st.markdown(
        '<div style="display:grid;gap:14px;margin-bottom:20px;'
        f'grid-template-columns:repeat(auto-fit,minmax(160px,1fr));">{cards}</div>',
        unsafe_allow_html=True,
    )


def render_analysis_header(invoice_number, supplier_id, invoice_date):
    render_header("Price Analysis", "Compare this invoice with previous prices.")
    _stat_cards([
        ("Invoice Number", invoice_number, "#0F766E", "#FFFFFF"),
        ("Supplier ID", supplier_id, "#0F766E", "#FFFFFF"),
        ("Invoice Date", invoice_date, "#0F766E", "#FFFFFF"),
    ])


def render_overview(df: pd.DataFrame):
    counts = df["Status"].value_counts()
    _stat_cards([
        (f"{icon} {status}", counts.get(status, 0), color, bg)
        for status, (icon, color, bg) in STATUS_STYLES.items()
    ])


def render_comparison(df: pd.DataFrame):
    def status_style(value):
        if value not in STATUS_STYLES:
            return ""
        _, color, bg = STATUS_STYLES[value]
        return f"color:{color};background-color:{bg};font-weight:600"

    with st.container(border=True, key="items_card"):
        st.subheader(":material/compare_arrows: Product Price Comparison")

        choice = st.segmented_control(
            "Filter", ["All", *STATUS_STYLES], default="All",
            label_visibility="collapsed",
        )
        view = df if choice in (None, "All") else df[df["Status"] == choice]

        columns = ["Product", "Status", "Previous Price", "Current Price",
                   "Difference", "Change (%)", "Previous Invoice"]
        styled = (
            view[columns].style
            .map(status_style, subset=["Status"])
            .format("{:.2f}", subset=["Previous Price", "Current Price"], na_rep="—")
            .format("{:+.2f}", subset=["Difference"], na_rep="—")
            .format("{:+.2f}%", subset=["Change (%)"], na_rep="—")
            .format(na_rep="—", subset=["Previous Invoice"])
        )
        st.dataframe(styled, hide_index=True, width="stretch")


def render_report(summary, insights, recommendations):
    def card(title, body, color):
        st.markdown(
            '<div style="background:#fff;border:1px solid #D5E8E5;'
            f'border-left:5px solid {color};border-radius:14px;padding:18px 22px;'
            'margin-bottom:14px;color:#12302C;">'
            f'<div style="font-size:17px;font-weight:600;color:{color};margin-bottom:8px;">'
            f'{title}</div>{body}</div>',
            unsafe_allow_html=True,
        )

    def bullets(rows):
        return "<ul>" + "".join(f"<li>{escape(str(r))}</li>" for r in rows) + "</ul>"

    st.subheader(":material/auto_awesome: AI Analysis Report")
    card("Executive Summary", escape(str(summary)), "#0F766E")
    card("Key Insights", bullets(insights), "#1D4ED8")
    card("Recommendations", bullets(recommendations), "#B45309")

def render_sidebar_status():
    state = st.session_state
    checks = (state.get("extraction_validation"), state.get("math_validation"))

    steps = [
        ("Uploaded", bool(state.get("invoice_data"))),
        ("Checked", all(checks)),
        ("Saved", bool(state.get("saved_invoice_result"))),
    ]

    rows = "".join(
        '<div style="display:flex;align-items:center;gap:10px;margin-bottom:10px;">'
        '<div style="width:22px;height:22px;border-radius:50%;font-size:12px;'
        'display:flex;align-items:center;justify-content:center;'
        f'border:2px solid {"#2DD4BF" if done else "#4B6B6E"};'
        f'background:{"#2DD4BF" if done else "transparent"};color:#102D31;">'
        f'{"✓" if done else ""}</div>'
        f'<span style="font-size:13px;color:{"#fff" if done else "#8FB0B2"};">{name}</span>'
        '</div>'
        for name, done in steps
    )

    box = ("background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);"
           "border-radius:14px;padding:16px;margin-top:16px;"
           "font-family:Poppins,sans-serif;")
    label = "font-size:12px;color:#9FC7C1;margin-bottom:10px;"

    st.markdown(
        f'<div style="{box}"><div style="{label}">Progress</div>{rows}</div>',
        unsafe_allow_html=True,
    )

    invoice = state.get("review_invoice")
    if invoice:
        st.markdown(
            f'<div style="{box}"><div style="{label}">Current invoice</div>'
            '<div style="color:#fff;font-size:14px;" dir="auto">'
            f'{escape(str(invoice.get("supplier_name") or "Unknown supplier"))}</div>'
            '<div style="color:#9FC7C1;font-size:12px;">'
            f'#{escape(str(invoice.get("invoice_number") or "-"))}</div>'
            '<div style="color:#2DD4BF;font-size:24px;font-weight:700;margin-top:8px;">'
            f'{float(invoice.get("total") or 0):,.2f} EGP</div></div>',
            unsafe_allow_html=True,
        )    