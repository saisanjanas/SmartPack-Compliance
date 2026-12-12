"""Batch 21: strict, read-only governance for regulatory source evidence.

This service validates provenance metadata and local source-file integrity. It
never interprets legal meaning, confirms that a source is current, or approves
rules for automation. Remote URL reachability is intentionally not claimed.
"""
from __future__ import annotations

from datetime import date
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlparse
import json

OFFICIAL_HOSTS = {
    "fssai.gov.in", "www.fssai.gov.in",
    "consumeraffairs.gov.in", "www.consumeraffairs.gov.in",
    "egazette.gov.in", "www.egazette.gov.in",
    "indiacode.nic.in", "upload.indiacode.nic.in",
    "thc.nic.in", "www.thc.nic.in",
}


def strict_iso_date(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.isoformat() == value else None


def is_official_https_url(value):
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = urlparse(value.strip())
        return (parsed.scheme.lower() == "https"
                and (parsed.hostname or "").lower() in OFFICIAL_HOSTS
                and not parsed.username and not parsed.password)
    except (TypeError, ValueError):
        return False


def _finding(severity, code, record_type, record_id, field, message):
    return {"severity": severity, "code": code, "record_type": record_type,
            "record_id": record_id, "field": field, "message": message}


def resolve_local_source_document(root: Path, document: str):
    """Resolve only a basename inside known evidence directories."""
    if not isinstance(document, str) or not document.strip():
        return None
    candidate_name = Path(document).name
    if candidate_name != document or candidate_name in {".", ".."}:
        return None
    candidates = [root / candidate_name, root / "sources" / candidate_name,
                  root / "extracted_sources" / candidate_name]
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
            if resolved.is_file() and root.resolve() in resolved.parents:
                return resolved
        except OSError:
            continue
    return None


def build_local_source_manifest(knowledge_root):
    """Return SHA-256/size manifest for local source files; no source is changed."""
    root = Path(knowledge_root).resolve()
    manifest = []
    for folder in (root, root / "sources", root / "extracted_sources"):
        if not folder.exists():
            continue
        for path in sorted(folder.iterdir()):
            if not path.is_file() or path.suffix.lower() not in {".pdf", ".txt"}:
                continue
            digest = sha256(path.read_bytes()).hexdigest()
            manifest.append({"relative_path": str(path.relative_to(root)).replace("\\", "/"),
                             "size_bytes": path.stat().st_size,
                             "sha256": digest})
    return {"manifest_version": 1, "files": manifest,
            "integrity_note": "Hashes identify the files observed during this audit; they do not establish legal currency or correctness."}


def audit_regulatory_knowledge(catalogue, knowledge_root, as_of=None):
    """Strict evidence audit with deterministic findings and local-file checks."""
    as_of = as_of or date.today()
    if isinstance(as_of, str):
        as_of = strict_iso_date(as_of)
    if not isinstance(as_of, date):
        return {"audit_status": "INVALID_AUDIT_DATE", "findings": [], "summary": {}}
    if not isinstance(catalogue, dict):
        return {"audit_status": "INVALID_CATALOGUE",
                "findings": [_finding("ERROR", "CATALOGUE_NOT_OBJECT", "catalogue", None, None,
                                       "Catalogue must be a JSON object.")], "summary": {}}
    root = Path(knowledge_root).resolve()
    findings = []
    rules = catalogue.get("rules", [])
    evidence = catalogue.get("evidence_records", [])
    amendments = catalogue.get("amendments", [])
    if not isinstance(rules, list): rules = []
    if not isinstance(evidence, list): evidence = []
    if not isinstance(amendments, list): amendments = []

    seen_rule_versions = set()
    for index, rule in enumerate(rules):
        if not isinstance(rule, dict):
            findings.append(_finding("ERROR", "RULE_NOT_OBJECT", "rule", str(index), None,
                                     "Rule record must be an object.")); continue
        rid = rule.get("version_id") or rule.get("rule_id") or str(index)
        version = rule.get("version_id")
        if not rule.get("rule_id") or not version:
            findings.append(_finding("ERROR", "RULE_IDENTITY_INCOMPLETE", "rule", rid,
                                     "rule_id/version_id", "Both logical rule_id and version_id are required."))
        if version and version in seen_rule_versions:
            findings.append(_finding("ERROR", "DUPLICATE_VERSION_ID", "rule", version,
                                     "version_id", "version_id must be globally unique."))
        seen_rule_versions.add(version)
        source = rule.get("source_evidence") if isinstance(rule.get("source_evidence"), dict) else {}
        url = source.get("official_source")
        if not is_official_https_url(url):
            supporting = source.get("supporting_source")
            if is_official_https_url(supporting):
                findings.append(_finding("WARNING", "RULE_PRIMARY_SOURCE_MISSING_SUPPORTING_COPY_PRESENT", "rule", rid,
                                         "source_evidence.official_source",
                                         "A supporting official-host copy is recorded, but a direct primary authority source URL still requires confirmation."))
            else:
                findings.append(_finding("ERROR", "RULE_OFFICIAL_SOURCE_INVALID", "rule", rid,
                                         "source_evidence.official_source",
                                         "A direct HTTPS URL on an approved official host is required."))
        page = source.get("page")
        if not isinstance(page, int) or isinstance(page, bool) or page < 1:
            findings.append(_finding("ERROR", "RULE_SOURCE_PAGE_INVALID", "rule", rid,
                                     "source_evidence.page", "Source page must be a positive integer."))
        period = rule.get("effective_period") if isinstance(rule.get("effective_period"), dict) else {}
        start = strict_iso_date(period.get("effective_from"))
        end_value = period.get("effective_until")
        end = strict_iso_date(end_value) if end_value is not None else None
        if start is None:
            findings.append(_finding("ERROR", "RULE_EFFECTIVE_FROM_INVALID", "rule", rid,
                                     "effective_period.effective_from", "Effective-from must be strict YYYY-MM-DD."))
        if end_value is not None and end is None:
            findings.append(_finding("ERROR", "RULE_EFFECTIVE_UNTIL_INVALID", "rule", rid,
                                     "effective_period.effective_until", "Effective-until must be strict YYYY-MM-DD or null."))
        if start and end and end < start:
            findings.append(_finding("ERROR", "RULE_EFFECTIVE_RANGE_REVERSED", "rule", rid,
                                     "effective_period", "Effective-until precedes effective-from."))
        if rule.get("verification_status") != "VERIFIED":
            findings.append(_finding("INFO", "RULE_REVIEW_NOT_VERIFIED", "rule", rid,
                                     "verification_status", "Rule remains blocked pending legal verification."))
        if rule.get("automation_status") != "ENABLED":
            findings.append(_finding("INFO", "RULE_AUTOMATION_BLOCKED", "rule", rid,
                                     "automation_status", "Rule automation is not enabled."))

    seen_evidence = set()
    for index, record in enumerate(evidence):
        if not isinstance(record, dict):
            findings.append(_finding("ERROR", "EVIDENCE_NOT_OBJECT", "evidence", str(index), None,
                                     "Evidence record must be an object.")); continue
        eid = record.get("evidence_id")
        if not isinstance(eid, str) or not eid.strip():
            findings.append(_finding("ERROR", "EVIDENCE_ID_MISSING", "evidence", str(index),
                                     "evidence_id", "Evidence record requires a non-empty evidence_id."))
            eid = str(index)
        elif eid in seen_evidence:
            findings.append(_finding("ERROR", "DUPLICATE_EVIDENCE_ID", "evidence", eid,
                                     "evidence_id", "Evidence IDs must be unique."))
        seen_evidence.add(eid)
        source = record.get("source_evidence") if isinstance(record.get("source_evidence"), dict) else {}
        document = source.get("document")
        source_path = resolve_local_source_document(root, document)
        if source_path is None:
            findings.append(_finding("ERROR", "EVIDENCE_LOCAL_SOURCE_MISSING", "evidence", eid,
                                     "source_evidence.document",
                                     "Referenced local source document is missing or outside approved evidence directories."))
        page = source.get("page")
        if not isinstance(page, int) or isinstance(page, bool) or page < 1:
            findings.append(_finding("ERROR", "EVIDENCE_PAGE_INVALID", "evidence", eid,
                                     "source_evidence.page", "Evidence page must be a positive integer."))
        excerpt = source.get("excerpt")
        if not isinstance(excerpt, str) or not excerpt.strip():
            findings.append(_finding("ERROR", "EVIDENCE_EXCERPT_MISSING", "evidence", eid,
                                     "source_evidence.excerpt", "Evidence excerpt is required for traceability."))
        if record.get("rule_id") and record.get("rule_id") not in {r.get("rule_id") for r in rules if isinstance(r, dict)}:
            findings.append(_finding("WARNING", "EVIDENCE_RULE_REFERENCE_UNRESOLVED", "evidence", eid,
                                     "rule_id", "Evidence references a logical rule ID absent from the catalogue."))

    seen_amendments = set()
    for index, amendment in enumerate(amendments):
        if not isinstance(amendment, dict):
            findings.append(_finding("ERROR", "AMENDMENT_NOT_OBJECT", "amendment", str(index), None,
                                     "Amendment record must be an object.")); continue
        aid = amendment.get("amendment_id") or str(index)
        if aid in seen_amendments:
            findings.append(_finding("ERROR", "DUPLICATE_AMENDMENT_ID", "amendment", aid,
                                     "amendment_id", "Amendment IDs must be unique."))
        seen_amendments.add(aid)
        if not is_official_https_url(amendment.get("official_source")):
            findings.append(_finding("ERROR", "AMENDMENT_OFFICIAL_SOURCE_INVALID", "amendment", aid,
                                     "official_source", "Amendment requires an approved official HTTPS source."))
        for field in ("notification_date", "effective_date"):
            if strict_iso_date(amendment.get(field)) is None:
                findings.append(_finding("ERROR", "AMENDMENT_DATE_INVALID", "amendment", aid, field,
                                         f"{field} must be strict YYYY-MM-DD."))
        if not amendment.get("notification_number"):
            findings.append(_finding("WARNING", "AMENDMENT_NUMBER_MISSING", "amendment", aid,
                                     "notification_number", "Notification number is not recorded."))
        if not amendment.get("source_page"):
            findings.append(_finding("WARNING", "AMENDMENT_PAGE_MISSING", "amendment", aid,
                                     "source_page", "Source page is not recorded."))
        affected = amendment.get("affected_rule")
        if affected and affected not in {r.get("rule_id") for r in rules if isinstance(r, dict)}:
            findings.append(_finding("ERROR", "AMENDMENT_AFFECTED_RULE_UNKNOWN", "amendment", aid,
                                     "affected_rule", "Amendment points to an unknown rule_id."))

    counts = {s: sum(f["severity"] == s for f in findings) for s in ("ERROR", "WARNING", "INFO")}
    return {"audit_status": "NEEDS_REVIEW" if counts["ERROR"] or counts["WARNING"] else "AUDIT_CLEAR_NOT_LEGAL_APPROVAL",
            "as_of": as_of.isoformat(), "catalogue_version": catalogue.get("catalogue_version"),
            "summary": {"rule_versions_audited": len(rules), "evidence_records_audited": len(evidence),
                        "amendments_audited": len(amendments), "error_count": counts["ERROR"],
                        "warning_count": counts["WARNING"], "informational_count": counts["INFO"]},
            "findings": findings,
            "safety_notice": "Provenance and local-file audit only. It cannot confirm legal meaning, current law, applicability, or authorize rule activation."}


def build_regulatory_knowledge_audit(as_of=None):
    service_dir = Path(__file__).resolve().parents[3]
    knowledge_root = service_dir / "Regulatory_Knowledge"
    catalogue_path = knowledge_root / "regulatory_rule_catalogue.json"
    with catalogue_path.open("r", encoding="utf-8") as handle:
        catalogue = json.load(handle)
    return audit_regulatory_knowledge(catalogue, knowledge_root, as_of=as_of)
