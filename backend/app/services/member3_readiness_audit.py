"""Read-only readiness report for Member 3 regulatory automation."""

from app.services.regulatory_rule_manager import (
    get_catalogue_statistics,
    get_all_rules,
    validate_rule,
)


def build_member3_readiness_report():
    """Summarize legal-rule and integration readiness without changing state."""
    try:
        statistics = get_catalogue_statistics()
        rules = get_all_rules()
    except Exception as exc:
        return {
            "readiness_status": "needs_review",
            "catalogue_loaded": False,
            "error": str(exc)[:500],
            "production_legal_automation_ready": False,
        }

    blocked = []
    enabled = []
    for rule in rules:
        validation = validate_rule(rule)
        record = {
            "rule_id": rule.get("rule_id") if isinstance(rule, dict) else None,
            "errors": validation.get("errors", []),
        }
        if validation.get("valid"):
            enabled.append(record["rule_id"])
        else:
            blocked.append(record)

    return {
        "readiness_status": "ready_for_limited_rule_evaluation" if enabled else "regulatory_rules_blocked",
        "catalogue_loaded": True,
        "catalogue_statistics": statistics,
        "total_rules": len(rules),
        "usable_rule_ids": enabled,
        "blocked_rules": blocked,
        "production_legal_automation_ready": bool(enabled),
        "legal_review_required": bool(blocked),
        "note": (
            "This is a technical readiness snapshot, not legal certification. "
            "Rules remain blocked until legal verification, applicability, "
            "effective dates, evidence and automation approval all pass."
        ),
    }
