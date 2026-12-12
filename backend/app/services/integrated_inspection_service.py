"""Unified inspection + OCR + Member 3 deterministic compliance bridge.

Coordinates Member 2 OCR/extraction outputs, Member 3's deterministic
compliance pipeline and Gemini explanation service, and persistence into
the existing `inspections` and `inspection_results` tables without
creating duplicate tables or overwriting saved product data.
"""
from __future__ import annotations

import json
from typing import Any, Optional
from uuid import UUID

from app.services.compliance_engine import (
    assess_field_completeness,
    check_compliance,
)
from app.services.gemini_explainer import explain_compliance_report
from app.services.member3_pipeline import run_member3_pipeline


_DB_RESULT_STATUSES = {"pass", "fail", "warning", "not_found", "needs_review"}


def _safe_uuid_str(value: Any) -> Optional[str]:
    if not value:
        return None
    try:
        return str(UUID(str(value)))
    except (ValueError, TypeError):
        return None


def _safe_str(value: Any, limit: int = 2000) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, (dict, list, tuple)):
        try:
            text = json.dumps(value, ensure_ascii=False, default=str)
        except Exception:
            text = str(value)
    else:
        text = str(value)
    text = text.strip()
    return text[:limit] if text else None


def _normalize_confidence(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if num > 1.0 and num <= 100.0:
        num = num / 100.0
    if 0.0 <= num <= 1.0:
        return round(num, 2)
    return None


def build_ocr_confidence_map(extracted_data: Optional[dict[str, Any]]) -> dict[str, float]:
    """Map Member 2 extracted_data field confidences to Member 3 field keys."""
    if not isinstance(extracted_data, dict):
        return {}

    mapping = {
        "generic_product_name": "product_name",
        "product_name": "product_name",
        "mrp": "mrp",
        "net_weight": "net_quantity",
        "net_quantity": "net_quantity",
        "manufacturer_or_marketer": "manufacturer_details",
        "consumer_care_details": "consumer_care",
        "manufacturing_date": "date_marking",
        "packing_date": "date_marking",
        "expiry_or_use_by_date": "date_marking",
    }

    confidences: dict[str, float] = {}
    for src_key, target_key in mapping.items():
        entry = extracted_data.get(src_key)
        if not isinstance(entry, dict):
            continue
        conf = _normalize_confidence(entry.get("confidence"))
        if conf is not None and target_key not in confidences:
            confidences[target_key] = conf
    return confidences


def _map_result_status(raw_status: Any, field_status: Any = None) -> str:
    status = str(raw_status or "").strip().lower()
    if status in _DB_RESULT_STATUSES:
        return status
    if status in {"passed", "compliant"}:
        return "pass"
    if status in {"failed", "non_compliant"}:
        return "fail"
    if status in {"missing"} or str(field_status or "").lower() == "not_detected":
        return "not_found"
    return "needs_review"


def _format_legal_ref(ref: Any) -> Optional[str]:
    if not ref:
        return None
    if isinstance(ref, str):
        return ref
    if isinstance(ref, dict):
        parts = [
            ref.get("act_or_regulation") or ref.get("framework"),
            ref.get("rule_number"),
            ref.get("sub_clause"),
        ]
        joined = " • ".join(str(p) for p in parts if p)
        return joined or json.dumps(ref, ensure_ascii=False, default=str)
    return str(ref)


def run_integrated_compliance(
    *,
    raw_ocr_text: Optional[str],
    ocr_extracted_data: Optional[dict[str, Any]] = None,
    product_data: Optional[dict[str, Any]] = None,
    include_ai_explanations: bool = True,
) -> dict[str, Any]:
    """Run Member 3 compliance pipeline over OCR output (or saved product fallback).

    Never overwrites saved product values with OCR guesses.
    The deterministic rule engine remains the sole authority for compliance_status.
    """
    confidence_map = build_ocr_confidence_map(ocr_extracted_data)

    if isinstance(raw_ocr_text, str) and raw_ocr_text.strip():
        pipeline_result = run_member3_pipeline(
            ocr_text=raw_ocr_text,
            ocr_confidence_by_field=confidence_map,
            include_ai_explanations=include_ai_explanations,
        )
        return pipeline_result

    # Fallback when no OCR text exists yet (e.g., manual run-compliance on saved product)
    safe_product = dict(product_data) if isinstance(product_data, dict) else {}
    preliminary = assess_field_completeness(safe_product)
    compliance = check_compliance(safe_product)

    if include_ai_explanations and compliance.get("results"):
        try:
            explained = explain_compliance_report(compliance)
            if isinstance(explained, dict):
                explained["compliance_status"] = compliance.get("compliance_status", "needs_review")
                explained["results"] = compliance.get("results", [])
                explained["decision_source"] = "rule_engine"
                compliance = explained
        except Exception:
            pass

    status = compliance.get("compliance_status", "needs_review")
    if status not in {"compliant", "non_compliant", "needs_review"}:
        status = "needs_review"

    return {
        "pipeline_status": status,
        "review_required": True,
        "decision_source": "rule_engine",
        "stage_errors": [],
        "extraction": {
            "extracted_fields": {},
            "ocr_confidence": confidence_map,
            "field_metadata": {},
            "confidence_issues": [],
            "review_required": True,
            "message": "No OCR text was supplied; evaluated saved product metadata only.",
        },
        "preliminary_assessment": preliminary,
        "compliance_report": compliance,
        "admin_view": None,
    }


def build_db_inspection_results(
    inspection_id: str,
    pipeline_result: dict[str, Any],
) -> list[dict[str, Any]]:
    """Convert Member 3 findings (or preliminary completeness checks) into
    rows compatible with public.inspection_results."""
    report = pipeline_result.get("compliance_report") or {}
    findings = report.get("results") or []
    ai_expl = (report.get("ai_explanations") or {}).get("findings") or []

    rows: list[dict[str, Any]] = []

    for idx, item in enumerate(findings):
        if not isinstance(item, dict):
            continue
        ai_note = None
        if idx < len(ai_expl) and isinstance(ai_expl[idx], dict):
            if ai_expl[idx].get("explanation_source") == "gemini":
                ai_note = ai_expl[idx].get("explanation")

        explanation = _safe_str(item.get("explanation"), 3000) or "Manual review required."
        if ai_note:
            explanation = f"{explanation}\n[AI Explanation] {ai_note}"[:3500]

        legal_ref = _format_legal_ref(item.get("legal_reference"))
        evidence_parts = ["[Rule Engine]"]
        if item.get("rule_id"):
            evidence_parts.append(f"Rule: {item['rule_id']}")
        if legal_ref:
            evidence_parts.append(f"Ref: {legal_ref}")
        if item.get("evidence"):
            evidence_parts.append(f"Evidence: {_safe_str(item['evidence'], 1000)}")

        rows.append({
            "inspection_id": str(inspection_id),
            "legal_rule_id": _safe_uuid_str(item.get("legal_rule_id")),
            "field_checked": (_safe_str(item.get("field_checked") or item.get("field"), 255) or "compliance_check"),
            "extracted_value": _safe_str(item.get("extracted_value"), 1500),
            "expected_value": _safe_str(item.get("expected_requirement") or item.get("expected_value"), 1500),
            "result": _map_result_status(item.get("result")),
            "explanation": explanation,
            "evidence": " | ".join(evidence_parts)[:2000],
            "confidence": _normalize_confidence(item.get("confidence")),
        })

    # When NO_USABLE_RULES occurs (e.g. catalogue rules pending legal verification),
    # record preliminary field-completeness observations as needs_review / not_found
    # so inspection_results accurately reflects what OCR found without claiming compliance.
    if not rows:
        prelim = pipeline_result.get("preliminary_assessment") or {}
        for item in prelim.get("results") or []:
            if not isinstance(item, dict):
                continue
            field_status = item.get("field_status")
            db_status = "not_found" if field_status == "not_detected" else "needs_review"
            evidence_parts = [
                "[Preliminary Check - Legal Rules Pending Verification]",
                f"Rule: {item.get('rule_id') or 'PRELIM'}",
                f"Verification: {item.get('legal_verification_status', 'PENDING_VERIFICATION')}",
            ]
            rows.append({
                "inspection_id": str(inspection_id),
                "legal_rule_id": None,
                "field_checked": (_safe_str(item.get("field_checked"), 255) or "field_check"),
                "extracted_value": _safe_str(item.get("extracted_value"), 1500),
                "expected_value": _safe_str(item.get("requirement"), 1500),
                "result": db_status,
                "explanation": _safe_str(item.get("explanation"), 3000),
                "evidence": " | ".join(evidence_parts)[:2000],
                "confidence": None,
            })

    return rows


def persist_compliance_findings(
    supabase_client: Any,
    inspection_id: str,
    pipeline_result: dict[str, Any],
) -> list[dict[str, Any]]:
    """Persist automated findings to `inspection_results` without erasing manual entries."""
    rows = build_db_inspection_results(inspection_id, pipeline_result)
    if not rows:
        return []

    # Remove prior automated rows from earlier runs on the same inspection
    try:
        existing = (
            supabase_client.table("inspection_results")
            .select("id, evidence")
            .eq("inspection_id", str(inspection_id))
            .execute()
        )
        auto_ids = [
            r["id"]
            for r in (existing.data or [])
            if isinstance(r.get("evidence"), str)
            and (
                r["evidence"].startswith("[Rule Engine]")
                or r["evidence"].startswith("[Preliminary Check")
            )
        ]
        if auto_ids:
            supabase_client.table("inspection_results").delete().in_("id", auto_ids).execute()
    except Exception as exc:
        print("CLEANUP PRIOR AUTO RESULTS NOTICE:", repr(exc))

    inserted = (
        supabase_client.table("inspection_results")
        .insert(rows)
        .execute()
    )
    return inserted.data or rows


def build_unified_inspection_response(
    inspection: dict[str, Any],
    *,
    product: Optional[dict[str, Any]] = None,
    results: Optional[list[dict[str, Any]]] = None,
    pipeline_result: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Build a unified inspection response preserving DB columns and exposing
    normalized fields for Member 1 frontend and Member 3 compliance views."""
    unified = dict(inspection)
    inspection_id = str(inspection.get("id", ""))
    extracted = inspection.get("extracted_data")
    if not isinstance(extracted, dict):
        extracted = {}

    compliance_report = (
        pipeline_result.get("compliance_report")
        if isinstance(pipeline_result, dict)
        else extracted.get("compliance_report")
    )
    if not isinstance(compliance_report, dict):
        compliance_report = {}

    ai_explanations = compliance_report.get("ai_explanations")
    ai_summary = None
    ai_status = "unavailable"
    if isinstance(ai_explanations, dict):
        ai_summary = ai_explanations.get("summary")
        ai_status = ai_explanations.get("summary_source", "fallback")
    elif compliance_report.get("message"):
        ai_summary = compliance_report.get("message")

    warnings: list[str] = []
    if extracted.get("review_required", True):
        warnings.append("OCR and automated checks require manual officer verification.")
    if compliance_report.get("evaluation_state") == "NO_USABLE_RULES":
        warnings.append(
            "No legally verified, automation-enabled rules are active; preliminary checks shown for review."
        )
    if extracted.get("error"):
        warnings.append(str(extracted.get("error")))

    unified["product"] = product
    unified["results"] = results if results is not None else []
    unified["compliance_report"] = compliance_report or None
    unified["ai_summary"] = ai_summary
    unified["ai_explanation_status"] = ai_status
    unified["ocr_warnings"] = warnings
    unified["report_url"] = f"/api/v1/inspections/{inspection_id}/report" if inspection_id else None
    return unified
