"""Read-only admin/UI projection; never evaluates or changes legal decisions."""

_ALLOWED_STATUSES = {"compliant", "non_compliant", "needs_review"}


def build_admin_compliance_view(report):
    if not isinstance(report, dict):
        return {"compliance_status": "needs_review", "decision_source": "rule_engine", "review_required": True, "findings": [], "message": "Invalid report; manual review required."}
    status = report.get("compliance_status", report.get("status", "needs_review"))
    if status not in _ALLOWED_STATUSES:
        status = "needs_review"
    source_findings = report.get("results", report.get("findings", []))
    if not isinstance(source_findings, list):
        source_findings = []
    findings = []
    for item in source_findings:
        if not isinstance(item, dict):
            continue
        findings.append({
            "rule_id": item.get("rule_id"),
            "field_checked": item.get("field_checked", item.get("field")),
            "result": item.get("result", "needs_review"),
            "legal_reference": item.get("legal_reference"),
            "explanation": item.get("explanation"),
            "evidence": item.get("evidence"),
        })
    return {
        "compliance_status": status,
        "decision_source": "rule_engine",
        "review_required": bool(report.get("review_required", status == "needs_review")),
        "evaluation_state": report.get("evaluation_state"),
        "total_rules_checked": report.get("total_rules_checked", 0),
        "total_findings": report.get("total_findings", len(findings)),
        "findings": findings,
        "ai_explanations": report.get("ai_explanations"),
        "message": report.get("message"),
    }
