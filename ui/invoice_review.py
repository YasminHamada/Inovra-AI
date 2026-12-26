
import io
import time
import pandas as pd
import streamlit as st
from copy import deepcopy
from PIL import Image, ImageDraw
from services.database import save_invoice
from ui.style import render_header, render_notice

from services.validation import (
    validate_invoice_extraction,
    validate_invoice_math
)


ITEM_COLUMNS = {
    "name_raw": st.column_config.TextColumn("Item", width="large"),
    "quantity": st.column_config.NumberColumn("Qty", format="%g"),
    "unit_price": st.column_config.NumberColumn("Unit price", format="%.2f"),
    "discount_pct": st.column_config.NumberColumn("Discount", format="%g%%"),
    "line_total": st.column_config.NumberColumn("Total (EGP)", format="%.2f"),
}

# --------------------------------------------------
# 1. Combine extracted pages
# --------------------------------------------------

def combine_invoice_pages(extracted_pages):

    if not extracted_pages:
        return None

    # Single invoice dictionary
    if isinstance(extracted_pages, dict):

        invoice = extracted_pages.copy()

        invoice["items"] = [
            {
                **item,
                "_page_index": item.get("_page_index", 0)
            }
            for item in invoice.get("items", [])
        ]

        invoice.setdefault("field_bboxes", {})
        invoice.setdefault("_field_bbox_pages", {})

        return invoice

    if not isinstance(extracted_pages, list):
        return None

    invoice = extracted_pages[0].copy()

    all_items = []
    field_bbox_pages = {}
    all_field_bboxes = {}

    # Combine all pages
    for page_index, page in enumerate(extracted_pages):

        if not isinstance(page, dict):
            continue

        # Combine items
        for item in page.get("items", []):

            item = item.copy()
            item["_page_index"] = page_index

            all_items.append(item)

        # Combine invoice-level bounding boxes
        for field, bbox in page.get("field_bboxes", {}).items():

            if bbox:

                all_field_bboxes[field] = bbox
                field_bbox_pages[field] = page_index

    invoice["items"] = all_items

    # Store all bounding boxes
    invoice["field_bboxes"] = all_field_bboxes
    invoice["_field_bbox_pages"] = field_bbox_pages

    # Use the last available financial values
    for field in ["subtotal", "tax", "total"]:

        for page in reversed(extracted_pages):

            if (
                isinstance(page, dict)
                and page.get(field) is not None
            ):

                invoice[field] = page[field]
                break

    return invoice


# --------------------------------------------------
# 2. Draw error markers on invoice image
# --------------------------------------------------

def draw_error_markers(image_bytes, errors):

    image = Image.open(
        io.BytesIO(image_bytes)
    ).convert("RGB")

    draw = ImageDraw.Draw(image)

    width, height = image.size

    for error in errors:

        if not isinstance(error, dict):
            continue

        bbox = error.get("bbox")

        if not isinstance(bbox, dict):
            continue

        x_min = bbox.get("x_min")
        y_min = bbox.get("y_min")
        x_max = bbox.get("x_max")
        y_max = bbox.get("y_max")

        if None in (x_min, y_min, x_max, y_max):
            continue

        try:

            left = int(float(x_min) / 1000 * width)
            top = int(float(y_min) / 1000 * height)
            right = int(float(x_max) / 1000 * width)
            bottom = int(float(y_max) / 1000 * height)

        except (TypeError, ValueError):
            continue

        # Keep coordinates inside image
        left = max(0, min(left, width - 1))
        right = max(0, min(right, width - 1))
        top = max(0, min(top, height - 1))
        bottom = max(0, min(bottom, height - 1))

        if right <= left or bottom <= top:
            continue

        draw.rectangle(
            [left, top, right, bottom],
            outline="red",
            width=max(3, width // 400)
        )

    return image


# --------------------------------------------------
# 3. Collect validation errors
# --------------------------------------------------

def get_all_errors():

    extraction_result = st.session_state.get(
        "extraction_validation"
    )

    math_result = st.session_state.get(
        "math_validation"
    )

    errors = []

    if isinstance(extraction_result, dict):

        errors.extend(
            extraction_result.get("errors", [])
        )

    if isinstance(math_result, dict):

        errors.extend(
            math_result.get("errors", [])
        )

    return errors


# --------------------------------------------------
# 4. Check validation result structure
# --------------------------------------------------

def is_valid_validation_result(result):

    return (
        isinstance(result, dict)
        and "is_valid" in result
        and isinstance(result["is_valid"], bool)
        and "errors" in result
        and isinstance(result["errors"], list)
    )


# --------------------------------------------------
# 5. Format field names for display
# --------------------------------------------------

def format_field_name(field):

    if not field:
        return "General Invoice Data"

    field_names = {
        "supplier_name": "Supplier Name",
        "invoice_number": "Invoice Number",
        "invoice_date": "Invoice Date",
        "subtotal": "Subtotal",
        "tax": "Tax",
        "total": "Total",
        "name_raw": "Item Name",
        "quantity": "Quantity",
        "unit_price": "Unit Price",
        "discount_pct": "Discount",
        #"line_total": "Item Total"
    }

    return field_names.get(
        field,
        str(field).replace("_", " ").title()
    )


# --------------------------------------------------
# 6. Invoice Review Page
# --------------------------------------------------

def render_invoice_review():

    #st.title("Invoice Review")
    render_header("Invoice Review", "Check the extracted data before approving it.")

    extracted_pages = st.session_state.get("invoice_data")

    if not extracted_pages:

        st.info("Please upload and extract an invoice first.")
        return

    invoice = combine_invoice_pages(extracted_pages)
  
    if invoice is None:

        st.warning("No extracted invoice data found.")
        return

    # Initialize review invoice
    if st.session_state.get("review_invoice") is None:

        st.session_state["review_invoice"] = deepcopy(invoice)

    invoice = st.session_state["review_invoice"]

    # --------------------------------------------------
    # 7. Original Invoice and Error Markers
    # --------------------------------------------------

    st.subheader("Invoice Image")

    invoice_pages = st.session_state.get(
        "invoice_pages", []
    )

    errors = get_all_errors()

    # Display invoice pages with error markers
    for page_index, page_bytes in enumerate(invoice_pages):

        page_errors = []

        for error in errors:

            item_index = error.get("item_index")

            if item_index is not None:

                items = invoice.get("items", [])

                if 0 <= item_index < len(items):

                    item_page = items[item_index].get(
                        "_page_index", 0
                    )

                    if item_page == page_index:
                        page_errors.append(error)

            else:

                field = error.get("field")

                field_page = invoice.get(
                    "_field_bbox_pages", {}
                ).get(field, 0)

                if field_page == page_index:
                    page_errors.append(error)

        marked_image = draw_error_markers(
            page_bytes,
            page_errors
        )

        st.image(
            marked_image,
            caption=f"Invoice Page {page_index + 1}",
            use_container_width=True
        )

    st.divider()

    # --------------------------------------------------
    # 8. Error Details
    # --------------------------------------------------

    if errors:

        render_notice(
            "!",
            f"Invoice needs review ({len(errors)})",
            "Please check the details below.",
            "error"
        )

        for index, error in enumerate(errors, start=1):

            title = format_field_name(error.get("field"))
            item_index = error.get("item_index")

            if item_index is not None:
                title = f"{title} · Item {item_index + 1}"

            render_notice(
                index,
                title,
                error.get("message", "An issue was detected."),
                "warning"
            )

    elif (
        is_valid_validation_result(
            st.session_state.get("extraction_validation")
        )
        and is_valid_validation_result(
            st.session_state.get("math_validation")
        )
    ):

        render_notice(
            "✓",
            "Invoice verified",
            "All details and calculations are correct. You can save the invoice.",
            "success"
        )

    else:

        render_notice(
            "i",
            "Review the data",
            "Edit if needed, click Update, then Check Invoice."
        )

    # --------------------------------------------------
    # 9. Invoice Information
    # --------------------------------------------------

    with st.container(border=True, key="info_card"):

        st.subheader(":material/receipt_long: Invoice Information")

        col1, col2 = st.columns(2)

        with col1:

            supplier_name = st.text_input(
                "Supplier Name",
                value=invoice.get("supplier_name") or "",
                key="supplier_name_input"
            )

            invoice_number = st.text_input(
                "Invoice Number",
                value=invoice.get("invoice_number") or "",
                key="invoice_number_input"
            )

            subtotal = st.number_input(
                "Subtotal",
                min_value=0.0,
                value=float(invoice.get("subtotal") or 0),
                step=0.01,
                key="subtotal_input"
            )

        with col2:

            invoice_date = st.text_input(
                "Invoice Date (YYYY-MM-DD)",
                value=invoice.get("invoice_date") or "",
                key="invoice_date_input"
            )

            tax = st.number_input(
                "Tax",
                min_value=0.0,
                value=float(invoice.get("tax") or 0),
                step=0.01,
                key="tax_input"
            )

            total = st.number_input(
                "Total",
                min_value=0.0,
                value=float(invoice.get("total") or 0),
                step=0.01,
                key="total_input"
            )
    # --------------------------------------------------
    # 10. Invoice Items
    # --------------------------------------------------

    with st.container(border=True, key="items_card"):

        st.subheader(":material/medication: Invoice Items")

        items = invoice.get("items", [])

        item_metadata = [
            {
                "bbox": item.get("bbox"),
                "_page_index": item.get("_page_index", 0)
            }
            for item in items
        ]

        visible_items = [
            {
                key: value
                for key, value in item.items()
                if key not in ["bbox", "_page_index", "raw_line_text"]
            }
            for item in items
        ]

        items_df = pd.DataFrame(visible_items)

        edited_items = st.data_editor(
            items_df,
            num_rows="dynamic",
            width="stretch",
            key="invoice_items_editor",
            column_config={
                "name_raw": st.column_config.TextColumn("Item", width="large"),
                "quantity": st.column_config.NumberColumn("Qty", format="%g"),
                "unit_price": st.column_config.NumberColumn("Unit price", format="%.2f"),
                "discount_pct": st.column_config.NumberColumn("Discount", format="%g%%"),
                "line_total": st.column_config.NumberColumn("Total (EGP)", format="%.2f"),
            }
        )

    # --------------------------------------------------
    # 11. Build Updated Invoice
    # --------------------------------------------------

    updated_items = edited_items.to_dict(
    orient="records"
   )

# Convert Pandas NaN values to None
    for item in updated_items:

     discount = item.get("discount_pct")

     if pd.isna(discount):
        item["discount_pct"] = None


    for index, item in enumerate(updated_items):

        if index < len(item_metadata):

            item["bbox"] = item_metadata[index]["bbox"]

            item["_page_index"] = (
                item_metadata[index]["_page_index"]
            )

        else:

            item["bbox"] = None
            item["_page_index"] = 0

    updated_invoice = {
        "supplier_name": supplier_name.strip(),
        "invoice_number": invoice_number.strip(),
        "invoice_date": invoice_date.strip(),
        "subtotal": subtotal,
        "tax": tax,
        "total": total,
        "items": updated_items,
        "field_bboxes": invoice.get("field_bboxes", {}),
        "_field_bbox_pages": invoice.get(
            "_field_bbox_pages", {}
        )
    }
   
    # --------------------------------------------------
    # 12. Update Invoice & Validate
    # --------------------------------------------------
    col_update, col_check = st.columns(2)

    update_clicked = col_update.button(
        "Update Invoice",
        key="update_btn",
        icon=":material/sync:",
        width="stretch"
    )

    check_clicked = col_check.button(
        "Check Invoice",
        key="check_btn",
        type="primary",
        icon=":material/fact_check:",
        width="stretch"
    )

    if update_clicked or check_clicked:

        extraction_result = None
        math_result = None

        if check_clicked:
            try:
                extraction_result = validate_invoice_extraction(updated_invoice)
                math_result = validate_invoice_math(updated_invoice)
            except Exception as e:
                st.error("Validation failed.")
                st.exception(e)
                st.stop()

            if not (
                is_valid_validation_result(extraction_result)
                and is_valid_validation_result(math_result)
            ):
                st.error("Validation returned an unexpected result.")
                st.stop()

        st.session_state["extraction_validation"] = extraction_result
        st.session_state["math_validation"] = math_result
        st.session_state["approval_status"] = False
        st.session_state["approved_invoice"] = None
        st.session_state["approved_with_errors"] = False
        st.session_state["acknowledge_errors"] = False
        st.session_state["saved_invoice_result"] = None
        st.session_state["review_invoice"] = deepcopy(updated_invoice)

        # Reset the table so added rows aren't duplicated
        st.session_state.pop("invoice_items_editor", None)

        st.rerun() 
    
    # --------------------------------------------------
    # 13. Save Invoice to Database
    # --------------------------------------------------

    extraction_result = st.session_state.get("extraction_validation")
    math_result = st.session_state.get("math_validation")

    if not (
        is_valid_validation_result(extraction_result)
        and is_valid_validation_result(math_result)
    ):
        render_notice(
            "2",
            "Validate before saving",
            "Click Check Invoice to validate the data.."
        )
        return

    has_errors = (
        not extraction_result["is_valid"]
        or not math_result["is_valid"]
    )

    saved_result = st.session_state.get("saved_invoice_result")

    if saved_result is not None:
        render_notice(
            "✓",
            "Invoice saved",
            f"Invoice ID: {saved_result['invoice_id']} · "
            f"Supplier ID: {saved_result['supplier_id']}",
            "success"
        )
        return

    with st.container(border=True, key="save_card"):

        st.subheader(":material/save: Save Invoice")

        acknowledge_errors = False

        if has_errors:
            render_notice(
                "!",
                "Some issues were found",
                "Correct them, or confirm that you want to save as-is.",
                "warning"
            )
            acknowledge_errors = st.checkbox(
                "I have reviewed the errors and want to save this invoice as-is.",
                key="acknowledge_errors"
            )
        else:
            render_notice(
                "✓", "Ready to save", "No issues were found.", "success"
            )

        save_clicked = st.button(
            "Save Invoice",
            type="primary",
            key="save_btn",
            icon=":material/check_circle:",
            width="stretch",
            disabled=has_errors and not acknowledge_errors
        )

    if not save_clicked:
        return

    try:
        invoice_to_save = deepcopy(updated_invoice)

        extraction_check = validate_invoice_extraction(invoice_to_save)
        math_check = validate_invoice_math(invoice_to_save)

        if not (
            is_valid_validation_result(extraction_check)
            and is_valid_validation_result(math_check)
        ):
            st.error("Cannot save: validation returned an unexpected result.")
            st.json({"extraction": extraction_check, "math": math_check})
            st.stop()

        final_errors = extraction_check["errors"] + math_check["errors"]

        if final_errors and not acknowledge_errors:
            render_notice(
                "!",
                "The data has changed",
                "Click Update Invoice again to review the new issues.",
                "error"
            )
            return

        fields = [
            "supplier_name", "invoice_number", "invoice_date",
            "subtotal", "tax", "total"
        ]
        item_fields = [
            "raw_line_text", "name_raw", "quantity",
            "unit_price", "discount_pct", "line_total"
        ]

        db_invoice = {field: invoice_to_save[field] for field in fields}
        db_invoice["items"] = [
            {field: item.get(field) for field in item_fields}
            for item in invoice_to_save["items"]
        ]

        save_result = save_invoice(db_invoice)

        st.session_state["saved_invoice_result"] = save_result
        st.session_state["approved_invoice"] = db_invoice
        st.session_state["approval_status"] = True
        st.session_state["approved_with_errors"] = bool(final_errors)
        st.session_state["invoice_id"] = save_result["invoice_id"]
        st.session_state["supplier_id"] = save_result["supplier_id"]
        st.session_state["invoice_already_exists"] = (
            save_result["status"] == "already_exists"
        )
     
        st.session_state["selected_page"] = "Price Analysis"

        if save_result["status"] == "already_exists":
            render_notice(
                "!",
                "Invoice already exists",
                f"Invoice {db_invoice['invoice_number']} is already in the database. "
                "Opening Price Analysis...",
                "warning"
            )
        else:
            render_notice(
                "✓",
                "Saved successfully",
                f"Invoice {db_invoice['invoice_number']} has been saved. "
                "Opening Price Analysis...",
                "success"
            )

        time.sleep(2)
        st.rerun()

    except ValueError as e:
        st.error(str(e))

    except Exception as e:
        st.error(f"Failed to save invoice to database: {e}")