
import hashlib
import streamlit as st
from utils.pdf_handler import pdf_to_images
from services.extraction import extract_invoice
from utils.preprocessing import preprocess_image
from ui.style import render_header, render_steps

def reset_invoice_state():
    """
    Reset data related to the previous invoice.
    This is called when the user uploads a different file.
    """

    keys_to_reset = [
        "invoice_data",
        "invoice_pages",
        "review_invoice",
        "extraction_validation",
        "math_validation",
        "approval_status",
        "approved_invoice",
        "approved_with_errors",
        "invoice_items_editor",
        "supplier_name_input",
        "invoice_number_input",
        "invoice_date_input",
        "subtotal_input",
        "tax_input",
        "total_input",
        "acknowledge_errors",
        "saved_invoice_result",
        "validation_updated"
    ]

    for key in keys_to_reset:
        st.session_state.pop(key, None)


def render_upload():

    #st.title("Invoice Processing")
    render_header()
    st.write(
        "Upload a supplier invoice to extract its information "
        "and analyze its prices."
    )

    uploaded_file = st.file_uploader(
        "Upload Invoice",
        type=["pdf", "png", "jpg", "jpeg"],
        key="invoice_uploader"
    )
    if not uploaded_file:
        render_steps()

    # No file uploaded yet
    if uploaded_file is None:

        if st.session_state.get("invoice_data"):
            st.info(
                "An invoice has already been extracted. "
                "You can continue to Invoice Review from the navigation."
            )

        return

    file_bytes = uploaded_file.getvalue()

    # Identify the uploaded file
    file_signature = hashlib.md5(file_bytes).hexdigest()

    # Reset previous invoice data only if a different file is uploaded
    if st.session_state.get("uploaded_file_signature") != file_signature:

        reset_invoice_state()

        st.session_state["uploaded_file_signature"] = file_signature

    file_extension = uploaded_file.name.split(".")[-1].lower()

    st.divider()
    st.subheader("Original Invoice")

    # --------------------------------------------------
    # 1. Process PDF or image
    # --------------------------------------------------

    try:

        if file_extension == "pdf":

            invoice_pages = pdf_to_images(file_bytes)

            if not invoice_pages:
                st.error("No pages found in the PDF.")
                return

        else:

            invoice_pages = [file_bytes]

        # Save original pages in session state
        st.session_state["invoice_pages"] = invoice_pages

        # Display original invoice
        for page_number, page_bytes in enumerate(
            invoice_pages,
            start=1
        ):

            st.image(
                page_bytes,
                caption=f"Original Invoice - Page {page_number}",
                use_container_width=True
            )

    except Exception as e:

        st.error(f"Could not process invoice: {e}")
        return

    st.divider()

   

   
    # --------------------------------------------------
    # 2. Extract Invoice & Navigate to Review
    # --------------------------------------------------

    if st.button(
        "Review Data",
        type="primary",
        use_container_width=True
    ):

        extracted_pages = []

        try:

            with st.spinner(
                "..."
            ):

                for page_bytes in invoice_pages:

                    # Preprocess each page
                    processed_image = preprocess_image(page_bytes)

                    # Extract information
                    invoice_data = extract_invoice(
                        processed_image
                    )

                    extracted_pages.append(invoice_data)

            # Save extracted data
            st.session_state["invoice_data"] = extracted_pages

            # Reset previous review and validation
            st.session_state["review_invoice"] = None
            st.session_state["extraction_validation"] = None
            st.session_state["math_validation"] = None
            st.session_state["approval_status"] = False
            st.session_state["approved_invoice"] = None
            st.session_state["approved_with_errors"] = False
            st.session_state["acknowledge_errors"] = False
            st.session_state["saved_invoice_result"] = None

            # Navigate directly to Invoice Review
            st.session_state["selected_page"] = "Invoice Review"

            st.rerun()

        except Exception as e:

            st.error(f"Invoice extraction failed: {e}")

            st.session_state["invoice_data"] = None
