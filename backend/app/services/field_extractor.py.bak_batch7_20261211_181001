
import re


# Supported units for structured package quantity extraction.
QUANTITY_PATTERN = re.compile(
    r"(?P<quantity>\d[\d,]*(?:\.\d+)?)\s*"
    r"(?P<unit>"
    r"kilograms?|kgs?|kg|"
    r"grams?|g|"
    r"milligrams?|mg|"
    r"millilit(?:er|re)s?|ml|"
    r"lit(?:er|re)s?|l"
    r")\b",
    re.IGNORECASE
)


def parse_package_quantity(net_quantity_text):
    """
    Extract numeric package quantity and unit.

    This function does not establish legal compliance.
    It only converts detected OCR text into structured data.
    """

    if not isinstance(net_quantity_text, str):
        return None, None

    match = QUANTITY_PATTERN.search(net_quantity_text)

    if not match:
        return None, None

    try:
        quantity = float(
            match.group("quantity").replace(",", "")
        )
    except (ValueError, TypeError):
        return None, None

    if quantity <= 0:
        return None, None

    unit = match.group("unit").strip().lower()

    # Normalize unit spelling without converting quantities.
    unit_aliases = {
        "kilogram": "kg",
        "kilograms": "kg",
        "kgs": "kg",
        "kg": "kg",

        "gram": "g",
        "grams": "g",
        "g": "g",

        "milligram": "mg",
        "milligrams": "mg",
        "mg": "mg",

        "milliliter": "ml",
        "milliliters": "ml",
        "millilitre": "ml",
        "millilitres": "ml",
        "ml": "ml",

        "liter": "l",
        "liters": "l",
        "litre": "l",
        "litres": "l",
        "l": "l",
    }

    normalized_unit = unit_aliases.get(unit)

    if normalized_unit is None:
        return None, None

    return quantity, normalized_unit


def extract_product_fields(ocr_text: str):
    """
    Extract preliminary product-label fields from OCR text.

    Important:
    - Extraction is pattern-based, not legally conclusive.
    - Missing OCR values are not automatically violations.
    - Structured quantity fields are provided for downstream
      applicability assessment.
    - Product category, package type and buyer information
      must come from reliable metadata, not guesses.
    """

    if not isinstance(ocr_text, str) or not ocr_text.strip():
        return {
            "extracted_fields": {},
            "review_required": True,
            "message": "OCR text is empty or unavailable."
        }

    text = ocr_text.replace("\r", "\n")

    patterns = {
        "product_name": (
            r"(?:Product\s*Name|Product)\s*[:\-]\s*[^\n]+"
        ),

        "mrp": (
            r"(?:MRP|M\.R\.P\.?)\s*[:\-]?\s*"
            r"(?:Rs\.?|INR|₹)?\s*[\d,]+(?:\.\d{1,2})?"
        ),

        "net_quantity": (
            r"(?:Net\s*(?:Weight|Quantity|Qty|Content))"
            r"\s*[:\-]?\s*\d[\d,]*(?:\.\d+)?\s*"
            r"(?:kilograms?|kgs?|kg|grams?|g|mg|"
            r"milliliters?|millilitres?|ml|liters?|litres?|l)\b"
        ),

        "date_marking": (
            r"(?:Date\s+of\s+(?:Manufacture|Packing)|"
            r"Mfg\.?\s*Date|Mfd\.?\s*Date|"
            r"Packed\s+on|Pkd\.?\s*Date|"
            r"Best\s+Before|Expiry(?:\s+Date)?|Use\s+By)"
            r"\s*[:\-]?\s*[^\n]+"
        ),

        "consumer_care": (
            r"(?:Customer Care|Consumer Care|Helpline|"
            r"Contact)\s*[:\-]?\s*[^\n]+"
        ),

        "manufacturer_details": (
            r"(?:Manufactured by|Marketed by|Packed by|"
            r"Imported by)\s*[:\-]?\s*[^\n]+"
        ),

        "dimensions": (
            r"(?:Dimensions|Length|Width|Height)\s*"
            r"[:\-]?\s*\d+(?:\.\d+)?\s*"
            r"(?:mm|cm|m|inch|inches)"
        )
    }

    extracted = {}

    for field, pattern in patterns.items():

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            extracted[field] = match.group(0).strip()

    # Convert detected net quantity into structured fields.
    if "net_quantity" in extracted:

        package_quantity, package_unit = (
            parse_package_quantity(
                extracted["net_quantity"]
            )
        )

        if package_quantity is not None:
            extracted["package_quantity"] = package_quantity
            extracted["package_unit"] = package_unit

    return {
        "extracted_fields": extracted,
        "review_required": True,
        "message": (
            "Pattern-based OCR extraction completed. "
            "Structured quantity extraction was attempted where "
            "net quantity was detected. Manual review is required."
        )
    }
