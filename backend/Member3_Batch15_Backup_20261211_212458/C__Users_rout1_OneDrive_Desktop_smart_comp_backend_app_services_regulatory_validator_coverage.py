"""Audit catalogue-to-validator coverage without enabling legal rules.

This module is diagnostic only. It never changes catalogue entries or
production activation status.
"""

from collections import Counter


SUPPORTED_CHECK_TYPES = {
    "PRESENT",
    "ALLOWED_VALUES",
    "REGEX",
    "NUMERIC_RANGE",
    "DATE_FORMAT",
    "LM_MRP_FORMAT",
    "LM_NET_QUANTITY_FORMAT",
    "FSSAI_LICENSE_FORMAT",
    "FSSAI_NUTRITION_PANEL",
}

SUPPORTED_METHODS = {
    "CHECKS",
    "REQUIRED_FIELDS",
    "CONDITIONAL_METADATA_CHECK",  # specialised compliance_engine handler
    "CATEGORY_AND_EFFECTIVE_DATE_CHECK",  # product_applicability helper
}


def _machine_conditions_status(applicability):
    conditions = applicability.get("conditions")
    if not isinstance(conditions, list) or not conditions:
        return "MISSING"

    allowed_operators = {
        "equals", "not_equals", "in", "exists", "is_true", "is_false"
    }
    for condition in conditions:
        if not isinstance(condition, dict):
            return "DESCRIPTIVE_OR_UNSTRUCTURED"
        field = condition.get("field")
        operator = condition.get("operator")
        if not isinstance(field, str) or not field.strip():
            return "INVALID"
        if operator not in allowed_operators:
            return "INVALID"
        if operator in {"equals", "not_equals", "in"} and "value" not in condition:
            return "INVALID"
        if operator == "in" and (
            not isinstance(condition.get("value"), list)
            or not condition.get("value")
        ):
            return "INVALID"
    return "MACHINE_READABLE"


def audit_catalogue(catalogue):
    """Return a read-only coverage report for a loaded catalogue mapping."""
    if not isinstance(catalogue, dict):
        raise TypeError("Catalogue must be a dictionary.")

    rules = catalogue.get("rules", [])
    if not isinstance(rules, list):
        raise ValueError("Catalogue 'rules' must be a list.")

    rows = []
    method_counts = Counter()
    check_type_counts = Counter()

    for rule in rules:
        if not isinstance(rule, dict):
            rows.append({
                "rule_id": "UNKNOWN",
                "coverage_status": "INVALID_RULE_RECORD",
            })
            continue

        validation = rule.get("validation") or {}
        applicability = rule.get("applicability") or {}
        method = validation.get("method")
        method_counts[str(method)] += 1

        checks = validation.get("checks", [])
        check_types = []
        unsupported_checks = []
        if isinstance(checks, list):
            for check in checks:
                if not isinstance(check, dict):
                    unsupported_checks.append("INVALID_CHECK_RECORD")
                    continue
                check_type = check.get("type")
                check_types.append(check_type)
                check_type_counts[str(check_type)] += 1
                if check_type not in SUPPORTED_CHECK_TYPES:
                    unsupported_checks.append(str(check_type))

        condition_status = _machine_conditions_status(applicability)
        if method not in SUPPORTED_METHODS:
            method_status = "UNSUPPORTED_METHOD"
        elif method == "CHECKS" and (not checks or unsupported_checks):
            method_status = "INCOMPLETE_OR_UNSUPPORTED_CHECKS"
        elif method == "REQUIRED_FIELDS" and not validation.get("required_fields"):
            method_status = "MISSING_REQUIRED_FIELDS"
        elif method in {"CONDITIONAL_METADATA_CHECK", "CATEGORY_AND_EFFECTIVE_DATE_CHECK"}:
            method_status = "SPECIALISED_HANDLER_REQUIRED"
        else:
            method_status = "SUPPORTED"

        evidence = rule.get("source_evidence") or {}
        missing_evidence = not bool(evidence.get("official_source"))
        scope_status = applicability.get("scope_status", "MISSING")

        rows.append({
            "rule_id": rule.get("rule_id", "UNKNOWN"),
            "version_id": rule.get("version_id"),
            "framework": rule.get("framework"),
            "verification_status": rule.get("verification_status"),
            "automation_status": rule.get("automation_status"),
            "legal_status": (rule.get("effective_period") or {}).get("legal_status"),
            "scope_status": scope_status,
            "applicability_conditions": condition_status,
            "validation_method": method,
            "validator_status": method_status,
            "check_types": check_types,
            "unsupported_check_types": unsupported_checks,
            "missing_official_source": missing_evidence,
        })

    return {
        "catalogue_version": catalogue.get("catalogue_version"),
        "total_rules": len(rules),
        "verification_counts": dict(Counter(
            str(rule.get("verification_status", "MISSING"))
            for rule in rules if isinstance(rule, dict)
        )),
        "automation_counts": dict(Counter(
            str(rule.get("automation_status", "MISSING"))
            for rule in rules if isinstance(rule, dict)
        )),
        "scope_counts": dict(Counter(
            str((rule.get("applicability") or {}).get("scope_status", "MISSING"))
            for rule in rules if isinstance(rule, dict)
        )),
        "applicability_counts": dict(Counter(
            row.get("applicability_conditions", "INVALID") for row in rows
        )),
        "validator_method_counts": dict(method_counts),
        "check_type_counts": dict(check_type_counts),
        "rules": rows,
        "activation_note": (
            "This report is diagnostic only. It does not verify legal wording, "
            "enable automation, or establish product compliance."
        ),
    }
