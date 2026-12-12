"""
Strict, reusable rule-applicability evaluation for Member 3.

This module evaluates only structured, explicit product facts and rule
configuration. It never grants legal approval, enables automation, or treats
descriptive exemption text as executable law.
"""
from datetime import date, datetime


APPLICABLE = "APPLICABLE"
NOT_APPLICABLE = "NOT_APPLICABLE"
NEEDS_REVIEW = "NEEDS_REVIEW"
NOT_AUTHORIZED = "NOT_AUTHORIZED"
NOT_YET_EFFECTIVE = "NOT_YET_EFFECTIVE"
EXPIRED = "EXPIRED"

_ALLOWED_OPERATORS = {
    "equals", "not_equals", "in", "exists", "is_true", "is_false"
}
_CATEGORY_FIELDS = (
    "regulatory_product_category",
    "product_category",
    "commodity_category",
    "food_category",
)


def _normalise_category(value):
    if not isinstance(value, str) or not value.strip():
        return None
    return "_".join(value.strip().upper().replace("-", " ").split())


def _parse_iso_date(value):
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _read_path(data, path):
    if (
        not isinstance(path, str)
        or not path.strip()
        or len(path) > 256
        or any(not part or not part.replace("_", "a").isalnum() or part[0].isdigit() for part in path.split("."))
    ):
        return None, False
    current = data
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None, False
        current = current[part]
    return current, True


def evaluate_conditions(conditions, product_data):
    """Evaluate a non-empty AND-list; unknown facts never imply exclusion."""
    if not isinstance(conditions, list) or not conditions:
        return NEEDS_REVIEW, "No complete machine-readable applicability conditions are configured."

    unknown_reason = None
    for index, condition in enumerate(conditions):
        if not isinstance(condition, dict):
            return NEEDS_REVIEW, f"Applicability condition {index + 1} is not a machine-readable structured object."
        field = condition.get("field")
        operator = condition.get("operator")
        if not isinstance(field, str) or not field.strip() or operator not in _ALLOWED_OPERATORS:
            return NEEDS_REVIEW, f"Applicability condition {index + 1} has an unsupported field or operator."

        actual, present = _read_path(product_data, field)
        if operator == "exists":
            if not present or actual is None or (isinstance(actual, str) and not actual.strip()):
                unknown_reason = unknown_reason or f"Applicability fact '{field}' is missing or unreadable."
            continue

        if not present or actual is None or (isinstance(actual, str) and not actual.strip()):
            unknown_reason = unknown_reason or f"Applicability fact '{field}' is missing or unreadable."
            continue

        if operator in {"is_true", "is_false"}:
            if type(actual) is not bool:
                unknown_reason = unknown_reason or f"Applicability fact '{field}' must be an explicit boolean."
                continue
            matched = actual is (operator == "is_true")
        elif operator == "equals":
            expected = condition.get("value")
            matched = type(actual) is type(expected) and actual == expected
        elif operator == "not_equals":
            expected = condition.get("value")
            matched = type(actual) is type(expected) and actual != expected
        elif operator == "in":
            expected = condition.get("value")
            if not isinstance(expected, list) or not expected:
                return NEEDS_REVIEW, f"Applicability condition '{field}' has no valid comparison values."
            matched = any(type(actual) is type(item) and actual == item for item in expected)
        else:
            return NEEDS_REVIEW, f"Unsupported applicability operator '{operator}'."

        if not matched:
            return NOT_APPLICABLE, f"Explicit product fact '{field}' does not satisfy the rule's applicability condition."

    if unknown_reason:
        return NEEDS_REVIEW, unknown_reason
    return APPLICABLE, "All configured applicability conditions are explicitly satisfied."


def _evaluate_categories(config, product_data):
    categories = config.get("product_categories")
    if categories is None:
        return APPLICABLE, None
    if not isinstance(categories, list):
        return NEEDS_REVIEW, "Rule product_categories must be a list."
    if not categories:
        return NEEDS_REVIEW, "Rule product_categories is empty; legal scope must be explicitly configured."
    if any(_normalise_category(item) is None for item in categories):
        return NEEDS_REVIEW, "Rule contains an invalid product-category entry."

    supplied = []
    for field in _CATEGORY_FIELDS:
        if field in product_data:
            value = product_data.get(field)
            if not isinstance(value, str) or not value.strip():
                return NEEDS_REVIEW, f"Product category field '{field}' is present but invalid."
            supplied.append(_normalise_category(value))
    if not supplied:
        return NEEDS_REVIEW, "A product category is required to establish this rule's scope."
    if len(set(supplied)) > 1:
        return NEEDS_REVIEW, "Product category fields conflict; manual review is required."
    allowed = {_normalise_category(item) for item in categories}
    if supplied[0] not in allowed:
        return NOT_APPLICABLE, "The explicitly supplied product category is outside this rule's configured categories."
    return APPLICABLE, None


def _evaluate_exemptions(exemptions, product_data):
    if exemptions is None or exemptions == []:
        return APPLICABLE, None
    if not isinstance(exemptions, list):
        return NEEDS_REVIEW, "Rule exemptions must be a structured list."

    unknown_reason = None
    for index, exemption in enumerate(exemptions):
        if not isinstance(exemption, dict):
            return NEEDS_REVIEW, (
                "An exemption is descriptive text rather than a machine-readable "
                f"condition (entry {index + 1}); legal review is required."
            )
        exemption_id = exemption.get("exemption_id")
        conditions = exemption.get("conditions")
        if not isinstance(exemption_id, str) or not exemption_id.strip():
            return NEEDS_REVIEW, f"Exemption {index + 1} has no stable exemption_id."
        status, reason = evaluate_conditions(conditions, product_data)
        if status == APPLICABLE:
            return NOT_APPLICABLE, {
                "exemption_id": exemption_id,
                "reason": exemption.get("reason") or "A configured exemption condition is satisfied.",
            }
        if status == NEEDS_REVIEW:
            unknown_reason = unknown_reason or reason
    if unknown_reason:
        return NEEDS_REVIEW, unknown_reason
    return APPLICABLE, None


def evaluate_rule_applicability(rule, product_data, on_date=None, require_verified_scope=True):
    """
    Evaluate effective period, verified scope, product category, conditions,
    and structured exemptions. Does not mutate rule or product data.
    """
    if type(on_date) is datetime:
        return {"status": NEEDS_REVIEW, "reason": "Evaluation date must not contain a time component."}
    if on_date is None:
        on_date = date.today()
    if isinstance(on_date, str):
        on_date = _parse_iso_date(on_date)
    if type(on_date) is not date:
        return {"status": NEEDS_REVIEW, "reason": "Evaluation date is invalid."}
    if not isinstance(rule, dict) or not isinstance(product_data, dict):
        return {"status": NEEDS_REVIEW, "reason": "Rule and product data must be structured objects."}

    governed_rule = (
        rule.get("verification_status") is not None
        or rule.get("automation_status") is not None
    )
    period = rule.get("effective_period")
    if period is None and (require_verified_scope or governed_rule):
        return {"status": NEEDS_REVIEW, "reason": "Rule effective-period metadata is missing."}
    if period is not None:
        if not isinstance(period, dict):
            return {"status": NEEDS_REVIEW, "reason": "Rule effective_period metadata is malformed."}
        start_raw = period.get("effective_from")
        end_raw = period.get("effective_until")
        start = _parse_iso_date(start_raw)
        end = _parse_iso_date(end_raw) if end_raw is not None else None
        if start is None or (end_raw is not None and end is None):
            return {"status": NEEDS_REVIEW, "reason": "Rule effective dates are missing or invalid."}
        legal_status = period.get("legal_status")
        if legal_status not in {"IN_FORCE", "SCHEDULED"}:
            return {"status": NOT_AUTHORIZED, "reason": "Rule legal status is not automation-authorized."}
        if on_date < start:
            return {"status": NOT_YET_EFFECTIVE, "effective_from": start.isoformat(), "reason": "Rule is not effective on the evaluation date."}
        if end is not None and on_date > end:
            return {"status": EXPIRED, "effective_until": end.isoformat(), "reason": "Rule effective period has ended."}

    verification = rule.get("verification_status")
    automation = rule.get("automation_status")
    # A governed/production assessment requires both explicit gates.
    if require_verified_scope or governed_rule:
        if verification != "VERIFIED":
            return {"status": NOT_AUTHORIZED, "reason": "Rule has not passed legal verification."}
        if automation != "ENABLED":
            return {"status": NOT_AUTHORIZED, "reason": "Rule automation is not enabled."}

    config = rule.get("applicability")
    if not isinstance(config, dict):
        return {"status": NEEDS_REVIEW, "reason": "Rule applicability configuration is missing or malformed."}

    if require_verified_scope and "scope_status" in config and config.get("scope_status") != "VERIFIED":
        return {"status": NEEDS_REVIEW, "reason": "The rule's applicability scope is not verified; legal review is required."}
    if require_verified_scope and "scope_status" not in config and (
        verification == "VERIFIED" or automation == "ENABLED"
    ):
        return {"status": NEEDS_REVIEW, "reason": "Governed rule has no explicit verified scope status."}

    category_status, category_reason = _evaluate_categories(config, product_data)
    if category_status != APPLICABLE:
        return {"status": category_status, "reason": category_reason}

    conditions = config.get("conditions")
    if conditions is not None:
        condition_status, condition_reason = evaluate_conditions(conditions, product_data)
        if condition_status != APPLICABLE:
            return {"status": condition_status, "reason": condition_reason}
    elif config.get("product_categories"):
        condition_status = APPLICABLE
    else:
        return {"status": NEEDS_REVIEW, "reason": "No machine-readable applicability conditions or product categories are configured."}

    exemption_status, exemption_detail = _evaluate_exemptions(config.get("exemptions", []), product_data)
    if exemption_status == NOT_APPLICABLE:
        return {
            "status": NOT_APPLICABLE,
            "reason": exemption_detail.get("reason"),
            "exemption_id": exemption_detail.get("exemption_id"),
        }
    if exemption_status == NEEDS_REVIEW:
        return {"status": NEEDS_REVIEW, "reason": exemption_detail}

    return {"status": APPLICABLE, "reason": "Rule scope, applicability conditions, and configured exemptions were evaluated."}
