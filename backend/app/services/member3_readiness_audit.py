"""Conservative, read-only readiness report for Member 3 regulatory automation.

A passing unit-test suite or one enabled rule is not sufficient evidence that
an entire regulatory system is production-ready. This report separates rule
version eligibility from system-wide integration and release gates.
"""

from collections import Counter

from app.services.regulatory_rule_manager import (
    get_catalogue_statistics,
    get_all_rules,
    validate_rule,
)


SYSTEM_PRODUCTION_GATES = {
    "approved_release_scope_defined": False,
    "legal_review_and_signoff_recorded": False,
    "rule_automation_validation_complete": False,
    "existing_database_integration_verified": False,
    "notification_delivery_and_scheduling_verified": False,
    "admin_permissions_and_version_workflow_verified": False,
    "end_to_end_staging_acceptance_passed": False,
    "security_and_operational_controls_verified": False,
}


def _rule_identity(rule):
    if not isinstance(rule, dict):
        return {"rule_id": None, "version_id": None}
    return {
        "rule_id": rule.get("rule_id"),
        "version_id": rule.get("version_id"),
    }


def _catalogue_integrity_issues(rules):
    """Detect identity defects while allowing multiple versions per rule ID."""
    version_ids = [
        rule.get("version_id")
        for rule in rules
        if isinstance(rule, dict) and rule.get("version_id")
    ]
    counts = Counter(version_ids)
    issues = []

    for index, rule in enumerate(rules):
        if not isinstance(rule, dict):
            issues.append({
                "type": "INVALID_RULE_RECORD",
                "index": index,
                "message": "Catalogue entry must be an object.",
            })
            continue
        if not rule.get("rule_id"):
            issues.append({
                "type": "MISSING_RULE_ID",
                "index": index,
                "version_id": rule.get("version_id"),
                "message": "Rule entry has no rule_id.",
            })
        if not rule.get("version_id"):
            issues.append({
                "type": "MISSING_VERSION_ID",
                "index": index,
                "rule_id": rule.get("rule_id"),
                "message": "Rule entry has no version_id.",
            })
        elif counts[rule["version_id"]] > 1:
            issues.append({
                "type": "DUPLICATE_VERSION_ID",
                "index": index,
                "rule_id": rule.get("rule_id"),
                "version_id": rule.get("version_id"),
                "message": "version_id must uniquely identify one catalogue entry.",
            })

    return issues


def build_member3_readiness_report():
    """Summarize readiness without changing catalogue or activation state."""
    try:
        statistics = get_catalogue_statistics()
        rules = get_all_rules()
    except Exception as exc:
        return {
            "readiness_status": "needs_review",
            "catalogue_loaded": False,
            "error": str(exc)[:500],
            "limited_rule_evaluation_ready": False,
            "production_legal_automation_ready": False,
            "production_system_ready": False,
            "production_gates": dict(SYSTEM_PRODUCTION_GATES),
        }

    usable = []
    blocked = []
    for rule in rules:
        identity = _rule_identity(rule)
        validation = validate_rule(rule)
        record = {
            **identity,
            "errors": validation.get("errors", []),
        }
        if validation.get("valid"):
            usable.append(record)
        else:
            blocked.append(record)

    integrity_issues = _catalogue_integrity_issues(rules)
    limited_ready = bool(usable) and not integrity_issues
    # No caller currently supplies a reviewed release scope or signed legal
    # approval record. Do not infer production readiness from a non-empty
    # usable-rule list. These gates must be deliberately implemented and
    # evidenced as part of release governance.
    production_legal_ready = False
    production_system_ready = all(SYSTEM_PRODUCTION_GATES.values())

    if integrity_issues:
        status = "catalogue_integrity_needs_review"
    elif usable:
        status = "limited_rule_evaluation_available"
    else:
        status = "regulatory_rules_blocked"

    return {
        "readiness_status": status,
        "catalogue_loaded": True,
        "catalogue_statistics": statistics,
        "total_rule_versions": len(rules),
        "total_rules": len(rules),  # backward-compatible field name
        "usable_rule_ids": [item["rule_id"] for item in usable],  # backward-compatible field name
        "usable_rule_versions": usable,
        "usable_rule_version_count": len(usable),
        "blocked_rule_versions": blocked,
        "blocked_rules": blocked,  # backward-compatible field name
        "blocked_rule_version_count": len(blocked),
        "catalogue_integrity_issues": integrity_issues,
        "limited_rule_evaluation_ready": limited_ready,
        "production_legal_automation_ready": production_legal_ready,
        "production_system_ready": production_system_ready,
        "production_gates": dict(SYSTEM_PRODUCTION_GATES),
        "legal_review_required": bool(blocked),
        "note": (
            "This is a technical readiness snapshot, not legal certification. "
            "A usable rule version does not establish system-wide production readiness. "
            "Production release requires an explicitly approved rule scope, documented "
            "legal sign-off, validated automation, verified integrations, security controls, "
            "and successful end-to-end staging acceptance."
        ),
    }
