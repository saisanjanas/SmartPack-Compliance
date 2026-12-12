"""Read-only catalogue-to-validator coverage audit.

The audit reports whether configured rule shapes have corresponding
implemented deterministic handlers. It never changes catalogue entries,
legal verification, applicability, or automation status.
"""

from collections import Counter


SUPPORTED_CHECK_TYPES = {
    "PRESENT",
    "ALLOWED_VALUES",
    "REGEX",
    "NUMERIC_RANGE",
    "DATE_FORMAT",
    "DATE_ORDER",  # dispatched directly by rule_evaluator.evaluate_check
    "LM_MRP_FORMAT",
    "LM_NET_QUANTITY_FORMAT",
    "FSSAI_LICENSE_FORMAT",
    "FSSAI_NUTRITION_PANEL",
}

SUPPORTED_METHODS = {
    "CHECKS",
    "REQUIRED_FIELDS",
    "CONDITIONAL_METADATA_CHECK",
    "CATEGORY_AND_EFFECTIVE_DATE_CHECK",
}

ALLOWED_CONDITION_OPERATORS = {
    "equals", "not_equals", "in", "exists", "is_true", "is_false"
}


def _machine_conditions_status(applicability):
    if not isinstance(applicability, dict):
        return "INVALID"
    conditions = applicability.get("conditions")
    if not isinstance(conditions, list) or not conditions:
        return "MISSING"
    for condition in conditions:
        if not isinstance(condition, dict):
            return "DESCRIPTIVE_OR_UNSTRUCTURED"
        field = condition.get("field")
        operator = condition.get("operator")
        if not isinstance(field, str) or not field.strip():
            return "INVALID"
        if operator not in ALLOWED_CONDITION_OPERATORS:
            return "INVALID"
        if operator in {"equals", "not_equals", "in"} and "value" not in condition:
            return "INVALID"
        if operator == "in" and (
            not isinstance(condition.get("value"), list)
            or not condition.get("value")
        ):
            return "INVALID"
    return "MACHINE_READABLE"


def _check_configuration_status(rule, method, validation):
    if method not in SUPPORTED_METHODS:
        return "UNSUPPORTED_METHOD", [], []

    if method == "CHECKS":
        checks = validation.get("checks")
        if not isinstance(checks, list) or not checks:
            return "MISSING_OR_INVALID_CHECK_LIST", [], []
        check_types = []
        unsupported = []
        malformed = []
        for index, check in enumerate(checks):
            if not isinstance(check, dict):
                unsupported.append("INVALID_CHECK_RECORD")
                malformed.append(index)
                continue
            field = check.get("field")
            check_type = check.get("type")
            check_types.append(check_type)
            if not isinstance(field, str) or not field.strip():
                malformed.append(index)
            if check_type not in SUPPORTED_CHECK_TYPES:
                unsupported.append(str(check_type))
        if malformed:
            return "MALFORMED_CHECK_CONFIGURATION", check_types, unsupported
        if unsupported:
            return "UNSUPPORTED_CHECK_TYPE", check_types, unsupported
        return "SUPPORTED", check_types, unsupported

    if method == "REQUIRED_FIELDS":
        fields = validation.get("required_fields")
        if not isinstance(fields, list) or not fields:
            return "MISSING_OR_INVALID_REQUIRED_FIELDS", [], []
        if any(not isinstance(field, str) or not field.strip() for field in fields):
            return "MALFORMED_REQUIRED_FIELDS", [], []
        return "SUPPORTED", ["PRESENT" for _ in fields], []

    # Only the Rule 6(10A) method currently has a dedicated handler in
    # compliance_engine.evaluate_country_of_origin_filter. Do not infer that
    # any other rule using a specialised method is implemented.
    if (
        method == "CONDITIONAL_METADATA_CHECK"
        and str(rule.get("rule_id", "")).strip().upper() == "LM_PCR_6_10A"
    ):
        return "SPECIALISED_HANDLER_IMPLEMENTED", [], []

    return "SPECIALISED_HANDLER_REQUIRES_EXPLICIT_REVIEW", [], []


def audit_catalogue(catalogue):
    """Return a deterministic read-only coverage report for a catalogue."""
    if not isinstance(catalogue, dict):
        raise TypeError("Catalogue must be a dictionary.")

    rules = catalogue.get("rules", [])
    if not isinstance(rules, list):
        raise ValueError("Catalogue 'rules' must be a list.")

    rows = []
    method_counts = Counter()
    check_type_counts = Counter()

    for index, rule in enumerate(rules):
        if not isinstance(rule, dict):
            rows.append({
                "rule_id": "UNKNOWN",
                "version_id": None,
                "coverage_status": "INVALID_RULE_RECORD",
                "validator_status": "INVALID_RULE_RECORD",
                "production_automation_eligible": False,
            })
            continue

        validation = rule.get("validation") or {}
        applicability = rule.get("applicability") or {}
        if not isinstance(validation, dict):
            validation = {}
        if not isinstance(applicability, dict):
            applicability = {}

        method = validation.get("method")
        method_counts[str(method)] += 1
        validator_status, check_types, unsupported_checks = (
            _check_configuration_status(rule, method, validation)
        )
        check_type_counts.update(str(value) for value in check_types)

        condition_status = _machine_conditions_status(applicability)
        evidence = rule.get("source_evidence") or {}
        if not isinstance(evidence, dict):
            evidence = {}
        missing_evidence = not bool(evidence.get("official_source"))
        scope_status = applicability.get("scope_status", "MISSING")

        verification_ok = rule.get("verification_status") == "VERIFIED"
        automation_ok = rule.get("automation_status") == "ENABLED"
        scope_ok = scope_status == "VERIFIED"
        method_ok = validator_status in {"SUPPORTED", "SPECIALISED_HANDLER_IMPLEMENTED"}
        conditions_ok = condition_status == "MACHINE_READABLE"
        evidence_ok = not missing_evidence

        blockers = []
        if not verification_ok:
            blockers.append("LEGAL_VERIFICATION_NOT_APPROVED")
        if not automation_ok:
            blockers.append("AUTOMATION_NOT_ENABLED")
        if not scope_ok:
            blockers.append("APPLICABILITY_SCOPE_NOT_VERIFIED")
        if not method_ok:
            blockers.append("VALIDATOR_NOT_FULLY_SUPPORTED")
        if not conditions_ok:
            blockers.append("APPLICABILITY_NOT_MACHINE_READABLE")
        if not evidence_ok:
            blockers.append("OFFICIAL_SOURCE_MISSING")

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
            "validator_status": validator_status,
            "check_types": check_types,
            "unsupported_check_types": unsupported_checks,
            "missing_official_source": missing_evidence,
            "production_automation_eligible": not blockers,
            "production_blockers": blockers,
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
        "supported_validator_count": sum(
            row.get("validator_status") in {"SUPPORTED", "SPECIALISED_HANDLER_IMPLEMENTED"} for row in rows
        ),
        "production_automation_eligible_count": sum(
            row.get("production_automation_eligible") is True for row in rows
        ),
        "rules": rows,
        "activation_note": (
            "This report is diagnostic only. It does not verify legal wording, "
            "approve applicability, enable automation, or establish product compliance. "
            "A supported validator is not legal approval."
        ),
    }
