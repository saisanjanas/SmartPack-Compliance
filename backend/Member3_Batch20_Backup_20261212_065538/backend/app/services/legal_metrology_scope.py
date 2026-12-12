
from decimal import Decimal, InvalidOperation


APPLICABLE = "APPLICABLE"
NOT_APPLICABLE = "NOT_APPLICABLE"
NEEDS_REVIEW = "NEEDS_REVIEW"


SPECIFIED_50KG_CATEGORIES = {
    "CEMENT",
    "FERTILIZER",
    "AGRICULTURAL_FARM_PRODUCE",
}


def _normalize_category(value):
    if not isinstance(value, str):
        return None

    return value.strip().upper().replace(" ", "_").replace("-", "_")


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


def _result(status, reason, exclusion_id=None):
    return {
        "framework": "LEGAL_METROLOGY",
        "scope": "CHAPTER_II_RETAIL_SALE_PROVISIONS",
        "status": status,
        "reason": reason,
        "exclusion_id": exclusion_id,
    }



def evaluate_legal_metrology_scope(product_data):
    """
    Evaluates whether Chapter II retail-sale provisions apply.

    Evaluates configured Rule 3 scope exclusions only.
    It does not determine overall Legal Metrology or FSSAI compliance.
    """

    if not isinstance(product_data, dict):
        return _result(
            NEEDS_REVIEW,
            "Product information is missing or invalid."
        )

    quantity = _parse_quantity(
        product_data.get("package_quantity")
    )

    if quantity is None:
        return _result(
            NEEDS_REVIEW,
            "A valid positive package quantity is required."
        )

    unit = product_data.get("package_unit")

    if not isinstance(unit, str) or not unit.strip():
        return _result(
            NEEDS_REVIEW,
            "Package quantity unit is missing or invalid."
        )

    unit = unit.strip().lower()

    if unit in {"kg", "kgs", "kilogram", "kilograms"}:
        unit = "kg"

    elif unit in {"g", "gram", "grams"}:
        quantity = quantity / Decimal("1000")
        unit = "kg"

    elif unit in {
        "liter", "liters", "litre", "litres", "l"
    }:
        unit = "litre"

    elif unit in {
        "ml", "milliliter", "milliliters",
        "millilitre", "millilitres"
    }:
        quantity = quantity / Decimal("1000")
        unit = "litre"

    else:
        return _result(
            NEEDS_REVIEW,
            "Package quantity unit is not supported."
        )

    category = _normalize_category(
        product_data.get("commodity_category")
    )

    package_type = _normalize_category(
        product_data.get("package_type")
    )

    is_special_bag = (
        category in SPECIFIED_50KG_CATEGORIES
        and package_type == "BAG"
        and unit == "kg"
    )

    if is_special_bag:
        if quantity > Decimal("50"):
            return _result(
                NOT_APPLICABLE,
                "Specified commodity bag exceeds 50 kg.",
                "LM_SCOPE_SPECIFIED_BAGS_OVER_50"
            )

    elif quantity > Decimal("25"):
        return _result(
            NOT_APPLICABLE,
            "Package exceeds the general 25 kg or 25 litre threshold.",
            "LM_SCOPE_QUANTITY_OVER_25"
        )

    buyer_type = _normalize_category(
        product_data.get("buyer_type")
    )

    if buyer_type in {"INDUSTRIAL", "INDUSTRIAL_CONSUMER"}:
        exclusion_id = "LM_SCOPE_INDUSTRIAL_CONSUMER"

    elif buyer_type in {
        "INSTITUTIONAL",
        "INSTITUTIONAL_CONSUMER"
    }:
        exclusion_id = "LM_SCOPE_INSTITUTIONAL_CONSUMER"

    elif buyer_type in {
        "RETAIL",
        "INDIVIDUAL",
        "END_CONSUMER"
    }:
        return _result(
            APPLICABLE,
            "No configured Rule 3 exclusion applies."
        )

    else:
        return _result(
            NEEDS_REVIEW,
            "Buyer category is missing or not recognized."
        )

    direct_purchase = product_data.get(
        "purchased_directly_from_manufacturer"
    )

    intended_use = product_data.get(
        "intended_for_buyer_use"
    )

    if not isinstance(direct_purchase, bool):
        return _result(
            NEEDS_REVIEW,
            "Direct purchase from the manufacturer must be established."
        )

    if not isinstance(intended_use, bool):
        return _result(
            NEEDS_REVIEW,
            "Intended use by the purchasing industry or institution must be established."
        )

    if direct_purchase and intended_use:
        return _result(
            NOT_APPLICABLE,
            "Industrial or institutional consumer exclusion applies.",
            exclusion_id
        )

    return _result(
        APPLICABLE,
        "The industrial or institutional consumer exclusion is not established."
    )
