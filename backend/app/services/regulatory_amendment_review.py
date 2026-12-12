"""
Regulatory amendment review gate.

This module tracks review readiness only. It does not interpret legal text,
activate rules, or authorize compliance automation.
"""
from datetime import date, datetime
from .regulatory_knowledge_governance import is_official_https_url


_STAGE_RANK = {
    "SOURCE_IDENTIFIED": 0,
    "SOURCE_REVIEWED": 1,
    "LEGAL_VERIFIED": 2,
    "AUTOMATION_VALIDATED": 3,
    "ENABLED": 4,
}


def _strict_date(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    if parsed.isoformat() != value:
        return None
    return parsed


def assess_amendment_review(record, on_date):
    """
    Validate amendment review metadata and classify its time status.

    Required review booleans are explicit booleans. Higher review stages are
    gated by prerequisite evidence. Even ENABLED is reported as a requested
    stage only; this helper never enables catalogue automation.
    """
    if not isinstance(record, dict):
        return {"status": "needs_review", "reason": "Amendment record must be an object.",
                "automation_authorized": False}

    if isinstance(on_date, datetime) or not isinstance(on_date, date):
        return {"status": "needs_review", "reason": "Evaluation date must be a date.",
                "automation_authorized": False}

    required_text = (
        "amendment_id", "gazette_number", "source_url", "clause_reference"
    )
    for key in required_text:
        value = record.get(key)
        if not isinstance(value, str) or not value.strip():
            return {"status": "needs_review", "reason": f"Missing or invalid {key}.",
                    "automation_authorized": False}
    if not is_official_https_url(record.get("source_url")):
        return {"status": "needs_review", "reason": "source_url must use HTTPS on an approved official authority host.",
                "automation_authorized": False}

    notification_date = _strict_date(record.get("notification_date"))
    publication_date = _strict_date(record.get("gazette_publication_date"))
    effective_date = _strict_date(record.get("effective_date"))
    if not notification_date or not publication_date or not effective_date:
        return {"status": "needs_review", "reason": "Dates must use strict YYYY-MM-DD format.",
                "automation_authorized": False}
    if publication_date < notification_date:
        return {"status": "needs_review",
                "reason": "Gazette publication date cannot precede notification date.",
                "automation_authorized": False}
    if effective_date < publication_date:
        return {"status": "needs_review",
                "reason": "Effective date cannot precede Gazette publication date.",
                "automation_authorized": False}

    stage = record.get("review_stage")
    if stage not in _STAGE_RANK:
        return {"status": "needs_review", "reason": "Unknown review stage.",
                "automation_authorized": False}

    prerequisites = {
        "SOURCE_IDENTIFIED": (),
        "SOURCE_REVIEWED": ("source_reviewed",),
        "LEGAL_VERIFIED": ("source_reviewed", "applicability_reviewed",
                           "effective_date_verified"),
        "AUTOMATION_VALIDATED": ("source_reviewed", "applicability_reviewed",
                                 "effective_date_verified", "automation_tested"),
        "ENABLED": ("source_reviewed", "applicability_reviewed",
                    "effective_date_verified", "automation_tested",
                    "authorized_by_governance"),
    }
    for field in ("source_reviewed", "applicability_reviewed",
                  "effective_date_verified", "automation_tested",
                  "authorized_by_governance"):
        if not isinstance(record.get(field), bool):
            return {"status": "needs_review",
                    "reason": f"{field} must be an explicit boolean.",
                    "automation_authorized": False}
    for field in prerequisites[stage]:
        if record[field] is not True:
            return {"status": "needs_review",
                    "reason": f"{stage} requires {field}=true.",
                    "automation_authorized": False}

    if stage in {"LEGAL_VERIFIED", "AUTOMATION_VALIDATED", "ENABLED"}:
        if not record.get("applicability_reviewed") or not record.get("effective_date_verified"):
            return {"status": "needs_review",
                    "reason": "Legal verification requires applicability and effective-date review.",
                    "automation_authorized": False}
    if stage in {"AUTOMATION_VALIDATED", "ENABLED"} and not record.get("automation_tested"):
        return {"status": "needs_review", "reason": "Automation validation evidence is missing.",
                "automation_authorized": False}
    if stage == "ENABLED" and not record.get("authorized_by_governance"):
        return {"status": "needs_review", "reason": "Governance authorization is missing.",
                "automation_authorized": False}

    timing = "scheduled" if on_date < effective_date else "effective_date_reached"
    return {
        "status": "review_record_valid",
        "timing": timing,
        "review_stage": stage,
        "legal_verification_complete": stage in {"LEGAL_VERIFIED", "AUTOMATION_VALIDATED", "ENABLED"},
        "automation_authorized": False,
        "note": "Timing and review metadata do not themselves activate a regulatory rule.",
    }
