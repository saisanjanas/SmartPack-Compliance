
from app.services.rule_loader import get_all_rules, get_verified_rules


RULE_FIELD_MAP = {
    "R6_01": "manufacturer_details",
    "R6_02": "product_name",
    "R6_03": "net_quantity",
    "R6_04": "date_marking",
    "R6_05": "mrp",
    "R6_06": "consumer_care",
    "R6_07": "dimensions"
}


def assess_field_completeness(product_data: dict):
    """
    Preliminary check of whether expected package fields
    were detected. This does not determine legal compliance.
    """

    rules = get_all_rules()
    results = []

    for rule in rules:
        rule_id = rule.get("rule_id")
        field_name = RULE_FIELD_MAP.get(rule_id)

        if not field_name:
            continue

        value = product_data.get(field_name)
        detected = value is not None and str(value).strip() != ""

        results.append({
            "rule_id": rule_id,
            "field_checked": field_name,
            "requirement": rule.get("requirement"),
            "extracted_value": value,
            "field_status": "detected" if detected else "not_detected",
            "result": "needs_review",
            "legal_verification_status": rule.get(
                "verification_status", "PENDING_VERIFICATION"
            ),
            "explanation": (
                "Text was detected. Legal compliance has not "
                "been established."
                if detected else
                "No matching text was detected. Check the original "
                "package manually; this is not a confirmed violation."
            )
        })

    detected_count = sum(
        item["field_status"] == "detected" for item in results
    )

    return {
        "assessment_status": "preliminary_review",
        "total_research_rules": len(results),
        "fields_detected": detected_count,
        "fields_not_detected": len(results) - detected_count,
        "message": "Manual legal and label review is required.",
        "results": results
    }


def check_compliance(product_data: dict):
    """
    Evaluate only legally verified regulatory rules.
    """

    verified_rules = get_verified_rules()
    results = []

    if not verified_rules:
        return {
            "compliance_status": "needs_review",
            "message": "No legally verified rules are available.",
            "total_rules_checked": 0,
            "results": []
        }

    for rule in verified_rules:
        rule_id = rule.get("rule_id", "UNKNOWN")
        field_name = RULE_FIELD_MAP.get(rule_id)

        if not field_name:
            continue

        extracted_value = product_data.get(field_name)

        results.append({
            "rule_id": rule_id,
            "field_checked": field_name,
            "requirement": rule.get("requirement"),
            "extracted_value": extracted_value,
            "result": "needs_review",
            "explanation": "Rule-specific legal validation is required.",
            "legal_reference": rule.get("legal_reference")
        })

    return {
        "compliance_status": "needs_review",
        "message": "Rule results require legal validation.",
        "total_rules_checked": len(results),
        "results": results
    }
