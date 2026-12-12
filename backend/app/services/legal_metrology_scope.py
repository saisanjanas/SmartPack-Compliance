"""
Policy-driven Legal Metrology Rule 3 scope assessment.

The policy is advisory until it has explicit legal verification and automation
approval. A provisional scope result must never be used by the compliance
engine to skip a legal rule.
"""
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path


APPLICABLE = "APPLICABLE"
NOT_APPLICABLE = "NOT_APPLICABLE"
NEEDS_REVIEW = "NEEDS_REVIEW"

BASE_DIR = Path(__file__).resolve().parents[3]
SCOPE_POLICY_FILE = BASE_DIR / "Regulatory_Knowledge" / "legal_metrology_scope_policy.json"

SPECIFIED_50KG_CATEGORIES = {
    "CEMENT",
    "FERTILIZER",
    "AGRICULTURAL_FARM_PRODUCE",
}


def _normalize_category(value):
    if not isinstance(value, str) or not value.strip():
        return None
    return "_".join(value.strip().upper().replace("-", " ").split())


def _parse_quantity(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        quantity = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    if not quantity.is_finite() or quantity <= 0:
        return None
    return quantity


def load_scope_policy():
    """Load and structurally validate the Rule 3 policy; never invent a fallback."""
    try:
        with open(SCOPE_POLICY_FILE, "r", encoding="utf-8") as handle:
            policy = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None, "Legal Metrology scope policy is missing or unreadable."

    if not isinstance(policy, dict) or policy.get("policy_id") != "LM_PCR_CHAPTER_II_SCOPE_2026":
        return None, "Legal Metrology scope policy identity is invalid."

    exclusions = policy.get("exclusions")
    if not isinstance(exclusions, list) or not exclusions:
        return None, "Legal Metrology scope policy has no valid exclusions."

    by_id = {}
    for item in exclusions:
        if not isinstance(item, dict):
            return None, "Legal Metrology scope policy contains a malformed exclusion."
        exclusion_id = item.get("exclusion_id")
        if not isinstance(exclusion_id, str) or not exclusion_id.strip() or exclusion_id in by_id:
            return None, "Legal Metrology scope policy contains a missing or duplicate exclusion ID."
        if exclusion_id in {"LM_SCOPE_QUANTITY_OVER_25", "LM_SCOPE_SPECIFIED_BAGS_OVER_50"}:
            if item.get("comparison") != "STRICTLY_GREATER_THAN":
                return None, f"Exclusion '{exclusion_id}' has an unsupported comparison."
        by_id[exclusion_id] = item

    required_ids = {
        "LM_SCOPE_QUANTITY_OVER_25",
        "LM_SCOPE_SPECIFIED_BAGS_OVER_50",
        "LM_SCOPE_INDUSTRIAL_CONSUMER",
        "LM_SCOPE_INSTITUTIONAL_CONSUMER",
    }
    if not required_ids.issubset(by_id):
        return None, "Legal Metrology scope policy is missing a required configured exclusion."

    for exclusion_id in ("LM_SCOPE_QUANTITY_OVER_25", "LM_SCOPE_SPECIFIED_BAGS_OVER_50"):
        threshold = by_id[exclusion_id].get("quantity_threshold")
        parsed = _parse_quantity(threshold)
        if parsed is None:
            return None, f"Exclusion '{exclusion_id}' has an invalid quantity threshold."

    general = by_id["LM_SCOPE_QUANTITY_OVER_25"]
    if not isinstance(general.get("applicable_units"), list) or not general["applicable_units"]:
        return None, "General package-size exclusion has no supported units."

    special = by_id["LM_SCOPE_SPECIFIED_BAGS_OVER_50"]
    if (
        not isinstance(special.get("commodity_categories"), list)
        or not special["commodity_categories"]
        or not isinstance(special.get("unit"), str)
        or not isinstance(special.get("package_type"), str)
    ):
        return None, "Specified commodity-bag exclusion is incomplete."

    for exclusion_id in ("LM_SCOPE_INDUSTRIAL_CONSUMER", "LM_SCOPE_INSTITUTIONAL_CONSUMER"):
        requirements = by_id[exclusion_id].get("requirements")
        if not isinstance(requirements, list) or not requirements:
            return None, f"Exclusion '{exclusion_id}' has incomplete requirements."

    return policy, None


def _result(status, reason, exclusion_id=None, policy=None):
    policy = policy if isinstance(policy, dict) else {}
    authorized = (
        policy.get("implementation_status") == "IMPLEMENTED"
        and policy.get("verification_status") == "VERIFIED"
        and policy.get("automation_status") == "ENABLED"
    )
    return {
        "framework": "LEGAL_METROLOGY",
        "scope": "CHAPTER_II_RETAIL_SALE_PROVISIONS",
        "status": status,
        "reason": reason,
        "exclusion_id": exclusion_id,
        "policy_id": policy.get("policy_id"),
        "policy_version": policy.get("policy_version"),
        "implementation_status": policy.get("implementation_status"),
        "verification_status": policy.get("verification_status"),
        "automation_status": policy.get("automation_status"),
        "decision_authorized": authorized,
        "review_required": status == NEEDS_REVIEW or not authorized,
    }


def evaluate_legal_metrology_scope(product_data):
    """
    Evaluate only the Rule 3 exclusions declared in the policy.

    The returned scope status may be useful as a provisional assessment.
    `decision_authorized` is true only after legal verification and explicit
    automation enablement. Consumers must not use a provisional exclusion
    to skip legal checks.
    """
    policy, policy_error = load_scope_policy()
    if policy is None:
        return _result(NEEDS_REVIEW, policy_error)

    if not isinstance(product_data, dict):
        return _result(NEEDS_REVIEW, "Product information is missing or invalid.", policy=policy)

    exclusions = {item["exclusion_id"]: item for item in policy["exclusions"]}
    quantity = _parse_quantity(product_data.get("package_quantity"))
    if quantity is None:
        return _result(NEEDS_REVIEW, "A valid positive package quantity is required.", policy=policy)

    raw_unit = product_data.get("package_unit")
    if not isinstance(raw_unit, str) or not raw_unit.strip():
        return _result(NEEDS_REVIEW, "Package quantity unit is missing or invalid.", policy=policy)

    unit = raw_unit.strip().lower()
    if unit in {"kg", "kgs", "kilogram", "kilograms"}:
        unit = "kg"
    elif unit in {"g", "gram", "grams"}:
        quantity = quantity / Decimal("1000")
        unit = "kg"
    elif unit in {"liter", "liters", "litre", "litres", "l"}:
        unit = "litre"
    elif unit in {"ml", "milliliter", "milliliters", "millilitre", "millilitres"}:
        quantity = quantity / Decimal("1000")
        unit = "litre"
    else:
        return _result(NEEDS_REVIEW, "Package quantity unit is not supported.", policy=policy)

    category = _normalize_category(product_data.get("commodity_category"))
    package_type = _normalize_category(product_data.get("package_type"))
    special = exclusions["LM_SCOPE_SPECIFIED_BAGS_OVER_50"]
    special_categories = {
        _normalize_category(item) for item in special["commodity_categories"]
    }
    special_unit = str(special["unit"]).strip().lower()
    special_package = _normalize_category(special["package_type"])
    is_special_bag = (
        category in special_categories
        and package_type == special_package
        and unit == special_unit
    )

    if is_special_bag:
        threshold = _parse_quantity(special["quantity_threshold"])
        if quantity > threshold:
            return _result(
                NOT_APPLICABLE,
                "Specified commodity bag exceeds the configured special threshold.",
                "LM_SCOPE_SPECIFIED_BAGS_OVER_50",
                policy,
            )
    else:
        general = exclusions["LM_SCOPE_QUANTITY_OVER_25"]
        general_units = {str(item).strip().lower() for item in general["applicable_units"]}
        if unit in general_units:
            threshold = _parse_quantity(general["quantity_threshold"])
            if quantity > threshold:
                return _result(
                    NOT_APPLICABLE,
                    "Package exceeds the configured general package-size threshold.",
                    "LM_SCOPE_QUANTITY_OVER_25",
                    policy,
                )

    buyer_type = _normalize_category(product_data.get("buyer_type"))
    if buyer_type in {"RETAIL", "INDIVIDUAL", "END_CONSUMER"}:
        return _result(APPLICABLE, "No configured Rule 3 exclusion applies.", policy=policy)

    if buyer_type in {"INDUSTRIAL", "INDUSTRIAL_CONSUMER"}:
        exclusion_id = "LM_SCOPE_INDUSTRIAL_CONSUMER"
    elif buyer_type in {"INSTITUTIONAL", "INSTITUTIONAL_CONSUMER"}:
        exclusion_id = "LM_SCOPE_INSTITUTIONAL_CONSUMER"
    else:
        return _result(NEEDS_REVIEW, "Buyer category is missing or not recognized.", policy=policy)

    direct_purchase = product_data.get("purchased_directly_from_manufacturer")
    intended_use = product_data.get("intended_for_buyer_use")

    # These are AND requirements. Any explicit false means the exclusion
    # is not established; missing/invalid facts without a false remain review.
    if direct_purchase is False or intended_use is False:
        return _result(
            APPLICABLE,
            "The industrial/institutional consumer exclusion is not established.",
            policy=policy,
        )
    if type(direct_purchase) is not bool or type(intended_use) is not bool:
        return _result(
            NEEDS_REVIEW,
            "Direct purchase and intended buyer use must be explicitly established.",
            policy=policy,
        )
    return _result(
        NOT_APPLICABLE,
        "Industrial or institutional consumer exclusion applies.",
        exclusion_id,
        policy,
    )
