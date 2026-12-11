"""End-to-end Member 3 orchestration with fail-safe legal decision boundaries.

This module coordinates existing Member 3 services only. It does not own OCR
infrastructure, persistence, API routes, authentication, or notification delivery.
"""

from app.services.field_extractor import extract_product_fields
from app.services.compliance_engine import (
    assess_field_completeness,
    check_compliance,
)
from app.services.gemini_explainer import explain_compliance_report
from app.services.admin_compliance_projection import build_admin_compliance_view


def _error(stage, message):
    return {
        "stage": stage,
        "error": str(message)[:500],
        "review_required": True,
    }


def run_member3_pipeline(
    ocr_text,
    ocr_confidence_by_field=None,
    include_ai_explanations=True,
):
    """Run extraction -> preliminary checks -> deterministic rules -> AI -> admin view.

    The deterministic rule engine is the sole source of the legal decision.
    OCR and AI outputs are explanatory/supporting only. Any stage failure
    returns a review-required result rather than a positive compliance result.
    """
    if not isinstance(ocr_text, str) or not ocr_text.strip():
        return {
            "pipeline_status": "needs_review",
            "review_required": True,
            "decision_source": "rule_engine",
            "stage_errors": [_error("input", "OCR text is empty or invalid.")],
            "extraction": {
                "extracted_fields": {},
                "ocr_confidence": {},
                "field_metadata": {},
                "confidence_issues": [],
                "review_required": True,
                "message": "OCR text is empty or unavailable.",
            },
            "preliminary_assessment": None,
            "compliance_report": {
                "compliance_status": "needs_review",
                "evaluation_state": "INVALID_INPUT",
                "review_required": True,
                "total_rules_checked": 0,
                "total_findings": 0,
                "results": [],
                "message": "No legal compliance check was performed.",
            },
            "admin_view": build_admin_compliance_view({
                "compliance_status": "needs_review",
                "evaluation_state": "INVALID_INPUT",
                "review_required": True,
                "message": "No legal compliance check was performed.",
                "results": [],
            }),
        }

    errors = []
    try:
        extraction = extract_product_fields(
            ocr_text,
            ocr_confidence_by_field=ocr_confidence_by_field,
        )
    except Exception as exc:  # fail closed at the orchestration boundary
        errors.append(_error("extraction", exc))
        extraction = {
            "extracted_fields": {},
            "ocr_confidence": {},
            "field_metadata": {},
            "confidence_issues": [],
            "review_required": True,
            "message": "Field extraction failed; manual review required.",
        }

    product_data = extraction.get("extracted_fields", {})
    if not isinstance(product_data, dict):
        errors.append(_error("extraction_contract", "extracted_fields must be an object."))
        product_data = {}

    # Confidence is passed separately because rule evaluators may consume
    # confidence_field paths under product_data.
    product_data = dict(product_data)
    product_data["ocr_confidence"] = extraction.get("ocr_confidence", {})

    try:
        preliminary = assess_field_completeness(product_data)
    except Exception as exc:
        errors.append(_error("preliminary_assessment", exc))
        preliminary = {
            "assessment_status": "needs_review",
            "total_research_rules": 0,
            "fields_detected": 0,
            "fields_not_detected": 0,
            "message": "Preliminary assessment failed; manual review required.",
            "results": [],
        }

    try:
        compliance = check_compliance(product_data)
        if not isinstance(compliance, dict):
            raise TypeError("Compliance engine returned a non-object result.")
    except Exception as exc:
        errors.append(_error("compliance_engine", exc))
        compliance = {
            "compliance_status": "needs_review",
            "evaluation_state": "ENGINE_ERROR",
            "review_required": True,
            "total_rules_checked": 0,
            "total_findings": 0,
            "results": [],
            "message": "The deterministic compliance engine failed. No positive decision was made.",
        }

    # Force review if OCR supplied no extracted fields: an empty extraction
    # cannot be interpreted as a compliant label.
    if not product_data or not product_data.keys() - {"ocr_confidence"}:
        compliance = dict(compliance)
        compliance["compliance_status"] = "needs_review"
        compliance["review_required"] = True
        compliance["evaluation_state"] = compliance.get("evaluation_state", "NO_EXTRACTED_FIELDS")
        compliance["message"] = "No label fields were extracted. Manual review is required."

    # Gemini receives the already-computed report. It cannot set the status.
    if include_ai_explanations and compliance.get("results"):
        try:
            explained = explain_compliance_report(compliance)
            if isinstance(explained, dict):
                # Preserve authoritative fields even if an explanation adapter
                # is replaced or misconfigured in a future integration.
                explained["compliance_status"] = compliance.get("compliance_status", "needs_review")
                explained["results"] = compliance.get("results", [])
                explained["decision_source"] = "rule_engine"
                compliance = explained
            else:
                errors.append(_error("ai_explanation", "Explanation service returned an invalid result."))
        except Exception as exc:
            errors.append(_error("ai_explanation", exc))

    admin_view = build_admin_compliance_view(compliance)
    final_status = compliance.get("compliance_status", "needs_review")
    if final_status not in {"compliant", "non_compliant", "needs_review"}:
        final_status = "needs_review"
        compliance["compliance_status"] = final_status
        compliance["review_required"] = True
        admin_view = build_admin_compliance_view(compliance)

    # Any orchestration-stage error is visible and forces review. It never
    # converts a failed/unknown stage into a compliant outcome.
    if errors:
        final_status = "needs_review"
        compliance["compliance_status"] = final_status
        compliance["review_required"] = True
        admin_view = build_admin_compliance_view(compliance)

    return {
        "pipeline_status": final_status,
        "review_required": bool(
            extraction.get("review_required", True)
            or compliance.get("review_required", final_status == "needs_review")
            or errors
        ),
        "decision_source": "rule_engine",
        "stage_errors": errors,
        "extraction": extraction,
        "preliminary_assessment": preliminary,
        "compliance_report": compliance,
        "admin_view": admin_view,
    }
