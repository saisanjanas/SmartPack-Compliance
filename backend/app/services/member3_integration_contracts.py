"""Contract-first boundary helpers for SmartPack Member 3.

These helpers do not call APIs or persist data. They normalize Member 2 OCR
payloads and shape Member 3 results for the existing inspection tables and
Member 1 UI once teammates confirm their concrete schemas/routes.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime
from typing import Any, Dict, Iterable, List, Mapping, Optional

FINDING_STATUSES = {"pass", "fail", "warning", "needs_review"}
OVERALL_STATUSES = {"compliant", "non_compliant", "needs_review"}


def _clean_text(value: Any, limit: int = 2000) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, (dict, list, tuple, set)):
        return None
    text = str(value).strip()
    return text[:limit] if text else None


def normalize_ocr_payload(payload: Mapping[str, Any]) -> Dict[str, Any]:
    """Return a conservative product-data view from common OCR envelope shapes.

    Supported envelopes: {"extracted_data": {...}}, {"data": {...}}, or a
    direct mapping. Unknown fields are retained under source_metadata, not
    silently promoted into legally meaningful product fields.
    """
    if not isinstance(payload, Mapping):
        raise TypeError("OCR payload must be a mapping")
    candidate = payload.get("extracted_data")
    if not isinstance(candidate, Mapping):
        candidate = payload.get("data")
    if not isinstance(candidate, Mapping):
        candidate = payload

    known = {
        "product_name", "brand_name", "manufacturer", "packer", "marketer",
        "batch_number", "lot_number", "manufacture_date", "packing_date",
        "expiry_date", "best_before", "mrp", "net_quantity", "ingredients",
        "nutrition_information", "allergens", "fssai_license_number",
        "country_of_origin", "product_category", "is_imported",
        "listing_type", "confidence", "field_confidence", "raw_text",
    }
    normalized: Dict[str, Any] = {}
    for key in known:
        if key in candidate:
            value = candidate[key]
            # Preserve structured ingredient/nutrition values; copy to avoid mutation.
            normalized[key] = deepcopy(value)
    normalized["source_metadata"] = {
        "inspection_id": _clean_text(payload.get("inspection_id"), 128),
        "ocr_status": _clean_text(payload.get("status") or payload.get("ocr_status"), 64),
        "unknown_fields": sorted(str(k) for k in candidate.keys() if k not in known),
    }
    return normalized


def derive_overall_status(findings: Iterable[Mapping[str, Any]]) -> str:
    """Aggregate deterministic finding statuses; uncertainty outranks compliance."""
    statuses = []
    for finding in findings:
        status = str(finding.get("result", finding.get("status", "needs_review"))).lower()
        if status not in FINDING_STATUSES:
            status = "needs_review"
        statuses.append(status)
    if not statuses or "needs_review" in statuses:
        return "needs_review"
    if "fail" in statuses:
        return "non_compliant"
    if "warning" in statuses:
        return "needs_review"
    return "compliant"


def serialize_inspection_result(
    *, inspection_id: str, findings: Iterable[Mapping[str, Any]],
    product_id: Optional[str] = None, explanation: Optional[str] = None,
) -> Dict[str, Any]:
    """Shape records against the brief's inspection_results logical fields.

    Field names are a handover contract, not a claim that the live DB schema
    has been inspected or that these records have been inserted.
    """
    if not _clean_text(inspection_id, 128):
        raise ValueError("inspection_id is required")
    rows: List[Dict[str, Any]] = []
    for item in findings:
        if not isinstance(item, Mapping):
            raise TypeError("each finding must be a mapping")
        result = str(item.get("result", item.get("status", "needs_review"))).lower()
        if result not in FINDING_STATUSES:
            result = "needs_review"
        confidence = item.get("confidence")
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            confidence = None
        rows.append({
            "inspection_id": inspection_id,
            "legal_rule_id": _clean_text(item.get("legal_rule_id") or item.get("rule_id"), 128),
            "field": _clean_text(item.get("field"), 128),
            "extracted_value": deepcopy(item.get("extracted_value", item.get("value"))),
            "expected_value": deepcopy(item.get("expected_value", item.get("expected"))),
            "result": result,
            "explanation": _clean_text(item.get("explanation"), 4000),
            "evidence": deepcopy(item.get("evidence")),
            "confidence": confidence,
        })
    status = derive_overall_status(rows)
    return {
        "inspection_id": inspection_id,
        "product_id": _clean_text(product_id, 128),
        "status": status,
        "summary": _clean_text(explanation, 4000),
        "findings": rows,
        "finding_count": len(rows),
        "integration_state": "prepared_not_persisted",
    }


def serialize_frontend_response(result: Mapping[str, Any]) -> Dict[str, Any]:
    """Create a stable, UI-friendly response without changing legal outcomes."""
    if not isinstance(result, Mapping):
        raise TypeError("result must be a mapping")
    status = str(result.get("status", "needs_review")).lower()
    if status not in OVERALL_STATUSES:
        status = "needs_review"
    findings = result.get("findings")
    if not isinstance(findings, list):
        findings = []
    safe_findings = []
    for row in findings:
        if not isinstance(row, Mapping):
            continue
        finding_status = str(row.get("result", "needs_review")).lower()
        if finding_status not in FINDING_STATUSES:
            finding_status = "needs_review"
        safe_findings.append({
            "field": _clean_text(row.get("field"), 128),
            "status": finding_status,
            "extracted_value": deepcopy(row.get("extracted_value")),
            "expected_value": deepcopy(row.get("expected_value")),
            "explanation": _clean_text(row.get("explanation"), 4000),
            "legal_rule_id": _clean_text(row.get("legal_rule_id"), 128),
            "evidence": deepcopy(row.get("evidence")),
            "confidence": row.get("confidence") if isinstance(row.get("confidence"), (int, float)) and not isinstance(row.get("confidence"), bool) and 0 <= row.get("confidence") <= 1 else None,
        })
    return {
        "inspection_id": _clean_text(result.get("inspection_id"), 128),
        "product_id": _clean_text(result.get("product_id"), 128),
        "status": status,
        "summary": _clean_text(result.get("summary"), 4000),
        "findings": safe_findings,
        "finding_count": len(safe_findings),
    }
