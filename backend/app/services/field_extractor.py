
import re


def extract_product_fields(ocr_text: str):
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
            r"\s*[:\-]?\s*\d+(?:\.\d+)?\s*"
            r"(?:kg|g|mg|ml|l|litre|liter)\b"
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

    return {
        "extracted_fields": extracted,
        "review_required": True,
        "message": (
            "Pattern-based OCR extraction completed. "
            "Manual review is required."
        )
    }
