
from datetime import date


INFANT_NUTRITION_RULE_ID = (
    "FSSAI_LD_5_3_B_IV_INFANT_NUTRITION"
)


def evaluate_infant_nutrition_exemption(
    rule,
    product_data,
    on_date=None
):
    """
    Determine whether the scheduled infant-nutrition
    exemption is authorised and applicable.

    This function does not independently determine
    whether a product legally qualifies as infant nutrition.
    That classification must come from a verified source
    or human review.
    """

    on_date = on_date or date.today()

    if isinstance(on_date, str):
        try:
            on_date = date.fromisoformat(on_date)
        except ValueError:
            return {
                "exemption_status": "needs_review",
                "reason": "Invalid evaluation date."
            }

    if not isinstance(on_date, date):
        return {
            "exemption_status": "needs_review",
            "reason": "Evaluation date is invalid."
        }

    if not isinstance(rule, dict) or not isinstance(product_data, dict):
        return {
            "exemption_status": "needs_review",
            "reason": "Rule and product data must be structured objects."
        }

    if rule.get("rule_id") != INFANT_NUTRITION_RULE_ID:
        return {
            "exemption_status": "needs_review",
            "reason": "Unexpected FSSAI rule identifier."
        }

    # Never use an unverified or disabled rule.
    if rule.get("verification_status") != "VERIFIED":
        return {
            "exemption_status": "not_authorized",
            "reason": "Legal verification is pending."
        }

    if rule.get("automation_status") != "ENABLED":
        return {
            "exemption_status": "not_authorized",
            "reason": "Rule automation is not enabled."
        }

    period = rule.get("effective_period", {})
    start_text = period.get("effective_from")
    end_text = period.get("effective_until")

    try:
        start_date = date.fromisoformat(start_text)
        end_date = (
            date.fromisoformat(end_text)
            if end_text else None
        )
    except (TypeError, ValueError):
        return {
            "exemption_status": "needs_review",
            "reason": "Rule effective dates are invalid."
        }

    if period.get("legal_status") not in {"IN_FORCE", "SCHEDULED"}:
        return {
            "exemption_status": "not_authorized",
            "reason": "Rule is not in an applicable legal status."
        }

    if on_date < start_date:
        return {
            "exemption_status": "not_yet_effective",
            "effective_from": start_text,
            "reason": "The exemption is not effective yet."
        }

    if end_date and on_date > end_date:
        return {
            "exemption_status": "not_authorized",
            "reason": "The rule's effective period has ended."
        }

    category = product_data.get("food_category")
    infant_status = product_data.get("is_infant_nutrition")

    if not category or infant_status is None:
        return {
            "exemption_status": "needs_review",
            "reason": (
                "Food category and infant-nutrition classification "
                "are required."
            )
        }

    if not isinstance(infant_status, bool):
        return {
            "exemption_status": "needs_review",
            "reason": "Infant-nutrition classification must be boolean."
        }

    if infant_status is False:
        return {
            "exemption_status": "does_not_apply",
            "reason": "Product is not classified as infant nutrition."
        }

    return {
        "exemption_status": "exemption_applies",
        "rule_id": rule["rule_id"],
        "framework": "FSSAI",
        "food_category": category,
        "exempted_declarations": [
            "per_serve_rda_percentage",
            "servings_per_pack"
        ],
        "effective_from": start_text,
        "reason": (
            "The configured infant-nutrition exemption applies. "
            "This is an exemption determination, not an overall "
            "product compliance result."
        )
    }
