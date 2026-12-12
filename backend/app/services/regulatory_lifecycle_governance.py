"""Batch 21 rule lifecycle governance: read-only audits and safe transition plans.

A transition plan is advisory. Persisting a version still requires the existing
version manager and authorised legal/governance approvals. This module never
activates automation.
"""
from __future__ import annotations
from datetime import date, timedelta
from copy import deepcopy
from pathlib import Path
from .regulatory_knowledge_governance import strict_iso_date, is_official_https_url, resolve_local_source_document

ALLOWED_LEGAL_STATUSES = {"IN_FORCE", "SCHEDULED", "REPEALED", "SUPERSEDED", "DRAFT"}
ALLOWED_REVIEW_STAGES = {"SOURCE_IDENTIFIED", "SOURCE_REVIEWED", "LEGAL_VERIFIED", "AUTOMATION_VALIDATED", "ENABLED"}


def _finding(severity, code, record_id, field, message):
    return {"severity": severity, "code": code, "record_id": record_id,
            "field": field, "message": message}


def audit_rule_lifecycle(catalogue, as_of=None):
    as_of = as_of or date.today()
    if isinstance(as_of, str): as_of = strict_iso_date(as_of)
    if not isinstance(as_of, date):
        return {"status": "INVALID_AUDIT_DATE", "findings": [], "summary": {}}
    if not isinstance(catalogue, dict) or not isinstance(catalogue.get("rules"), list):
        return {"status": "INVALID_CATALOGUE", "findings": [_finding("ERROR", "INVALID_CATALOGUE", None, None, "Catalogue rules must be a list.")], "summary": {}}
    findings = []
    by_rule = {}
    seen_versions = set()
    for index, rule in enumerate(catalogue["rules"]):
        if not isinstance(rule, dict):
            findings.append(_finding("ERROR", "RULE_NOT_OBJECT", str(index), None, "Rule must be an object.")); continue
        rid, vid = rule.get("rule_id"), rule.get("version_id")
        if not rid or not vid:
            findings.append(_finding("ERROR", "RULE_IDENTITY_MISSING", vid or str(index), "rule_id/version_id", "Logical and version identifiers are required.")); continue
        if vid in seen_versions:
            findings.append(_finding("ERROR", "DUPLICATE_VERSION_ID", vid, "version_id", "Version IDs must be globally unique."))
        seen_versions.add(vid)
        period = rule.get("effective_period") if isinstance(rule.get("effective_period"), dict) else {}
        start = strict_iso_date(period.get("effective_from"))
        end_raw = period.get("effective_until")
        end = strict_iso_date(end_raw) if end_raw is not None else None
        status = period.get("legal_status")
        if start is None:
            findings.append(_finding("ERROR", "EFFECTIVE_FROM_INVALID", vid, "effective_period.effective_from", "Strict YYYY-MM-DD is required."))
        if end_raw is not None and end is None:
            findings.append(_finding("ERROR", "EFFECTIVE_UNTIL_INVALID", vid, "effective_period.effective_until", "Strict YYYY-MM-DD or null is required."))
        if start and end and end < start:
            findings.append(_finding("ERROR", "EFFECTIVE_RANGE_REVERSED", vid, "effective_period", "End date precedes start date."))
        if status not in ALLOWED_LEGAL_STATUSES:
            findings.append(_finding("ERROR", "LEGAL_STATUS_INVALID", vid, "effective_period.legal_status", "Unknown legal lifecycle status."))
        if status == "SCHEDULED" and start and start <= as_of:
            findings.append(_finding("WARNING", "SCHEDULED_DATE_REACHED", vid, "effective_period", "Scheduled date has arrived; legal review is required. No automatic transition is performed."))
        if status in {"REPEALED", "SUPERSEDED"} and end is None:
            findings.append(_finding("WARNING", "CLOSED_VERSION_WITHOUT_END_DATE", vid, "effective_period.effective_until", "Closed legal version should have a recorded end date."))
        by_rule.setdefault(rid, []).append((start, end, rule))
        if rule.get("automation_status") == "ENABLED" and rule.get("verification_status") != "VERIFIED":
            findings.append(_finding("ERROR", "UNVERIFIED_RULE_AUTOMATION_ENABLED", vid, "automation_status", "Unverified rule cannot have automation enabled."))

    for rid, versions in by_rule.items():
        valid = sorted((x for x in versions if x[0] is not None), key=lambda x: x[0])
        for i, current in enumerate(valid):
            start, end, rule = current
            if i == 0: continue
            previous = valid[i - 1]
            pstart, pend, prule = previous
            if pend is None or start <= pend:
                findings.append(_finding("ERROR", "RULE_VERSION_PERIOD_OVERLAP", rule.get("version_id"), "effective_period", f"Versions for {rid} overlap or the prior version has no end date."))
            elif start > pend + timedelta(days=1):
                findings.append(_finding("WARNING", "RULE_VERSION_PERIOD_GAP", rule.get("version_id"), "effective_period", f"There is a date gap between versions of {rid}; confirm whether intentional."))
    amendments = catalogue.get("amendments", [])
    if not isinstance(amendments, list): amendments = []
    known_amendments = {a.get("amendment_id") for a in amendments if isinstance(a, dict)}
    for rid, versions in by_rule.items():
        for _, _, rule in versions:
            for item in rule.get("amendment_history", []) if isinstance(rule.get("amendment_history", []), list) else []:
                aid = item.get("amendment_id") if isinstance(item, dict) else None
                if aid and aid not in known_amendments:
                    findings.append(_finding("WARNING", "VERSION_AMENDMENT_REFERENCE_MISSING", rule.get("version_id"), "amendment_history", f"Amendment {aid} is not present in the catalogue amendment register."))
    counts = {s: sum(f["severity"] == s for f in findings) for s in ("ERROR", "WARNING", "INFO")}
    return {"status": "NEEDS_REVIEW" if counts["ERROR"] or counts["WARNING"] else "LIFECYCLE_AUDIT_CLEAR_NOT_APPROVAL",
            "as_of": as_of.isoformat(), "summary": {"logical_rules": len(by_rule), "rule_versions": len(catalogue["rules"]),
            "error_count": counts["ERROR"], "warning_count": counts["WARNING"]}, "findings": findings,
            "safety_notice": "Lifecycle audit only. It does not establish legal validity or activate rules."}


def validate_amendment_registration(amendment, existing_amendments=()):
    """Validate minimum source and chronology metadata before registration."""
    errors = []
    if not isinstance(amendment, dict):
        return {"valid": False, "errors": ["Amendment must be an object."], "automation_authorized": False}
    required = ("amendment_id", "notification_title", "notification_number", "notification_date", "effective_date", "official_source", "affected_rule", "change_type")
    for field in required:
        if not isinstance(amendment.get(field), str) or not amendment[field].strip():
            errors.append(f"Missing or invalid {field}.")
    nd = strict_iso_date(amendment.get("notification_date"))
    ed = strict_iso_date(amendment.get("effective_date"))
    if nd is None: errors.append("notification_date must be strict YYYY-MM-DD.")
    if ed is None: errors.append("effective_date must be strict YYYY-MM-DD.")
    publication_value = amendment.get("gazette_publication_date")
    pd = strict_iso_date(publication_value) if publication_value is not None else None
    if publication_value is not None and pd is None: errors.append("gazette_publication_date must be strict YYYY-MM-DD.")
    if nd and pd and pd < nd: errors.append("Gazette publication date cannot precede notification date.")
    if pd and ed and ed < pd: errors.append("Effective date cannot precede Gazette publication date.")
    if ed and nd and ed < nd: errors.append("Effective date cannot precede notification date.")
    if not is_official_https_url(amendment.get("official_source")):
        errors.append("official_source must be HTTPS on an approved official host.")
    page = amendment.get("source_page")
    if page is not None and (not isinstance(page, int) or isinstance(page, bool) or page < 1):
        errors.append("source_page must be a positive integer when supplied.")
    if not amendment.get("clause_reference"):
        errors.append("clause_reference is required for traceability.")
    if not amendment.get("transition_policy"):
        errors.append("transition_policy must describe the recorded transition rule or explicitly state 'NOT_STATED'.")
    if any(isinstance(x, dict) and x.get("amendment_id") == amendment.get("amendment_id") for x in existing_amendments):
        errors.append("amendment_id already exists.")
    return {"valid": not errors, "errors": errors, "automation_authorized": False,
            "registration_status": "SOURCE_IDENTIFIED" if not errors else "NEEDS_REVIEW"}


def preview_rule_version_transition(catalogue, rule_id, new_rule, amendment_id, reviewer, as_of=None):
    """Build a fail-closed transition preview without modifying catalogue."""
    as_of = as_of or date.today()
    if isinstance(as_of, str): as_of = strict_iso_date(as_of)
    errors = []
    if not isinstance(as_of, date): errors.append("A valid evaluation date is required.")
    if not isinstance(catalogue, dict): errors.append("Catalogue must be an object.")
    if not isinstance(new_rule, dict): errors.append("new_rule must be an object.")
    if not isinstance(reviewer, str) or not reviewer.strip(): errors.append("Reviewer identifier is required.")
    if errors:
        return {"valid": False, "errors": errors, "automation_authorized": False}
    rules = catalogue.get("rules", [])
    amendments = catalogue.get("amendments", [])
    existing = [r for r in rules if isinstance(r, dict) and r.get("rule_id") == rule_id]
    amendment = next((a for a in amendments if isinstance(a, dict) and a.get("amendment_id") == amendment_id), None)
    if not existing: errors.append("No existing logical rule found.")
    if amendment is None: errors.append("Amendment is not registered in the catalogue.")
    elif amendment.get("verification_status") not in {"SOURCE_VERIFIED", "LEGAL_VERIFIED"}:
        errors.append("Amendment source must be verified before version registration.")
    elif amendment.get("affected_rule") != rule_id:
        errors.append("Amendment does not identify the requested logical rule.")
    new_period = new_rule.get("effective_period") if isinstance(new_rule.get("effective_period"), dict) else {}
    if amendment is not None and new_period.get("effective_from") not in (None, amendment.get("effective_date")):
        errors.append("Replacement effective date must match the registered amendment.")
    if new_rule.get("rule_id") != rule_id: errors.append("Replacement must retain the logical rule_id.")
    if not new_rule.get("version_id"): errors.append("Replacement version_id is required.")
    if any(r.get("version_id") == new_rule.get("version_id") for r in rules if isinstance(r, dict)):
        errors.append("Replacement version_id already exists.")
    if existing and new_rule.get("framework") != existing[0].get("framework"):
        errors.append("Regulatory framework cannot change across versions.")
    eff = strict_iso_date(amendment.get("effective_date")) if amendment else None
    if amendment and eff is None: errors.append("Registered amendment effective date is invalid.")
    # Existing timeline must be coherent before a new version can be added.
    timeline = audit_rule_lifecycle(catalogue, as_of=as_of)
    if timeline["summary"].get("error_count", 0): errors.append("Existing rule-version timeline contains errors; resolve it before adding a version.")
    if eff and existing:
        open_current = [r for r in existing if r.get("effective_period", {}).get("legal_status") == "IN_FORCE" and not r.get("effective_period", {}).get("effective_until")]
        for old in open_current:
            old_start = strict_iso_date(old.get("effective_period", {}).get("effective_from"))
            if old_start and eff <= old_start: errors.append("Replacement must take effect after the current version starts.")
    if errors:
        return {"valid": False, "errors": errors, "automation_authorized": False}
    preview = deepcopy(catalogue)
    for old in preview["rules"]:
        if old.get("rule_id") == rule_id and old.get("effective_period", {}).get("legal_status") == "IN_FORCE" and not old.get("effective_period", {}).get("effective_until"):
            old["effective_period"]["effective_until"] = (eff - timedelta(days=1)).isoformat()
    replacement = deepcopy(new_rule)
    replacement.setdefault("effective_period", {})
    replacement["effective_period"].update({"effective_from": eff.isoformat(), "effective_until": None,
        "legal_status": "IN_FORCE" if eff <= as_of else "SCHEDULED"})
    replacement["automation_status"] = "DISABLED"
    replacement["amendment_history"] = list(replacement.get("amendment_history", [])) + [{
        "amendment_id": amendment_id, "notification_number": amendment.get("notification_number"),
        "notification_date": amendment.get("notification_date"), "effective_date": eff.isoformat(),
        "official_source": amendment.get("official_source"), "registered_by": reviewer.strip(),
        "registered_on": as_of.isoformat()}]
    preview["rules"].append(replacement)
    return {"valid": True, "errors": [], "preview_catalogue": preview,
            "new_version_id": replacement["version_id"],
            "new_legal_status": replacement["effective_period"]["legal_status"],
            "new_automation_status": "DISABLED", "automation_authorized": False,
            "note": "Preview only; no catalogue write or automation activation occurred."}



def audit_amendment_register(register, knowledge_root, as_of=None):
    """Audit the structured FSSAI amendment register against local source files.

    Unknown publication/effective dates are preserved as unknown and reported
    as warnings; the audit never derives dates from filenames or notification
    dates and never changes legal/automation status.
    """
    as_of = as_of or date.today()
    if isinstance(as_of, str): as_of = strict_iso_date(as_of)
    if not isinstance(as_of, date):
        return {"status": "INVALID_AUDIT_DATE", "findings": [], "summary": {}}
    if not isinstance(register, dict) or not isinstance(register.get("records"), list):
        return {"status": "INVALID_AMENDMENT_REGISTER",
                "findings": [_finding("ERROR", "INVALID_AMENDMENT_REGISTER", None, None,
                                       "Register must contain a records list.")], "summary": {}}
    findings = []
    seen = set()
    root = Path(knowledge_root).resolve()
    for index, record in enumerate(register["records"]):
        if not isinstance(record, dict):
            findings.append(_finding("ERROR", "AMENDMENT_RECORD_NOT_OBJECT", str(index), None,
                                     "Amendment record must be an object.")); continue
        aid = record.get("amendment_id") or str(index)
        if not isinstance(record.get("amendment_id"), str) or not record["amendment_id"].strip():
            findings.append(_finding("ERROR", "AMENDMENT_ID_MISSING", aid, "amendment_id", "A stable amendment_id is required."))
        elif aid in seen:
            findings.append(_finding("ERROR", "DUPLICATE_AMENDMENT_ID", aid, "amendment_id", "Amendment IDs must be unique."))
        seen.add(aid)
        for field in ("notification_title", "file_number", "transition_policy", "review_status"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                findings.append(_finding("ERROR", "AMENDMENT_METADATA_MISSING", aid, field,
                                         f"{field} is required for amendment traceability."))
        if record.get("review_status") not in ALLOWED_REVIEW_STAGES:
            findings.append(_finding("ERROR", "AMENDMENT_REVIEW_STAGE_INVALID", aid, "review_status",
                                     "Unknown amendment review stage."))
        if strict_iso_date(record.get("notification_date")) is None:
            findings.append(_finding("ERROR", "AMENDMENT_NOTIFICATION_DATE_INVALID", aid, "notification_date", "Notification date must be strict YYYY-MM-DD."))
        publication_value = record.get("gazette_publication_date")
        publication = strict_iso_date(publication_value) if publication_value is not None else None
        if publication_value is not None and publication is None:
            findings.append(_finding("ERROR", "AMENDMENT_PUBLICATION_DATE_INVALID", aid, "gazette_publication_date", "Publication date must be strict YYYY-MM-DD or null."))
        elif publication is None:
            findings.append(_finding("WARNING", "AMENDMENT_PUBLICATION_DATE_UNVERIFIED", aid, "gazette_publication_date", "Gazette publication date is intentionally unknown and must be verified."))
        notification = strict_iso_date(record.get("notification_date"))
        if notification and publication and publication < notification:
            findings.append(_finding("ERROR", "AMENDMENT_PUBLICATION_PRECEDES_NOTIFICATION", aid, "gazette_publication_date", "Publication date precedes notification date."))
        effective_value = record.get("effective_date")
        effective = strict_iso_date(effective_value) if effective_value is not None else None
        if effective_value is not None and effective is None:
            findings.append(_finding("ERROR", "AMENDMENT_EFFECTIVE_DATE_INVALID", aid, "effective_date", "Effective date must be strict YYYY-MM-DD or null."))
        elif effective is None:
            if record.get("effective_date_basis") != "ON_PUBLICATION_IN_OFFICIAL_GAZETTE":
                findings.append(_finding("WARNING", "AMENDMENT_EFFECTIVE_DATE_UNRESOLVED", aid, "effective_date", "Effective date is unknown and requires source/legal review."))
            elif publication is None:
                findings.append(_finding("WARNING", "AMENDMENT_EFFECTIVE_DATE_DEPENDS_ON_UNKNOWN_PUBLICATION", aid, "effective_date", "The notification commences on publication, but publication date is unknown."))
        if publication and effective and effective < publication:
            findings.append(_finding("ERROR", "AMENDMENT_EFFECTIVE_PRECEDES_PUBLICATION", aid, "effective_date", "Effective date precedes Gazette publication."))
        if not is_official_https_url(record.get("official_source")):
            findings.append(_finding("ERROR", "AMENDMENT_OFFICIAL_URL_INVALID", aid, "official_source", "Official amendment index/source must use approved HTTPS host."))
        if not record.get("direct_gazette_url"):
            findings.append(_finding("WARNING", "AMENDMENT_DIRECT_GAZETTE_URL_MISSING", aid, "direct_gazette_url",
                                     "The official amendment index and local Gazette PDF are recorded, but a direct Gazette PDF URL is not yet captured."))
        if not record.get("gazette_number"):
            findings.append(_finding("WARNING", "AMENDMENT_GAZETTE_NUMBER_MISSING", aid, "gazette_number",
                                     "Gazette serial/issue number is not recorded and must be verified."))
        page = record.get("source_page")
        if not isinstance(page, int) or isinstance(page, bool) or page < 1:
            findings.append(_finding("ERROR", "AMENDMENT_SOURCE_PAGE_INVALID", aid, "source_page", "Source page must be a positive integer."))
        if resolve_local_source_document(root, record.get("source_document")) is None:
            findings.append(_finding("ERROR", "AMENDMENT_LOCAL_SOURCE_MISSING", aid, "source_document", "Referenced local source PDF is missing or outside evidence directories."))
        if record.get("legal_verification_status") != "VERIFIED":
            findings.append(_finding("INFO", "AMENDMENT_LEGAL_REVIEW_PENDING", aid, "legal_verification_status", "Amendment remains blocked pending legal verification."))
        if effective and effective <= as_of:
            findings.append(_finding("INFO", "AMENDMENT_EFFECTIVE_DATE_REACHED_REVIEW_REQUIRED", aid, "effective_date", "The recorded date has arrived; verify transition and current status. No automatic activation occurs."))
    counts = {s: sum(f["severity"] == s for f in findings) for s in ("ERROR", "WARNING", "INFO")}
    return {"status": "NEEDS_REVIEW" if counts["ERROR"] or counts["WARNING"] else "AMENDMENT_REGISTER_AUDIT_CLEAR_NOT_APPROVAL",
            "as_of": as_of.isoformat(),
            "summary": {"amendments_audited": len(register["records"]), "error_count": counts["ERROR"],
                        "warning_count": counts["WARNING"], "informational_count": counts["INFO"]},
            "findings": findings,
            "safety_notice": "Register audit only. Unknown dates remain unknown; this does not interpret or approve law and does not activate automation."}


def build_fssai_amendment_register_audit(as_of=None):
    project_root = Path(__file__).resolve().parents[3]
    knowledge_root = project_root / "Regulatory_Knowledge"
    register_path = knowledge_root / "regulatory_amendment_register.json"
    import json
    with register_path.open("r", encoding="utf-8") as handle:
        register = json.load(handle)
    return audit_amendment_register(register, knowledge_root, as_of=as_of)
