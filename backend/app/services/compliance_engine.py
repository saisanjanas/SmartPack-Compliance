
from app.services.rule_loader import get_verified_rules


def check_compliance(product_data: dict):
    """
    Check product data against legally verified rules only.

    Unverified research records must never generate
    automatic pass/fail decisions.
    """

    verified_rules = get_verified_rules()

    results = []

    if not verified_rules:
        return {
            "compliance_status": "needs_review",
            "message": (
                "No legally verified rules are available. "
                "Manual regulatory review is required."
            ),
            "total_rules_checked": 0,
            "results": results
        }

    for rule in verified_rules:
        field_name = rule.get("field")

        if not field_name:
            results.append({
                "rule_id": rule.get("rule_id"),
                "result": "needs_review",
                "explanation": "Rule field is not configured."
            })
            continue

        value = product_data.get(field_name)

        if value is None or str(value).strip() == "":
            results.append({
                "rule_id": rule.get("rule_id"),
                "result": "not_found",
                "extracted_value": None,
                "explanation": (
                    f"Required product field '{field_name}' "
                    "was not provided."
                )
            })
        else:
            results.append({
                "rule_id": rule.get("rule_id"),
                "result": "needs_review",
                "extracted_value": value,
                "explanation": (
                    "Value found. Legal validation logic "
                    "has not yet been configured."
                )
            })

    return {
        "compliance_status": "needs_review",
        "message": "Review the individual rule results.",
        "total_rules_checked": len(verified_rules),
        "results": results
    }
