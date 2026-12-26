from google.genai import types
from google.genai.errors import APIError
from services.extraction import get_gemini_client, is_retryable
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential


# Compare Current and Previous Product Prices

def compare_invoice_prices(current_invoice, previous_prices):

    # Store the latest previous price for each product
    previous_prices_dict = {}
    for row in previous_prices:
        normalized_name = row.normalized_name

        if not normalized_name:
            continue

        if normalized_name not in previous_prices_dict:
            previous_prices_dict[normalized_name] = {
                "previous_name": row.name_raw,
                "previous_price": (
                    float(row.unit_price)
                    if row.unit_price is not None else None
                ),
                "previous_invoice": row.invoice_number,
                "previous_date": row.invoice_date
            }

    comparison_results = []

    for item in current_invoice["items"]:
        normalized_name = item.get("normalized_name")
        current_price = (
            float(item["unit_price"])
            if item.get("unit_price") is not None else None
        )

        previous = (
            previous_prices_dict.get(normalized_name)
            if normalized_name else None
        )

        if previous is None or previous["previous_price"] is None:

            comparison_results.append({
                "Product": item["name_raw"],
                "Previous Price": None,
                "Current Price": current_price,
                "Difference": None,
                "Change (%)": None,
                "Previous Invoice": None,
                "Status": "Unmatched Item"
            })

            continue

        if current_price is None:

            comparison_results.append({
                "Product": item["name_raw"],
                "Previous Price": previous["previous_price"],
                "Current Price": None,
                "Difference": None,
                "Change (%)": None,
                "Previous Invoice": previous["previous_invoice"],
                "Status": "Missing Current Price"
            })

            continue

        previous_price = previous["previous_price"]

        difference = current_price - previous_price

        change_percentage = (
            (difference / previous_price) * 100
            if previous_price != 0 else None
        )

        if difference > 0:
            status = "Price Increased"

        elif difference < 0:
            status = "Price Decreased"

        else:
            status = "No Change"

        comparison_results.append({
            "Product": item["name_raw"],
            "Previous Price": previous_price,
            "Current Price": current_price,
            "Difference": round(difference, 2),
            "Change (%)": (
                round(change_percentage, 2)
                if change_percentage is not None else None
            ),
            "Previous Invoice": previous["previous_invoice"],
            "Status": status
        })

    return comparison_results


# LLM-Powered Supplier Price Analysis and Report Generation
@retry(
    retry=retry_if_exception(is_retryable),
    wait=wait_exponential(multiplier=2, min=3, max=30),
    stop=stop_after_attempt(4),
    reraise=True
)
def _generate_price_analysis_with_retry(
    model_name: str,
    prompt: str
) -> str:
    
    client = get_gemini_client()
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2
        )
    )

    response_text = response.text

    if not response_text:
        raise ValueError("Model returned an empty response")

    return response_text


def generate_price_analysis(comparison_data, current_invoice):

    prompt = f"""
    You are a pharmaceutical supplier price analysis assistant.

    Analyze the provided invoice price comparison data.

    Supplier ID: {current_invoice["supplier_id"]}
    Invoice Number: {current_invoice["invoice_number"]}
    Invoice Date: {current_invoice["invoice_date"]}

    Comparison Data:
    {comparison_data}

    Your tasks:

    1. Write a concise executive summary describing the overall
       price situation in this invoice.

    2. Identify important insights from the comparison data,
       such as noticeable price changes or products without
       an exact historical match.

    3. Provide practical recommendations for the shop owner
       based strictly on the available data.

    Important Rules:
    - Use only the provided data.
    - Do not invent prices, percentages, or calculations.
    - Do not recalculate price differences.
    - Do not assume different product names refer to the same product.
    - Do not treat unmatched items as confirmed new products.
    - Do not describe unmatched items as price increases.
    - If historical data is insufficient, explicitly mention that.
    - Always use the term "unmatched items" instead of "new items" when no exact historical match is found.
    - Do not assume that an unmatched item has never been purchased before.
    - Do not recommend creating separate historical pricing logs because invoice data is already stored in the database.
    - When historical data is insufficient, recommend continuing to store supplier invoices in the database to build historical pricing records for future comparisons.
    - Recommendations must consider the existing database workflow
      and avoid suggesting actions that are already implemented.
    - Ensure all generated text is grammatically correct
      and free of repeated words or phrases.

    Return the result as valid JSON with exactly these keys:

    {{
        "executive_summary": "string",
        "insights": ["string"],
        "recommendations": ["string"]
    }}

    Do not include Markdown formatting or additional text.
    """

    last_exception = None

    MODELS = ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen")
    for model_name in MODELS:
        try:
            print(f"Trying model: {model_name}")

            return _generate_price_analysis_with_retry(
                model_name,
                prompt
            )

        except APIError as e:

            if e.code == 503 or e.code == 429:
                print(
                    f"High load on {model_name} "
                    f"(Error {e.code}), switching to fallback model..."
                )

                last_exception = e
                continue

            raise e

    raise last_exception
