"""Governed, persistence-neutral admin workflow for regulatory rule records.

This module transforms the existing catalogue structure in memory. It does not
write JSON files, call Supabase, create routes, authenticate tokens, or bypass
Member 2's existing authorization and persistence layer. Callers must persist
returned catalogue data through the approved existing repository/API and store
the returned audit event in the existing audit mechanism.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime, timezone
from typing import Any
from urllib.parse import urlparse

from app.services import regulatory_rule_manager as rule_manager
from app.services.regulatory_validator_coverage import audit_catalogue


ADMIN_ROLE = "admin"
IMMUTABLE_FIELDS = {"rule_id", "version_id"}
GOVERNANCE_FIELDS = {"verification_status", "automation_status"}


class AdminWorkflowError(ValueError):
    """Expected validation, authorization, or concurrency failure."""


def _require_admin(actor: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(actor, dict) or actor.get("role") != ADMIN_ROLE:
        raise AdminWorkflowError("Administrator role is required.")
    actor_id = actor.get("id")
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise AdminWorkflowError("Authenticated administrator ID is required.")
    return actor


def _catalogue_copy(catalogue: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(catalogue, dict) or not isinstance(catalogue.get("rules"), list):
        raise AdminWorkflowError("A catalogue object containing a rules list is required.")
    return deepcopy(catalogue)


def _audit_event(action: str, rule: dict[str, Any], actor: dict[str, Any], reason: str, details=None):
    return {
        "action": action,
        "entity_type": "legal_rule",
        "rule_id": rule.get("rule_id"),
        "version_id": rule.get("version_id"),
        "actor_id": actor["id"],
        "actor_role": actor["role"],
        "reason": reason.strip(),
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "details": details or {},
    }


def _find_rule(catalogue: dict[str, Any], rule_id: str, version_id: str | None = None):
    matches = [r for r in catalogue["rules"] if isinstance(r, dict) and r.get("rule_id") == rule_id]
    if version_id is not None:
        matches = [r for r in matches if r.get("version_id") == version_id]
    if not matches:
        raise AdminWorkflowError("Regulatory rule/version was not found.")
    if version_id is None and len(matches) > 1:
        raise AdminWorkflowError("Multiple versions exist; specify version_id explicitly.")
    return matches[0]


def list_rules(catalogue: dict[str, Any], *, framework: str | None = None,
               verification_status: str | None = None,
               automation_status: str | None = None,
               rule_id: str | None = None) -> list[dict[str, Any]]:
    """Return copies of rules matching optional admin-console filters."""
    source = _catalogue_copy(catalogue)["rules"]
    result = []
    for rule in source:
        if not isinstance(rule, dict):
            continue
        if framework and rule.get("framework") != framework:
            continue
        if verification_status and rule.get("verification_status") != verification_status:
            continue
        if automation_status and rule.get("automation_status") != automation_status:
            continue
        if rule_id and rule.get("rule_id") != rule_id:
            continue
        result.append(rule)
    return result


def _validate_new_record(rule: dict[str, Any]) -> None:
    if not isinstance(rule, dict):
        raise AdminWorkflowError("Rule record must be an object.")
    for field in ("rule_id", "version_id", "framework", "requirement"):
        if not isinstance(rule.get(field), str) or not rule[field].strip():
            raise AdminWorkflowError(f"Missing required field: {field}")
    legal_ref = rule.get("legal_reference")
    if not isinstance(legal_ref, dict) or not legal_ref.get("sub_clause"):
        raise AdminWorkflowError("Exact legal sub-clause is required for a rule record.")
    period = rule.get("effective_period")
    if not isinstance(period, dict) or not rule_manager.parse_date(period.get("effective_from")):
        raise AdminWorkflowError("A valid ISO effective_from date is required.")
    evidence = rule.get("source_evidence")
    source = evidence.get("official_source") if isinstance(evidence, dict) else None
    parsed = urlparse(source or "")
    if parsed.scheme != "https" or not parsed.netloc:
        raise AdminWorkflowError("An HTTPS official_source URL is required.")


def add_rule(catalogue: dict[str, Any], rule: dict[str, Any], *, actor: dict[str, Any],
             reason: str, expected_catalogue_version: str | None = None):
    """Add a new draft only; creation can never enable legal automation."""
    actor = _require_admin(actor)
    if not isinstance(reason, str) or not reason.strip():
        raise AdminWorkflowError("A reason is required for the audit trail.")
    updated = _catalogue_copy(catalogue)
    if expected_catalogue_version is not None and updated.get("catalogue_version") != expected_catalogue_version:
        raise AdminWorkflowError("Catalogue version conflict; reload before retrying.")
    candidate = deepcopy(rule)
    _validate_new_record(candidate)
    if any(r.get("version_id") == candidate["version_id"] for r in updated["rules"] if isinstance(r, dict)):
        raise AdminWorkflowError("version_id must be unique across the catalogue.")
    candidate["verification_status"] = "PENDING_LEGAL_REVIEW"
    candidate["automation_status"] = "DISABLED"
    updated["rules"].append(candidate)
    return {"catalogue": updated, "rule": deepcopy(candidate),
            "audit_event": _audit_event("RULE_DRAFT_CREATED", candidate, actor, reason)}


def update_rule(catalogue: dict[str, Any], rule_id: str, version_id: str,
                changes: dict[str, Any], *, actor: dict[str, Any], reason: str,
                expected_catalogue_version: str | None = None):
    """Update a version's descriptive fields; legal-content changes reset approval."""
    actor = _require_admin(actor)
    if not isinstance(reason, str) or not reason.strip():
        raise AdminWorkflowError("A reason is required for the audit trail.")
    if not isinstance(changes, dict) or not changes:
        raise AdminWorkflowError("At least one change is required.")
    if IMMUTABLE_FIELDS.intersection(changes) or GOVERNANCE_FIELDS.intersection(changes):
        raise AdminWorkflowError("Identity and governance statuses cannot be edited directly.")
    updated = _catalogue_copy(catalogue)
    if expected_catalogue_version is not None and updated.get("catalogue_version") != expected_catalogue_version:
        raise AdminWorkflowError("Catalogue version conflict; reload before retrying.")
    target = _find_rule(updated, rule_id, version_id)
    before = deepcopy(target)
    for key, value in changes.items():
        target[key] = deepcopy(value)
    _validate_new_record(target)
    # Any edit to legal meaning, scope, applicability, effective period or source
    # evidence invalidates prior approval and disables automation pending review.
    legal_fields = {"framework", "rule_type", "requirement", "legal_reference",
                    "applicability", "effective_period", "validation", "source_evidence",
                    "amendment_history", "topic"}
    changed_legal = bool(legal_fields.intersection(changes))
    if changed_legal:
        target["verification_status"] = "PENDING_LEGAL_REVIEW"
        target["automation_status"] = "DISABLED"
    return {"catalogue": updated, "rule": deepcopy(target),
            "audit_event": _audit_event("RULE_UPDATED", target, actor, reason,
                                         {"changed_fields": sorted(changes),
                                          "legal_review_reset": changed_legal,
                                          "previous_verification_status": before.get("verification_status"),
                                          "previous_automation_status": before.get("automation_status")})}


def create_version(catalogue: dict[str, Any], rule_id: str, current_version_id: str,
                   new_version_id: str, changes: dict[str, Any], *, actor: dict[str, Any],
                   reason: str, expected_catalogue_version: str | None = None):
    """Append an immutable historical version; new version starts pending/disabled."""
    actor = _require_admin(actor)
    if not isinstance(reason, str) or not reason.strip():
        raise AdminWorkflowError("A reason is required for the audit trail.")
    if not isinstance(new_version_id, str) or not new_version_id.strip():
        raise AdminWorkflowError("new_version_id is required.")
    if not isinstance(changes, dict):
        raise AdminWorkflowError("changes must be an object.")
    if IMMUTABLE_FIELDS.intersection(changes) or GOVERNANCE_FIELDS.intersection(changes):
        raise AdminWorkflowError("Version identity and governance statuses are managed by workflow.")
    updated = _catalogue_copy(catalogue)
    if expected_catalogue_version is not None and updated.get("catalogue_version") != expected_catalogue_version:
        raise AdminWorkflowError("Catalogue version conflict; reload before retrying.")
    if any(r.get("version_id") == new_version_id for r in updated["rules"] if isinstance(r, dict)):
        raise AdminWorkflowError("new_version_id already exists.")
    current = _find_rule(updated, rule_id, current_version_id)
    new_rule = deepcopy(current)
    new_rule.update(deepcopy(changes))
    new_rule["version_id"] = new_version_id
    if "effective_period" not in changes:
        new_rule.setdefault("effective_period", {})["legal_status"] = "DRAFT"
    new_rule["verification_status"] = "PENDING_LEGAL_REVIEW"
    new_rule["automation_status"] = "DISABLED"
    _validate_new_record(new_rule)
    updated["rules"].append(new_rule)
    return {"catalogue": updated, "rule": deepcopy(new_rule),
            "audit_event": _audit_event("RULE_VERSION_CREATED", new_rule, actor, reason,
                                         {"previous_version_id": current_version_id,
                                          "new_version_id": new_version_id})}



def record_legal_review(catalogue: dict[str, Any], rule_id: str, version_id: str,
                       decision: str, *, actor: dict[str, Any], approval_reference: str,
                       reason: str, reviewed_at: datetime | None = None):
    """Record a referenced review decision; approval never enables automation.

    The caller is responsible for ensuring the referenced review was actually
    performed by a qualified legal reviewer. This function only records the
    supplied decision and preserves an auditable, disabled-by-default state.
    """
    actor = _require_admin(actor)
    if decision not in {"APPROVE", "REJECT"}:
        raise AdminWorkflowError("decision must be APPROVE or REJECT.")
    if not isinstance(approval_reference, str) or not approval_reference.strip():
        raise AdminWorkflowError("A legal review reference is required.")
    if not isinstance(reason, str) or not reason.strip():
        raise AdminWorkflowError("A reason is required for the audit trail.")
    updated = _catalogue_copy(catalogue)
    target = _find_rule(updated, rule_id, version_id)
    target["verification_status"] = (
        "VERIFIED" if decision == "APPROVE" else "PENDING_LEGAL_REVIEW"
    )
    # Legal approval and production automation are separate decisions.
    target["automation_status"] = "DISABLED"
    timestamp = (reviewed_at or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()
    target["legal_review"] = {
        "decision": decision,
        "reviewer_id": actor["id"],
        "approval_reference": approval_reference.strip(),
        "reviewed_at": timestamp,
        "notes": reason.strip(),
    }
    action = "LEGAL_REVIEW_APPROVED" if decision == "APPROVE" else "LEGAL_REVIEW_REJECTED"
    return {"catalogue": updated, "rule": deepcopy(target),
            "audit_event": _audit_event(action, target, actor, reason,
                                         {"approval_reference": approval_reference.strip(),
                                          "decision": decision})}


def activation_blockers(catalogue: dict[str, Any], rule_id: str, version_id: str,
                        *, on_date: date | None = None) -> list[str]:
    """Preflight legal, temporal, evidence, applicability and validator gates."""
    updated = _catalogue_copy(catalogue)
    target = _find_rule(updated, rule_id, version_id)
    blockers = []
    if target.get("verification_status") != "VERIFIED":
        blockers.append("LEGAL_VERIFICATION_NOT_APPROVED")
    period = target.get("effective_period") or {}
    if period.get("legal_status") != "IN_FORCE":
        blockers.append("RULE_NOT_CURRENTLY_IN_FORCE")
    effective_from = rule_manager.parse_date(period.get("effective_from"))
    effective_until = rule_manager.parse_date(period.get("effective_until"))
    today = on_date or date.today()
    if not effective_from:
        blockers.append("INVALID_OR_MISSING_EFFECTIVE_DATE")
    elif today < effective_from:
        blockers.append("FUTURE_EFFECTIVE_DATE")
    if effective_until and today > effective_until:
        blockers.append("EFFECTIVE_PERIOD_ENDED")
    applicability = target.get("applicability") or {}
    if applicability.get("scope_status") != "VERIFIED":
        blockers.append("APPLICABILITY_SCOPE_NOT_VERIFIED")
    evidence = target.get("source_evidence") or {}
    source = urlparse((evidence.get("official_source") or ""))
    if source.scheme != "https" or not source.netloc:
        blockers.append("OFFICIAL_SOURCE_MISSING_OR_INVALID")
    # Audit a temporary copy as enabled, without modifying the caller's data.
    probe = deepcopy(updated)
    for row in probe["rules"]:
        if isinstance(row, dict) and row.get("version_id") == version_id:
            row["automation_status"] = "ENABLED"
    coverage = audit_catalogue(probe)
    coverage_row = next((r for r in coverage["rules"] if r.get("version_id") == version_id), None)
    if not coverage_row or coverage_row.get("validator_status") not in {
        "SUPPORTED", "SPECIALISED_HANDLER_IMPLEMENTED"
    }:
        blockers.append("VALIDATOR_NOT_FULLY_SUPPORTED")
    if not coverage_row or coverage_row.get("applicability_conditions") != "MACHINE_READABLE":
        blockers.append("APPLICABILITY_NOT_MACHINE_READABLE")
    if not coverage_row or coverage_row.get("production_blockers"):
        blockers.append("CATALOGUE_COVERAGE_GATES_NOT_PASSED")
    # Reuse the strict manager validation after the temporary enablement.
    if coverage_row:
        candidate = next(r for r in probe["rules"] if isinstance(r, dict) and r.get("version_id") == version_id)
        if not rule_manager.validate_rule(candidate)["valid"]:
            blockers.append("RULE_MANAGER_VALIDATION_FAILED")
    return sorted(set(blockers))


def set_automation_status(catalogue: dict[str, Any], rule_id: str, version_id: str,
                           enabled: bool, *, actor: dict[str, Any], reason: str,
                           approval_reference: str | None = None,
                           on_date: date | None = None,
                           expected_catalogue_version: str | None = None):
    """Enable only after all gates and explicit approval reference; disable is always allowed."""
    actor = _require_admin(actor)
    if not isinstance(reason, str) or not reason.strip():
        raise AdminWorkflowError("A reason is required for the audit trail.")
    updated = _catalogue_copy(catalogue)
    if expected_catalogue_version is not None and updated.get("catalogue_version") != expected_catalogue_version:
        raise AdminWorkflowError("Catalogue version conflict; reload before retrying.")
    target = _find_rule(updated, rule_id, version_id)
    if enabled:
        if not isinstance(approval_reference, str) or not approval_reference.strip():
            raise AdminWorkflowError("A legal approval reference is required to enable automation.")
        blockers = activation_blockers(updated, rule_id, version_id, on_date=on_date)
        if blockers:
            raise AdminWorkflowError("Automation activation blocked: " + ", ".join(blockers))
        target["automation_status"] = "ENABLED"
        action = "RULE_AUTOMATION_ENABLED"
    else:
        target["automation_status"] = "DISABLED"
        action = "RULE_AUTOMATION_DISABLED"
    return {"catalogue": updated, "rule": deepcopy(target),
            "audit_event": _audit_event(action, target, actor, reason,
                                         {"approval_reference": approval_reference if enabled else None})}
