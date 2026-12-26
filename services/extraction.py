
import io
import streamlit as st
from google import genai
from google.genai import types
from PIL import Image, ImageOps
from pydantic import BaseModel, Field
from google.genai.errors import APIError

from tenacity import (
    retry,
    retry_if_exception,
    wait_exponential,
    stop_after_attempt
)


# Pydantic Schemas

class BoundingBox(BaseModel):
    y_min: int | None = None
    x_min: int | None = None
    y_max: int | None = None
    x_max: int | None = None


class Item(BaseModel):
    raw_line_text: str | None = None
    name_raw: str | None = None
    quantity: float | None = None
    unit_price: float | None = None
    discount_pct: float | None = None
    line_total: float | None = None

    bbox: BoundingBox | None = None


class Invoice(BaseModel):
    supplier_name: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    items: list[Item] = Field(default_factory=list)
    subtotal: float | None = None
    tax: float | None = None
    total: float | None = None

    supplier_name_bbox: BoundingBox | None = None
    invoice_number_bbox: BoundingBox | None = None
    invoice_date_bbox: BoundingBox | None = None
    subtotal_bbox: BoundingBox | None = None
    tax_bbox: BoundingBox | None = None
    total_bbox: BoundingBox | None = None


# Gemini Configuration
MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-4-hydrogen"
)


def get_gemini_client():
    gemini_key = st.secrets["GEMINI_API_KEY"]
    return genai.Client(api_key=gemini_key)


# Retry Configuration
def is_retryable(exception):
    return (
        isinstance(exception, APIError)
        and exception.code in (429, 503)
    )


@retry(
    retry=retry_if_exception(is_retryable),
    wait=wait_exponential(
        multiplier=2,
        min=3,
        max=30
    ),
    stop=stop_after_attempt(4),
    reraise=True
)
def _generate_with_retry(
    client,
    model_name: str,
    image_bytes: bytes,
    prompt: str
) -> str:

    response = client.models.generate_content(
        model=model_name,
        contents=[
            types.Part.from_bytes( # Retrieve the image binary data from the buffer
                data=image_bytes,
                mime_type="image/jpeg" # Specify the image format
            ),
            prompt
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json", # Specify that the response must be in JSON format
            response_schema=Invoice, # Define the expected response structure using the Invoice schema
            temperature=0  # Minimize randomness for more consistent
        )
    )

    response_text = response.text

    if not response_text:
        raise ValueError("Model returned an empty response.")

    return response_text


# Image Preparation
def prepare_image(image_bytes: bytes) -> bytes:

    image = Image.open(io.BytesIO(image_bytes)) 
    image = ImageOps.exif_transpose(image)

    if image.mode not in ("RGB",):
        image = image.convert("RGB")

    buffer = io.BytesIO() # Create an in-memory buffer to store image binary data

    image.save( # Save the image as JPEG binary data in the buffer
        buffer,
        format="JPEG",
        quality=95
    )

    return buffer.getvalue()


Prompt_Extraction = """
You are extracting data from scanned pharmacy supplier invoices
in Arabic and/or English.

Return ONLY a valid JSON object with this structure:

{
    "supplier_name": null,
    "invoice_number": null,
    "invoice_date": null,
    "items": [
        {
            "raw_line_text": null,
            "name_raw": null,
            "quantity": null,
            "unit_price": null,
            "discount_pct": null,
            "line_total": null,
            "bbox": null
        }
    ],
    "subtotal": null,
    "tax": null,
    "total": null,
    "supplier_name_bbox": null,
    "invoice_number_bbox": null,
    "invoice_date_bbox": null,
    "subtotal_bbox": null,
    "tax_bbox": null,
    "total_bbox": null
}

GENERAL EXTRACTION RULES:

1. Invoice structure:
   - Inspect the invoice image and identify the actual table headers
     before extracting item rows.
   - Column names and their order may differ between suppliers.
   - Do NOT assume a fixed number or order of columns.
   - Identify each column based on its printed header and position.

2. Raw row transcription:
   - For EACH item row, FIRST transcribe the entire horizontal row
     from right to left into raw_line_text.
   - Preserve the original text, numbers, and column values.
   - Separate column values using " | ".
   - THEN extract name_raw, quantity, unit_price,
     discount_pct, and line_total strictly from that same row.
   - Do not use information from other rows to fill missing values.

3. Item names:
   - Copy name_raw EXACTLY as printed.
   - Preserve Arabic and English text as it appears.
   - Do NOT translate, normalize, correct, or rewrite item names.
   - Preserve drug strengths, concentrations, and dosage forms.

4. Numeric values:
   - Convert Arabic-Indic digits (٠١٢٣٤٥٦٧٨٩)
     and Persian digits (۰۱۲۳۴۵۶۷۸۹) into Western digits (0123456789).
   - Use "." as the decimal separator.
   - Remove currency symbols and unnecessary spaces from numeric values.
   - Copy numerical values exactly as printed.
   - Do NOT calculate, correct, estimate, or recompute any value.
   - Do NOT derive one field from another field.

5. Discount column detection:
   - Inspect the actual invoice table headers to determine whether
     a discount column exists in THIS invoice.
   - Discount headers may appear in Arabic or English, for example:
     "الخصم", "نسبة الخصم", "خصم", "Discount", "Discount %",
     "Disc", or "Disc %".
   - Do NOT assume that every supplier invoice has a discount column.
   - If a discount column exists:
       * Extract discount_pct from the corresponding cell
         in each item row.
       * Preserve the printed discount value exactly.
       * If the cell contains 5%, return 5.0.
       * If the cell contains 12%, return 12.0.
       * If the cell explicitly contains 0%, return 0.0.
       * If the cell is empty, missing, or unreadable, return null.
   - If no discount column exists:
       * Return null for discount_pct in every item row.
   - Never assume that a missing discount is 0.
   - Never infer or calculate discount_pct using unit_price
     and line_total.

6. Missing or unreadable values:
   - If a cell is empty, return null.
   - If a cell contains only "-", "—", or ".", return null.
   - If a value is unreadable or ambiguous, return null.
   - Never guess or invent missing information.
   - Never replace null values with zero.

7. Item rows:
   - Extract every item row in its original order.
   - Include duplicate item names.
   - Do not skip rows because some cells are empty.
   - Do not extract table headers as item rows.
   - Ignore circular or rectangular stamps, company seals,
     signatures, and text overlapping the table.
   - Do not extract stamp or signature text as item information.

8. Invoice-level fields:
   - Extract supplier_name exactly as printed.
   - Extract invoice_number exactly as printed.
   - Extract invoice_date and format it as YYYY-MM-DD
     only when the date is readable and unambiguous.
   - Extract subtotal, tax, and total exactly as printed.
   - If a field is missing or unreadable, return null.
   - Do NOT calculate missing invoice totals.

9. Mathematical accuracy:
   - Copy all printed item totals and invoice totals exactly.
   - Do NOT modify values to make calculations consistent.
   - Do NOT assume that a mathematically inconsistent value
     is incorrect during extraction.
   - Mathematical verification will be performed separately.

10. Item Bounding Boxes:
   - Each item must include a bbox.
   - The bbox must cover the complete printed horizontal item row.
   - Use these coordinates:
       x_min, y_min, x_max, y_max
   - All coordinates must be integers between 0 and 1000.
   - Coordinates must be normalized relative to the original image:
       x coordinates relative to image width.
       y coordinates relative to image height.
   - Do not return pixel coordinates.
   - If the row location cannot be identified confidently,
     return null for bbox.

11. Invoice Field Bounding Boxes:
   - Return the following separate bounding box fields:
       supplier_name_bbox
       invoice_number_bbox
       invoice_date_bbox
       subtotal_bbox
       tax_bbox
       total_bbox

   - For each field:
       * The bbox must tightly surround the printed value,
         not the entire label and value section.
       * Use x_min, y_min, x_max, y_max.
       * All coordinates must be integers between 0 and 1000.
       * Coordinates must refer to the original image.
       * If the value is missing or its location cannot be
         identified confidently, return null.

12. Output requirements:
   - Return ONLY valid JSON.
   - Do not include Markdown formatting or explanations.
   - Use null for missing or unreadable values.
   - Do not add extra fields.
   - Ensure all extracted item rows are included.
"""

# Model Fallback
def call_VLM(image_bytes: bytes) -> str:

    client = get_gemini_client()

    image_bytes = prepare_image(image_bytes)

    last_exception = None

    for model_name in MODELS:

        try:
            return _generate_with_retry(
                client,
                model_name,
                image_bytes,
                Prompt_Extraction
            )

        except APIError as e:

            if e.code in (429, 503):

                print(
                    f"High load on {model_name} "
                    f"(Error {e.code}). "
                    "Switching to fallback model..."
                )

                last_exception = e
                continue

            raise

    if last_exception:
        raise last_exception

    raise RuntimeError("All Gemini models failed.")


def extract_invoice(image_bytes: bytes) -> dict:
    response_text = call_VLM(image_bytes)
    invoice_obj = Invoice.model_validate_json(response_text)
    invoice = invoice_obj.model_dump()

    # Convert explicit bbox fields into field_bboxes
    bbox_fields = [
        "supplier_name",
        "invoice_number",
        "invoice_date",
        "subtotal",
        "tax",
        "total"
    ]

    invoice["field_bboxes"] = {}

    for field in bbox_fields:

        bbox = invoice.pop(f"{field}_bbox", None)

        if bbox is not None:
            invoice["field_bboxes"][field] = bbox

    return invoice
