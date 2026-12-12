"""Read-only provenance and chronology audit for the regulatory catalogue.

This module checks documentation completeness and source-link provenance only.
It does not interpret law, approve applicability, verify legal correctness, or
change rule/automation status.
"""
from __future__ import annotations

from datetime import date
from urllib.parse import urlparse
from pathlib import Path
import json

BASE_DIR = Path(__file__).resolve().parents[3]
CATALOGUE_FILE = BASE_DIR / "Regulatory_Knowledge" / "regulatory_rule_catalogue.json"
OFFICIAL_HOSTS = {
    "fssai.gov.in", "www.fssai.gov.in",
    "consumeraffairs.gov.in", "www.consumeraffairs.gov.in",
    "egazette.gov.in", "www.egazette.gov.in",
    "indiacode.nic.in", "upload.indiacode.nic.in",
    "thc.nic.in", "www.thc.nic.in",
}


def _valid_iso_date(value):
    if not value:
        return False
    try:
        date.fromisoformat(str(value)[:10])
        return True
    except (TypeError, ValueError):
        return False


def _official_https_url(value):
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = urlparse(value.strip())
        host = (parsed.hostname or "").lower()
        return parsed.scheme == "https" and host in OFFICIAL_HOSTS
    except Exception:
        return False


def _finding(severity, code, record_type, record_id, field, message):
    return {
        "severity": severity,
        "code": code,
        "record_type": record_type,
        "record_id": record_id,
        "field": field,
        "message": message,
    }


def audit_catalogue(catalogue, as_of=None):
    """Return a deterministic audit; never mutate the supplied catalogue."""
    as_of = as_of or date.today()
    if isinstance(as_of, str):
        as_of = date.fromisoformat(as_of)
    if not isinstance(catalogue, dict):
        return {"audit_status": "INVALID_CATALOGUE", "findings": [
            _finding("ERROR", "CATALOGUE_NOT_OBJECT", "catalogue", None, None,
                     "Catalogue must be a JSON object.")], "summary": {}}

    findings = []
    rules = catalogue.get("rules", [])
    amendments = catalogue.get("amendments", [])
    evidence = catalogue.get("evidence_records", [])

    if not isinstance(rules, list):
        findings.append(_finding("ERROR", "RULES_NOT_LIST", "catalogue", None, "rules", "rules must be a list."))
        rules = []
    if not isinstance(amendments, list):
        findings.append(_finding("ERROR", "AMENDMENTS_NOT_LIST", "catalogue", None, "amendments", "amendments must be a list."))
        amendments = []
    if not isinstance(evidence, list):
        findings.append(_finding("ERROR", "EVIDENCE_NOT_LIST", "catalogue", None, "evidence_records", "evidence_records must be a list."))
        evidence = []

    for index, rule in enumerate(rules):
        if not isinstance(rule, dict):
            findings.append(_finding("ERROR", "RULE_NOT_OBJECT", "rule", str(index), None, "Rule must be an object."))
            continue
        rid = rule.get("version_id") or rule.get("rule_id") or str(index)
        source = rule.get("source_evidence") or {}
        if not isinstance(source, dict):
            source = {}
        url = source.get("official_source")
        if not url:
            findings.append(_finding("WARNING", "RULE_OFFICIAL_URL_MISSING", "rule", rid, "source_evidence.official_source", "No direct official_source URL is recorded."))
        elif not _official_https_url(url):
            findings.append(_finding("ERROR", "RULE_SOURCE_NOT_ALLOWLISTED_HTTPS", "rule", rid, "source_evidence.official_source", "Source must use HTTPS and an approved official host."))
        if not source.get("page"):
            findings.append(_finding("WARNING", "RULE_SOURCE_PAGE_MISSING", "rule", rid, "source_evidence.page", "Source page is not recorded."))
        period = rule.get("effective_period") or {}
        if not isinstance(period, dict) or not _valid_iso_date(period.get("effective_from")):
            findings.append(_finding("ERROR", "RULE_EFFECTIVE_DATE_INVALID", "rule", rid, "effective_period.effective_from", "A valid ISO effective_from date is required."))
        elif period.get("legal_status") == "SCHEDULED" and date.fromisoformat(period["effective_from"]) <= as_of:
            findings.append(_finding("WARNING", "SCHEDULED_DATE_REACHED_OR_PASSED", "rule", rid, "effective_period", "Scheduled date has arrived/passed; legal status requires review, not automatic activation."))
        if period.get("effective_until") and not _valid_iso_date(period.get("effective_until")):
            findings.append(_finding("ERROR", "RULE_EFFECTIVE_UNTIL_INVALID", "rule", rid, "effective_period.effective_until", "effective_until must be a valid ISO date."))
        elif _valid_iso_date(period.get("effective_from")) and _valid_iso_date(period.get("effective_until")):
            if date.fromisoformat(period["effective_until"]) < date.fromisoformat(period["effective_from"]):
                findings.append(_finding("ERROR", "RULE_EFFECTIVE_PERIOD_REVERSED", "rule", rid, "effective_period", "effective_until precedes effective_from."))
        if source.get("notification_date") and not _valid_iso_date(source.get("notification_date")):
            findings.append(_finding("ERROR", "RULE_NOTIFICATION_DATE_INVALID", "rule", rid, "source_evidence.notification_date", "notification_date must be ISO YYYY-MM-DD."))
        if rule.get("verification_status") != "VERIFIED":
            # This is informational: pending status is expected and never auto-corrected.
            findings.append(_finding("INFO", "RULE_LEGAL_REVIEW_PENDING", "rule", rid, "verification_status", "Rule remains blocked pending legal verification."))
        if rule.get("automation_status") != "ENABLED":
            findings.append(_finding("INFO", "RULE_AUTOMATION_NOT_ENABLED", "rule", rid, "automation_status", "Rule automation remains disabled or pending support."))

    for index, amendment in enumerate(amendments):
        if not isinstance(amendment, dict):
            findings.append(_finding("ERROR", "AMENDMENT_NOT_OBJECT", "amendment", str(index), None, "Amendment must be an object."))
            continue
        aid = amendment.get("amendment_id") or str(index)
        if not amendment.get("notification_number"):
            findings.append(_finding("WARNING", "AMENDMENT_NUMBER_MISSING", "amendment", aid, "notification_number", "Gazette notification number is missing."))
        for field in ("notification_date", "effective_date"):
            if not _valid_iso_date(amendment.get(field)):
                findings.append(_finding("ERROR", "AMENDMENT_DATE_INVALID", "amendment", aid, field, f"{field} must be a valid ISO YYYY-MM-DD date."))
        if not _official_https_url(amendment.get("official_source")):
            findings.append(_finding("ERROR", "AMENDMENT_SOURCE_NOT_ALLOWLISTED_HTTPS", "amendment", aid, "official_source", "Amendment source must use HTTPS and an approved official host."))
        if not amendment.get("source_page"):
            findings.append(_finding("WARNING", "AMENDMENT_SOURCE_PAGE_MISSING", "amendment", aid, "source_page", "Amendment source page is missing."))
        if _valid_iso_date(amendment.get("notification_date")) and _valid_iso_date(amendment.get("effective_date")):
            if date.fromisoformat(amendment["effective_date"]) < date.fromisoformat(amendment["notification_date"]):
                findings.append(_finding("WARNING", "AMENDMENT_EFFECTIVE_BEFORE_NOTIFICATION", "amendment", aid, "effective_date", "Effective date precedes notification date; confirm source transcription."))

    severity_counts = {s: sum(1 for f in findings if f["severity"] == s) for s in ("ERROR", "WARNING", "INFO")}
    errors = severity_counts["ERROR"]
    return {
        "audit_status": "NEEDS_REVIEW" if errors or severity_counts["WARNING"] else "AUDIT_CLEAR_NOT_LEGAL_APPROVAL",
        "as_of": as_of.isoformat(),
        "catalogue_version": catalogue.get("catalogue_version"),
        "summary": {
            "rule_versions_audited": len(rules),
            "amendments_audited": len(amendments),
            "evidence_records_present": len(evidence),
            "error_count": errors,
            "warning_count": severity_counts["WARNING"],
            "informational_count": severity_counts["INFO"],
        },
        "findings": findings,
        "safety_notice": "Source/provenance audit only. It does not verify legal meaning, applicability, exemptions, or authorize rule activation.",
    }


def build_regulatory_source_audit(as_of=None):
    with CATALOGUE_FILE.open("r", encoding="utf-8") as handle:
        catalogue = json.load(handle)
    return audit_catalogue(catalogue, as_of=as_of)


def build_full_regulatory_knowledge_audit(as_of=None):
    """Batch 21 strict audit of rule, evidence, amendment provenance and local files."""
    from .regulatory_knowledge_governance import build_regulatory_knowledge_audit
    return build_regulatory_knowledge_audit(as_of=as_of)


def build_regulatory_source_manifest():
    """Return SHA-256 identities for the local source files currently present."""
    from .regulatory_knowledge_governance import build_local_source_manifest
    return build_local_source_manifest(BASE_DIR / "Regulatory_Knowledge")
