import json
import pandas as pd
import streamlit as st

from services.database import (
    get_invoice_data,
    get_previous_prices
)

from services.price_analysis import (
    compare_invoice_prices,
    generate_price_analysis
)
from ui.style import (
    render_analysis_header, render_overview,
    render_comparison, render_report,
)


def render_price_analysis():

    saved_result = st.session_state.get("saved_invoice_result")

    if not st.session_state.get("approval_status") or not saved_result:
        st.info("Please review and save an invoice first.")
        return

    invoice_id = saved_result["invoice_id"]

    # Initialize analysis state
    if "price_analysis_result" not in st.session_state:
        st.session_state["price_analysis_result"] = None

    if "price_comparison_data" not in st.session_state:
        st.session_state["price_comparison_data"] = None

    if "analyzed_invoice_id" not in st.session_state:
        st.session_state["analyzed_invoice_id"] = None

    # Reset analysis if another invoice was saved
    if st.session_state["analyzed_invoice_id"] != invoice_id:
        st.session_state["price_analysis_result"] = None
        st.session_state["price_comparison_data"] = None
        st.session_state["analyzed_invoice_id"] = invoice_id

    # Retrieve saved invoice
    current_invoice = get_invoice_data(invoice_id)

    if current_invoice is None:
        st.error("Could not retrieve the saved invoice.")
        return

    render_analysis_header(
        current_invoice["invoice_number"],
        current_invoice["supplier_id"],
        str(current_invoice["invoice_date"])
    )

    # Generate Analysis
    if st.button(
        "Generate Price Analysis",
        type="primary",
        key="save_btn",
        icon=":material/monitoring:",
        width="stretch"
    ):

        try:

            with st.spinner("..."):
                previous_prices = get_previous_prices(current_invoice)

                comparison_data = compare_invoice_prices(
                    current_invoice,
                    previous_prices
                )

                st.session_state["price_comparison_data"] = comparison_data

            with st.spinner("..."):
                response = generate_price_analysis(
                    comparison_data,
                    current_invoice
                )

                analysis_result = json.loads(response)

                required_keys = {
                    "executive_summary",
                    "insights",
                    "recommendations"
                }

                if not required_keys.issubset(analysis_result):
                    raise ValueError(
                        "The AI response does not contain all required fields."
                    )

                st.session_state["price_analysis_result"] = analysis_result

        except Exception as e:

            st.error(f"Price analysis failed: {e}")
            return

    comparison_data = st.session_state["price_comparison_data"]
    analysis_result = st.session_state["price_analysis_result"]

    if comparison_data is None:
        return

    comparison_df = pd.DataFrame(comparison_data)

    if comparison_df.empty:
        st.info("This invoice has no items to compare.")
    else:
        # Price Statistics
        render_overview(comparison_df)

        # Price Comparison Table
        render_comparison(comparison_df)

    # AI Analysis Report
    if analysis_result:

        render_report(
            analysis_result["executive_summary"],
            analysis_result["insights"],
            analysis_result["recommendations"]
        )