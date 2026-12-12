# SmartPack Member 3 — Batch 7 OCR Confidence Handoff Contract

## Purpose

Batch 7 connects OCR-provider confidence metadata to Member 3's deterministic
rule-evaluation layer. It does not change OCR infrastructure, API routes,
database schema, regulatory catalogue entries, or legal rule activation.

## Extraction call

`extract_product_fields(ocr_text, ocr_confidence_by_field=None)`

The optional `ocr_confidence_by_field` argument is a mapping keyed by the
normalized Member 3 field names, for example:

```python
{
    "mrp": 0.96,
    "net_quantity": 94,
    "date_marking": "87%"
}
```

Accepted confidence representations:
- Fraction from 0 through 1, e.g. `0.96`
- Percentage from 0 through 100, e.g. `96`
- Percentage string, e.g. `"96%"`

Booleans, negative values, non-finite values, and values above 100 are rejected.
Invalid supplied values are reported in `confidence_issues` and are not forwarded.

## Returned fields

The extraction result retains its existing `extracted_fields` mapping and adds:

- `ocr_confidence`: normalized confidence values keyed by extracted field.
- `field_metadata`: detection method, confidence level, and review requirement.
- `confidence_issues`: invalid provider confidence values.

Example:

```python
{
    "extracted_fields": {"mrp": "MRP: Rs. 100.00"},
    "ocr_confidence": {"mrp": 0.96},
    "field_metadata": {
        "mrp": {
            "detected": True,
            "extraction_method": "regex",
            "ocr_confidence": 0.96,
            "confidence_level": "HIGH",
            "review_required": True
        }
    },
    "confidence_issues": [],
    "review_required": True
}
```

Confidence levels are descriptive bands only:
- HIGH: at least 0.90
- MEDIUM: at least 0.70 and below 0.90
- LOW: below 0.70
- UNKNOWN: no valid provider confidence supplied

These bands do not determine legal compliance.

## Member 2 integration mapping

The calling layer should merge the two mappings into the product data passed to
Member 3, preserving the nested confidence map:

```python
extraction = extract_product_fields(ocr_text, ocr_confidence_by_field)
product_data = {
    **extraction["extracted_fields"],
    "ocr_confidence": extraction["ocr_confidence"]
}
```

Do not flatten `ocr_confidence` into the extracted label fields. Do not invent
confidence values when the OCR provider does not supply them.

## Rule configuration contract

A rule check can refer to confidence using `confidence_field`, for example:

```python
{
    "field": "mrp",
    "type": "LM_MRP_FORMAT",
    "confidence_field": "ocr_confidence.mrp",
    "minimum_confidence": 0.90
}
```

For malformed or missing OCR values, a valid confidence at or above the
configured threshold permits a structural validation failure. Missing,
invalid, low, or out-of-range confidence results in `needs_review`.

Thresholds must be fractions in the range 0 through 1. Confidence values may
be fractions or percentages. Boolean values are never accepted as numbers.

## Non-negotiable safeguards

- OCR confidence is recognition metadata, not legal verification.
- A high OCR confidence does not prove that a declaration is legally correct.
- All extracted fields remain marked for manual review.
- The new confidence gate applies to malformed/missing OCR values handled by
  the configured validator. It does not turn a valid-looking value into a
  legal pass.
- No catalogue rule is enabled or changed by Batch 7.
- Member 2 owns OCR provider integration, APIs, persistence, and database work.
