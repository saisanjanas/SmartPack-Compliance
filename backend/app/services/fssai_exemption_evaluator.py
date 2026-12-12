from datetime import date, datetime


INFANT_NUTRITION_RULE_ID = "FSSAI_LD_5_3_B_IV_INFANT_NUTRITION"


def _review(reason):
    return {"exemption_status": "needs_review", "reason": reason}


def evaluate_infant_nutrition_exemption(rule, product_data, on_date=None):
    """
    Evaluate only the configured infant-nutrition declaration exemption.
    This is not an overall FSSAI or product-compliance decision.
    Product classification must be explicitly supplied by an upstream
    authoritative process or reviewer; this function does not classify food.
    """
    if on_date is None:
        on_date = date.today()
    elif isinstance(on_date, str):
        try:
            on_date = date.fromisoformat(on_date)
        except ValueError:
            return _review("Invalid evaluation date.")
    # datetime subclasses date; reject it to avoid mixed date/datetime comparisons.
    if type(on_date) is not date:
        return _review("Evaluation date must be a date without a time component.")

    if not isinstance(rule, dict) or not isinstance(product_data, dict):
        return _review("Rule and product data must be structured objects.")
    if rule.get("rule_id") != INFANT_NUTRITION_RULE_ID:
        return _review("Unexpected FSSAI rule identifier.")
    if rule.get("verification_status") != "VERIFIED":
        return {"exemption_status": "not_authorized", "reason": "Legal verification is pending."}
    if rule.get("automation_status") != "ENABLED":
        return {"exemption_status": "not_authorized", "reason": "Rule automation is not enabled."}

    period = rule.get("effective_period")
    if not isinstance(period, dict):
        return _review("Rule effective-period metadata is missing or invalid.")
    start_text = period.get("effective_from")
    end_text = period.get("effective_until")
    try:
        if not isinstance(start_text, str):
            raise ValueError
        start_date = date.fromisoformat(start_text)
        end_date = date.fromisoformat(end_text) if end_text is not None else None
    except (TypeError, ValueError):
        return _review("Rule effective dates are invalid.")

    legal_status = period.get("legal_status")
    if legal_status not in {"IN_FORCE", "SCHEDULED"}:
        return {"exemption_status": "not_authorized", "reason": "Rule is not in an applicable legal status."}
    if on_date < start_date:
        return {
            "exemption_status": "not_yet_effective",
            "effective_from": start_text,
            "reason": "The exemption is not effective yet."
        }
    if end_date is not None and on_date > end_date:
        return {"exemption_status": "not_authorized", "reason": "The rule's effective period has ended."}

    category = product_data.get("food_category")
    if not isinstance(category, str) or not category.strip():
        return _review("A non-empty text food category is required.")
    infant_status = product_data.get("is_infant_nutrition")
    if type(infant_status) is not bool:
        return _review("Infant-nutrition classification must be an explicit boolean.")
    if infant_status is False:
        return {
            "exemption_status": "does_not_apply",
            "food_category": category.strip(),
            "reason": "Product is not classified as infant nutrition."
        }

    return {
        "exemption_status": "exemption_applies",
        "rule_id": rule["rule_id"],
        "framework": "FSSAI",
        "food_category": category.strip(),
        "exempted_declarations": ["per_serve_rda_percentage", "servings_per_pack"],
        "effective_from": start_text,
        "reason": (
            "The configured infant-nutrition exemption applies. "
            "This determination does not establish overall product compliance."
        )
    }
