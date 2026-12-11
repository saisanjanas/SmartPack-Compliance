import re
from decimal import Decimal, InvalidOperation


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


def normalize_ocr_confidence(value):
    """
    Normalize an OCR provider confidence to a float in [0, 1].

    Values in [0, 1] are treated as fractions. Values in (1, 100]
    are treated as percentages. Booleans, negatives and values >100
    are rejected. This is OCR metadata, not legal certainty.
    """
    if isinstance(value, bool) or value is None:
        return None

    text = str(value).strip()
    is_percent = text.endswith("%")
    if is_percent:
        text = text[:-1].strip()

    try:
        number = Decimal(text)
    except (InvalidOperation, TypeError, ValueError):
        return None

    if not number.is_finite() or number < 0 or number > 100:
        return None

    if is_percent or number > 1:
        number = number / Decimal("100")

    if number < 0 or number > 1:
        return None

    return float(number)


def _confidence_level(confidence):
    if confidence is None:
        return "UNKNOWN"
    if confidence >= 0.90:
        return "HIGH"
    if confidence >= 0.70:
        return "MEDIUM"
    return "LOW"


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


def extract_product_fields(
    ocr_text: str,
    ocr_confidence_by_field=None
):
    """
    Extract preliminary product-label fields from OCR text.

    ocr_confidence_by_field is an optional mapping supplied by the OCR
    provider/integration, e.g. {"mrp": 0.96, "net_quantity": 94}.

    Returned `ocr_confidence` values are normalized to [0, 1] and can be
    referenced by rule checks using confidence_field, for example
    "ocr_confidence.mrp".

    Confidence describes the OCR provider's recognition confidence only.
    It does not establish legal correctness or remove the need for review.
    """

    if not isinstance(ocr_confidence_by_field, dict):
        ocr_confidence_by_field = {}

    if not isinstance(ocr_text, str) or not ocr_text.strip():
        return {
            "extracted_fields": {},
            "ocr_confidence": {},
            "field_metadata": {},
            "confidence_issues": [],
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
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            extracted[field] = match.group(0).strip()

    if "net_quantity" in extracted:
        package_quantity, package_unit = parse_package_quantity(
            extracted["net_quantity"]
        )
        if package_quantity is not None:
            extracted["package_quantity"] = package_quantity
            extracted["package_unit"] = package_unit

    normalized_confidence = {}
    field_metadata = {}
    confidence_issues = []

    for field in patterns:
        if field not in extracted:
            continue

        raw_confidence = ocr_confidence_by_field.get(field)
        confidence = normalize_ocr_confidence(raw_confidence)

        if raw_confidence is not None and confidence is None:
            confidence_issues.append({
                "field": field,
                "reason": "OCR confidence must be a number between 0 and 1, or 0 and 100."
            })

        if confidence is not None:
            normalized_confidence[field] = confidence

        field_metadata[field] = {
            "detected": True,
            "extraction_method": "regex",
            "ocr_confidence": confidence,
            "confidence_level": _confidence_level(confidence),
            "review_required": True,
        }

    return {
        "extracted_fields": extracted,
        "ocr_confidence": normalized_confidence,
        "field_metadata": field_metadata,
        "confidence_issues": confidence_issues,
        "review_required": True,
        "message": (
            "Pattern-based OCR extraction completed. OCR confidence "
            "metadata was normalized where supplied. Confidence does not "
            "prove legal correctness; manual review is required."
        )
    }
