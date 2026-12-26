
import math
from datetime import date


# --------------------------------------------------
# 1. Basic Helpers
# --------------------------------------------------

def is_valid_number(value):

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def make_error(
    error_type,
    location,
    field,
    message,
    item_index=None,
    bbox=None
):

    return {
        "type": error_type,
        "location": location,
        "item_index": item_index,
        "field": field,
        "message": message,
        "bbox": bbox
    }


def get_field_bbox(invoice, field):

    field_bboxes = invoice.get("field_bboxes", {})

    if not isinstance(field_bboxes, dict):
        return None

    bbox = field_bboxes.get(field)

    if not isinstance(bbox, dict):
        return None

    return bbox


def is_valid_bbox(bbox):

    if not isinstance(bbox, dict):
        return False

    required_keys = [
        "x_min",
        "y_min",
        "x_max",
        "y_max"
    ]

    if any(bbox.get(key) is None for key in required_keys):
        return False

    try:

        x_min = float(bbox["x_min"])
        y_min = float(bbox["y_min"])
        x_max = float(bbox["x_max"])
        y_max = float(bbox["y_max"])

    except (TypeError, ValueError):
        return False

    return (
        all(math.isfinite(v) for v in [
            x_min, y_min, x_max, y_max
        ])
        and 0 <= x_min < x_max <= 1000
        and 0 <= y_min < y_max <= 1000
    )


def safe_float(value):

    try:

        number = float(value)

        if math.isfinite(number):
            return number

    except (TypeError, ValueError):

        pass

    return None


# --------------------------------------------------
# 2. Extraction Validation
# --------------------------------------------------

def validate_invoice_extraction(invoice):

    errors = []

    if not isinstance(invoice, dict):

        return {
            "invoice_number": None,
            "is_valid": False,
            "errors": [
                make_error(
                    "structure",
                    "invoice",
                    None,
                    "Invoice data must be a dictionary."
                )
            ]
        }

    invoice_number = invoice.get("invoice_number")

    # ----------------------------------------------
    # Required invoice fields
    # ----------------------------------------------

    required_fields = [
        "supplier_name",
        "invoice_number",
        "invoice_date",
        "items",
        "total"
    ]

    for field in required_fields:

        value = invoice.get(field)

        if value is None or value == "":

            errors.append(
                make_error(
                    "missing_field",
                    "invoice",
                    field,
                    f"Missing required field: {field}.",
                    bbox=get_field_bbox(invoice, field)
                )
            )

    # ----------------------------------------------
    # Supplier name
    # ----------------------------------------------

    supplier_name = invoice.get("supplier_name")

    if supplier_name is not None:

        if not isinstance(supplier_name, str) or not supplier_name.strip():

            errors.append(
                make_error(
                    "invalid_value",
                    "invoice",
                    "supplier_name",
                    "Supplier name must be a non-empty text value.",
                    bbox=get_field_bbox(invoice, "supplier_name")
                )
            )

    # ----------------------------------------------
    # Invoice number
    # ----------------------------------------------

    if invoice_number is not None:

        if not isinstance(invoice_number, str) or not invoice_number.strip():

            errors.append(
                make_error(
                    "invalid_value",
                    "invoice",
                    "invoice_number",
                    "Invoice number must be a non-empty text value.",
                    bbox=get_field_bbox(invoice, "invoice_number")
                )
            )

    # ----------------------------------------------
    # Invoice date
    # ----------------------------------------------

    invoice_date = invoice.get("invoice_date")

    if invoice_date:

        try:

            date.fromisoformat(str(invoice_date))

        except (ValueError, TypeError):

            errors.append(
                make_error(
                    "invalid_date",
                    "invoice",
                    "invoice_date",
                    "Invoice date must use YYYY-MM-DD format.",
                    bbox=get_field_bbox(invoice, "invoice_date")
                )
            )

    # ----------------------------------------------
    # Invoice financial fields
    # ----------------------------------------------

    financial_fields = [
        "subtotal",
        "tax",
        "total"
    ]

    for field in financial_fields:

        value = invoice.get(field)

        # Subtotal and tax may be optional at extraction stage
        if value is None and field in ["subtotal", "tax"]:
            continue

        if not is_valid_number(value):

            errors.append(
                make_error(
                    "invalid_number",
                    "invoice",
                    field,
                    f"{field} must be a valid number.",
                    bbox=get_field_bbox(invoice, field)
                )
            )

        elif value < 0:

            errors.append(
                make_error(
                    "negative_value",
                    "invoice",
                    field,
                    f"{field} cannot be negative.",
                    bbox=get_field_bbox(invoice, field)
                )
            )

    # ----------------------------------------------
    # Items validation
    # ----------------------------------------------

    items = invoice.get("items")

    if not isinstance(items, list):

        errors.append(
            make_error(
                "invalid_items",
                "invoice",
                "items",
                "Invoice items must be a list."
            )
        )

    elif len(items) == 0:

        errors.append(
            make_error(
                "empty_items",
                "invoice",
                "items",
                "Invoice must contain at least one item."
            )
        )

    else:

        for index, item in enumerate(items):

            if not isinstance(item, dict):

                errors.append(
                    make_error(
                        "invalid_item",
                        "item",
                        "item",
                        f"Item {index + 1} must be a dictionary.",
                        item_index=index
                    )
                )

                continue

            item_bbox = item.get("bbox")

            # Required item fields
            required_item_fields = [
                "name_raw",
                "quantity",
                "unit_price",
                "line_total"
            ]

            for field in required_item_fields:

                value = item.get(field)

                if value is None or value == "":

                    errors.append(
                        make_error(
                            "missing_field",
                            "item",
                            field,
                            f"Item {index + 1}: missing {field}.",
                            item_index=index,
                            bbox=item_bbox
                        )
                    )

            # Item name
            name = item.get("name_raw")

            if name is not None:

                if not isinstance(name, str) or not name.strip():

                    errors.append(
                        make_error(
                            "invalid_value",
                            "item",
                            "name_raw",
                            f"Item {index + 1}: invalid item name.",
                            item_index=index,
                            bbox=item_bbox
                        )
                    )

            # Numeric fields
            numeric_fields = [
                "quantity",
                "unit_price",
                "line_total"
            ]

            for field in numeric_fields:

                value = item.get(field)

                if value is None:
                    continue

                if not is_valid_number(value):

                    errors.append(
                        make_error(
                            "invalid_number",
                            "item",
                            field,
                            f"Item {index + 1}: {field} must be numeric.",
                            item_index=index,
                            bbox=item_bbox
                        )
                    )

                elif value < 0:

                    errors.append(
                        make_error(
                            "negative_value",
                            "item",
                            field,
                            f"Item {index + 1}: {field} cannot be negative.",
                            item_index=index,
                            bbox=item_bbox
                        )
                    )

            # Quantity must be greater than zero
            quantity = item.get("quantity")

            if is_valid_number(quantity) and quantity <= 0:

                errors.append(
                    make_error(
                        "invalid_quantity",
                        "item",
                        "quantity",
                        f"Item {index + 1}: quantity must be greater than zero.",
                        item_index=index,
                        bbox=item_bbox
                    )
                )

            # Discount validation
            discount = item.get("discount_pct")

            if discount is not None:

                if not is_valid_number(discount):

                    errors.append(
                        make_error(
                            "invalid_discount",
                            "item",
                            "discount_pct",
                            f"Item {index + 1}: discount must be numeric.",
                            item_index=index,
                            bbox=item_bbox
                        )
                    )

                elif not 0 <= discount <= 100:

                    errors.append(
                        make_error(
                            "invalid_discount",
                            "item",
                            "discount_pct",
                            f"Item {index + 1}: discount must be between 0 and 100.",
                            item_index=index,
                            bbox=item_bbox
                        )
                    )

    return {
        "invoice_number": invoice_number,
        "is_valid": len(errors) == 0,
        "errors": errors
    }


# --------------------------------------------------
# 3. Mathematical Validation
# --------------------------------------------------

def validate_invoice_math(invoice, tolerance=0.05):

    errors = []

    if not isinstance(invoice, dict):

        return {
            "invoice_number": None,
            "supplier_name": None,
            "is_valid": False,
            "errors": [
                make_error(
                    "structure",
                    "invoice",
                    None,
                    "Invoice data must be a dictionary."
                )
            ]
        }

    invoice_number = invoice.get("invoice_number")
    supplier_name = invoice.get("supplier_name")

    items = invoice.get("items", [])

    actual_subtotal = 0.0

    # ----------------------------------------------
    # Validate each item calculation
    # ----------------------------------------------

    if not isinstance(items, list):

        errors.append(
            make_error(
                "invalid_items",
                "invoice",
                "items",
                "Invoice items must be a list."
            )
        )

        items = []

    for index, item in enumerate(items):

        if not isinstance(item, dict):
            continue

        quantity = safe_float(item.get("quantity"))
        unit_price = safe_float(item.get("unit_price"))
        line_total = safe_float(item.get("line_total"))

        discount = item.get("discount_pct")

        if discount is None:
            discount = 0.0
        else:
            discount = safe_float(discount)

        item_bbox = item.get("bbox")

        # Skip calculation if required values are invalid
        if (
            quantity is None
            or unit_price is None
            or line_total is None
            or discount is None
        ):
            continue

        if quantity <= 0 or unit_price < 0:
            continue

        if not 0 <= discount <= 100:
            continue

        expected_line_total = (
            quantity
            * unit_price
            * (1 - discount / 100)
        )

        # Compare expected and extracted line total
        if abs(expected_line_total - line_total) > tolerance:

            errors.append(
                make_error(
                    "line_total_mismatch",
                    "item",
                    "line_total",
                    (
                        f"Item {index + 1}: incorrect line total. "
                        f"Expected {expected_line_total:.2f}, "
                        f"but extracted {line_total:.2f}."
                    ),
                    item_index=index,
                    bbox=item_bbox
                )
            )

        actual_subtotal += line_total

    # ----------------------------------------------
    # Compare items sum with invoice subtotal
    # ----------------------------------------------

    subtotal = safe_float(invoice.get("subtotal"))

    if subtotal is not None:

        if abs(actual_subtotal - subtotal) > tolerance:

            errors.append(
                make_error(
                    "subtotal_mismatch",
                    "invoice",
                    "subtotal",
                    (
                        f"Subtotal mismatch. "
                        f"Items sum = {actual_subtotal:.2f}, "
                        f"invoice subtotal = {subtotal:.2f}."
                    ),
                    bbox=get_field_bbox(invoice, "subtotal")
                )
            )

    # ----------------------------------------------
    # Compare subtotal + tax with total
    # ----------------------------------------------

    tax = safe_float(invoice.get("tax"))

    if tax is None:
        tax = 0.0

    total = safe_float(invoice.get("total"))

    if subtotal is not None and total is not None:

        expected_total = subtotal + tax

        if abs(expected_total - total) > tolerance:

            errors.append(
                make_error(
                    "total_mismatch",
                    "invoice",
                    "total",
                    (
                        f"Total mismatch. "
                        f"Expected {expected_total:.2f}, "
                        f"but extracted total is {total:.2f}."
                    ),
                    bbox=get_field_bbox(invoice, "total")
                )
            )

    return {
        "invoice_number": invoice_number,
        "supplier_name": supplier_name,
        "is_valid": len(errors) == 0,
        "errors": errors
    }
