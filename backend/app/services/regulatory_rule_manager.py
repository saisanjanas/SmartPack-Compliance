
import json
import math
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[3]
CATALOGUE_FILE = (
    BASE_DIR
    / "Regulatory_Knowledge"
    / "regulatory_rule_catalogue.json"
)


def load_catalogue():
    if not CATALOGUE_FILE.exists():
        raise FileNotFoundError(
            f"Regulatory catalogue not found: {CATALOGUE_FILE}"
        )

    with open(CATALOGUE_FILE, "r", encoding="utf-8") as file:
        catalogue = json.load(file)

    catalogue.setdefault("rules", [])
    catalogue.setdefault("evidence_records", [])
    catalogue.setdefault("amendments", [])

    return catalogue


def get_all_rules():
    return load_catalogue()["rules"]


def get_all_evidence():
    return load_catalogue()["evidence_records"]


def parse_date(value):
    if not value:
        return None

    try:
        return date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None


def _valid_field_path(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 256:
        return False
    parts = value.split(".")
    return all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", part) for part in parts)


def _json_scalar(value):
    if value is None:
        return False
    if isinstance(value, float):
        return math.isfinite(value)
    return isinstance(value, (str, int, bool))


def validate_rule(rule):
    """Validate a rule using its existing nested JSON structure."""
    errors = []
    if not isinstance(rule, dict):
        return {"valid": False, "errors": ["Rule record must be an object."]}

    required_fields = [
        "rule_id",
        "version_id",
        "framework",
        "requirement",
    ]

    for field in required_fields:
        if not rule.get(field):
            errors.append(f"Missing required field: {field}")

    legal_reference = rule.get("legal_reference", {})
    applicability = rule.get("applicability", {})
    effective_period = rule.get("effective_period", {})
    source_evidence = rule.get("source_evidence", {})
    legal_reference = legal_reference if isinstance(legal_reference, dict) else {}
    applicability = applicability if isinstance(applicability, dict) else {}
    effective_period = effective_period if isinstance(effective_period, dict) else {}
    source_evidence = source_evidence if isinstance(source_evidence, dict) else {}

    if not legal_reference.get("sub_clause"):
        errors.append("Exact legal sub-clause is missing.")

    if not effective_period.get("effective_from"):
        errors.append("Effective date is missing.")

    parsed_start = parse_date(effective_period.get("effective_from"))
    if effective_period.get("effective_from") and not parsed_start:
        errors.append("Invalid effective date.")

    end_raw = effective_period.get("effective_until")
    parsed_end = parse_date(end_raw) if end_raw is not None else None
    if end_raw is not None and parsed_end is None:
        errors.append("Invalid effective-until date.")
    if parsed_start and parsed_end and parsed_end < parsed_start:
        errors.append("Effective-until date precedes effective-from date.")

    if not effective_period.get("legal_status"):
        errors.append("Legal status is missing.")

    allowed_statuses = {
        "IN_FORCE",
        "SCHEDULED",
        "REPEALED",
        "SUPERSEDED",
        "DRAFT",
    }

    if effective_period.get("legal_status") not in allowed_statuses:
        errors.append("Unknown legal status.")

    if not source_evidence.get("official_source"):
        errors.append("Official source URL is missing.")

    # Production rules require an explicit, verified scope and a complete
    # machine-readable applicability contract. Descriptive prose is useful
    # documentation, but it must never be treated as executable evidence.
    if applicability.get("scope_status") != "VERIFIED":
        errors.append("Applicability scope has not passed verification.")

    allowed_operators = {
        "equals", "not_equals", "in", "exists", "is_true", "is_false"
    }

    categories = applicability.get("product_categories")
    if categories is not None:
        if not isinstance(categories, list):
            errors.append("Product categories must be a list.")
        elif not categories or any(not isinstance(item, str) or not item.strip() for item in categories):
            errors.append("Product categories must contain non-empty text values.")

    exemptions = applicability.get("exemptions", [])
    if not isinstance(exemptions, list):
        errors.append("Exemptions must be stored as a structured list.")
    else:
        for index, exemption in enumerate(exemptions):
            prefix = f"Exemption {index + 1}"
            if not isinstance(exemption, dict):
                errors.append(f"{prefix} must be a machine-readable object; descriptive text cannot authorize an exclusion.")
                continue
            if not isinstance(exemption.get("exemption_id"), str) or not exemption.get("exemption_id", "").strip():
                errors.append(f"{prefix} requires a stable exemption_id.")
            if not isinstance(exemption.get("reason"), str) or not exemption.get("reason", "").strip():
                errors.append(f"{prefix} requires a reason.")
            exemption_conditions = exemption.get("conditions")
            if not isinstance(exemption_conditions, list) or not exemption_conditions:
                errors.append(f"{prefix} requires non-empty machine-readable conditions.")
            else:
                for condition_index, condition in enumerate(exemption_conditions):
                    if not isinstance(condition, dict):
                        errors.append(f"{prefix} condition {condition_index + 1} must be a structured object.")
                        continue
                    if not _valid_field_path(condition.get("field")):
                        errors.append(f"{prefix} condition {condition_index + 1} has no valid field path.")
                    if not isinstance(condition.get("operator"), str) or condition.get("operator") not in allowed_operators:
                        errors.append(f"{prefix} condition {condition_index + 1} uses an unsupported operator.")
                    elif condition.get("operator") in {"equals", "not_equals", "in"} and "value" not in condition:
                        errors.append(f"{prefix} condition {condition_index + 1} is missing its comparison value.")
                    elif condition.get("operator") in {"equals", "not_equals"} and not _json_scalar(condition.get("value")):
                        errors.append(f"{prefix} condition {condition_index + 1} comparison value must be a scalar.")
                    elif condition.get("operator") == "in" and (
                        not isinstance(condition.get("value"), list)
                        or not condition.get("value")
                        or any(not _json_scalar(item) for item in condition.get("value", []))
                    ):
                        errors.append(f"{prefix} condition {condition_index + 1} requires a non-empty list of scalar values.")

    conditions = applicability.get("conditions")
    if not isinstance(conditions, list) or not conditions:
        errors.append("Machine-readable applicability conditions are missing.")
    else:
        for index, condition in enumerate(conditions):
            prefix = f"Applicability condition {index + 1}"
            if not isinstance(condition, dict):
                errors.append(f"{prefix} must be a structured object.")
                continue

            field = condition.get("field")
            operator = condition.get("operator")
            if not _valid_field_path(field):
                errors.append(f"{prefix} has no valid field path.")
            if not isinstance(operator, str) or operator not in allowed_operators:
                errors.append(f"{prefix} uses an unsupported operator.")
            elif operator in {"equals", "not_equals", "in"} and "value" not in condition:
                errors.append(f"{prefix} is missing its comparison value.")
            elif operator in {"equals", "not_equals"} and not _json_scalar(condition.get("value")):
                errors.append(f"{prefix} comparison value must be a scalar.")
            elif operator == "in" and (
                not isinstance(condition.get("value"), list)
                or not condition.get("value")
                or any(not _json_scalar(item) for item in condition.get("value", []))
            ):
                errors.append(f"{prefix} requires a non-empty list of scalar values.")

    validation_config = rule.get("validation")
    if not isinstance(validation_config, dict):
        errors.append("Validation configuration must be a structured object.")
    else:
        method = validation_config.get("method")
        if method == "CHECKS":
            checks = validation_config.get("checks")
            supported_types = {
                "PRESENT", "ALLOWED_VALUES", "REGEX", "NUMERIC_RANGE",
                "DATE_FORMAT", "DATE_ORDER", "LM_MRP_FORMAT",
                "LM_NET_QUANTITY_FORMAT", "FSSAI_LICENSE_FORMAT",
                "FSSAI_NUTRITION_PANEL",
            }
            if not isinstance(checks, list) or not checks:
                errors.append("CHECKS validation requires a non-empty checks list.")
            else:
                for index, check in enumerate(checks):
                    prefix = f"Validation check {index + 1}"
                    if not isinstance(check, dict):
                        errors.append(f"{prefix} must be a structured object.")
                        continue
                    if not _valid_field_path(check.get("field")):
                        errors.append(f"{prefix} requires a valid field path.")
                    check_type = check.get("type")
                    if not isinstance(check_type, str) or check_type not in supported_types:
                        errors.append(f"{prefix} uses an unsupported validator type.")
                        continue
                    if check_type == "REGEX" and (
                        not isinstance(check.get("pattern"), str)
                        or not check.get("pattern")
                        or len(check.get("pattern", "")) > 512
                    ):
                        errors.append(f"{prefix} requires a valid bounded regex pattern.")
                    if check_type == "ALLOWED_VALUES" and (
                        not isinstance(check.get("allowed_values"), list)
                        or not check.get("allowed_values")
                    ):
                        errors.append(f"{prefix} requires a non-empty allowed_values list.")
                    if check_type == "NUMERIC_RANGE":
                        if check.get("minimum") is None and check.get("maximum") is None:
                            errors.append(f"{prefix} requires a minimum or maximum boundary.")
                    if check_type == "DATE_ORDER":
                        if not _valid_field_path(check.get("compare_field")):
                            errors.append(f"{prefix} requires a compare_field.")
                        if check.get("operator") not in {"before", "before_or_equal", "after", "after_or_equal"}:
                            errors.append(f"{prefix} has an unsupported date-order operator.")
                    if check_type == "REGEX":
                        pattern_value = check.get("pattern")
                        if isinstance(pattern_value, str):
                            try:
                                re.compile(pattern_value)
                            except re.error:
                                errors.append(f"{prefix} has an invalid regex pattern.")
                    if check_type == "ALLOWED_VALUES":
                        values = check.get("allowed_values")
                        if isinstance(values, list) and any(isinstance(item, (dict, list)) for item in values):
                            errors.append(f"{prefix} allowed_values must contain scalar values only.")
                    if check_type == "NUMERIC_RANGE":
                        parsed_bounds = {}
                        for bound_name in ("minimum", "maximum"):
                            bound = check.get(bound_name)
                            if bound is None:
                                continue
                            if isinstance(bound, bool):
                                errors.append(f"{prefix} {bound_name} must be a finite number.")
                                continue
                            try:
                                parsed = Decimal(str(bound))
                                if not parsed.is_finite():
                                    raise InvalidOperation
                                parsed_bounds[bound_name] = parsed
                            except (InvalidOperation, ValueError, TypeError):
                                errors.append(f"{prefix} {bound_name} must be a finite number.")
                        if (
                            "minimum" in parsed_bounds and "maximum" in parsed_bounds
                            and parsed_bounds["minimum"] > parsed_bounds["maximum"]
                        ):
                            errors.append(f"{prefix} minimum exceeds maximum.")
                    if check_type == "FSSAI_NUTRITION_PANEL":
                        nutrients = check.get("required_nutrients")
                        if not isinstance(nutrients, list) or not nutrients or any(
                            not isinstance(item, str) or not item.strip() for item in nutrients
                        ):
                            errors.append(f"{prefix} requires a non-empty required_nutrients list.")
                    if check.get("confidence_field") is not None and (
                        not _valid_field_path(check.get("confidence_field"))
                    ):
                        errors.append(f"{prefix} confidence_field must be a valid field path.")
                    if check.get("minimum_confidence") is not None:
                        threshold = check.get("minimum_confidence")
                        try:
                            parsed_threshold = Decimal(str(threshold))
                            if isinstance(threshold, bool) or not parsed_threshold.is_finite() or parsed_threshold < 0 or parsed_threshold > 1:
                                raise InvalidOperation
                        except (InvalidOperation, ValueError, TypeError):
                            errors.append(f"{prefix} minimum_confidence must be between 0 and 1.")
        elif method == "REQUIRED_FIELDS":
            required = validation_config.get("required_fields")
            if not isinstance(required, list) or not required or any(
                not _valid_field_path(item) for item in required
            ):
                errors.append("REQUIRED_FIELDS validation requires non-empty valid field paths.")
        elif method == "CONDITIONAL_METADATA_CHECK":
            required = validation_config.get("required_fields")
            if (
                rule.get("rule_id") != "LM_PCR_6_10A"
                or not isinstance(required, list)
                or not required
                or any(not _valid_field_path(item) for item in required)
                or not isinstance(validation_config.get("expected_condition"), str)
                or not validation_config.get("expected_condition", "").strip()
            ):
                errors.append("CONDITIONAL_METADATA_CHECK is only supported for the configured Rule 6(10A) handler with valid required fields.")
        elif method == "CATEGORY_AND_EFFECTIVE_DATE_CHECK":
            required = validation_config.get("required_fields")
            if (
                rule.get("rule_id") != "FSSAI_LD_5_3_B_IV_INFANT_NUTRITION"
                or not isinstance(required, list)
                or not required
                or any(not _valid_field_path(item) for item in required)
                or not isinstance(validation_config.get("expected_condition"), str)
                or not validation_config.get("expected_condition", "").strip()
            ):
                errors.append("CATEGORY_AND_EFFECTIVE_DATE_CHECK is only supported for the configured infant-nutrition handler with valid required fields.")
        else:
            errors.append("Validation method is missing or unsupported.")

    if rule.get("verification_status") != "VERIFIED":
        errors.append("Rule has not passed legal verification.")

    if rule.get("automation_status") != "ENABLED":
        errors.append(
            "Automation is not enabled: "
            + str(rule.get("automation_status"))
        )

    return {
        "valid": len(errors) == 0,
        "errors": errors,
    }


def is_rule_effective(rule, on_date=None):
    """Check legal effectiveness and automation readiness."""
    if on_date is None:
        on_date = date.today()
    elif isinstance(on_date, str):
        on_date = parse_date(on_date)

    if type(on_date) is not date:
        return False

    validation = validate_rule(rule)

    if not validation["valid"]:
        return False

    period = rule.get("effective_period", {})
    status = period.get("legal_status")

    if status not in {"IN_FORCE", "SCHEDULED"}:
        return False

    start = parse_date(period.get("effective_from"))
    end = parse_date(period.get("effective_until"))

    if not start or on_date < start:
        return False

    if end and on_date > end:
        return False

    return True


def get_verified_rules(on_date=None):
    return [
        rule
        for rule in get_all_rules()
        if is_rule_effective(rule, on_date)
    ]


def get_rules_by_framework(framework, on_date=None):
    return [
        rule
        for rule in get_verified_rules(on_date)
        if rule.get("framework") == framework
    ]


def get_rules_by_topic(topic, on_date=None):
    topic = topic.strip().lower()

    return [
        rule
        for rule in get_verified_rules(on_date)
        if topic in str(rule.get("topic", "")).lower()
        or topic in str(rule.get("requirement", "")).lower()
    ]


def get_rule_by_id(rule_id):
    return [
        rule
        for rule in get_all_rules()
        if rule.get("rule_id") == rule_id
    ]


def get_catalogue_statistics():
    catalogue = load_catalogue()
    rules = catalogue["rules"]

    verified = sum(
        rule.get("verification_status") == "VERIFIED"
        for rule in rules
    )

    scheduled = sum(
        rule.get("effective_period", {}).get("legal_status")
        == "SCHEDULED"
        for rule in rules
    )

    disabled = sum(
        rule.get("automation_status") != "ENABLED"
        for rule in rules
    )

    return {
        "catalogue_version": catalogue.get("catalogue_version"),
        "total_rules": len(rules),
        "verified_rules": verified,
        "pending_rules": len(rules) - verified,
        "currently_usable_rules": len(get_verified_rules()),
        "scheduled_rules": scheduled,
        "automation_not_enabled": disabled,
        "evidence_records": len(catalogue["evidence_records"]),
        "amendments": len(catalogue["amendments"]),
    }


if __name__ == "__main__":
    print("SMARTPACK REGULATORY RULE MANAGER")
    print("-" * 45)

    for key, value in get_catalogue_statistics().items():
        print(f"{key}: {value}")

    print("\nIndividual rule validation:")

    for rule in get_all_rules():
        print(f"\n{rule['rule_id']}")
        result = validate_rule(rule)
        print("Valid:", result["valid"])

        for error in result["errors"]:
            print(" -", error)

    print("\nCurrently usable rules:")

    for rule in get_verified_rules():
        print(rule["rule_id"])

    print("\nRule manager test completed.")
