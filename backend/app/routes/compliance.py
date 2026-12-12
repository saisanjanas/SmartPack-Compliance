"""Regulatory compliance rules & evaluation routes (Member 3 integration)."""
from __future__ import annotations

import json
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth.client import is_supabase_configured, supabase
from app.routes.products import get_current_user
from app.services import admin_regulatory_workflow
from app.services.member3_readiness_audit import build_member3_readiness_report
from app.services.regulatory_rule_manager import CATALOGUE_FILE, load_catalogue
from app.services.integrated_inspection_service import run_integrated_compliance


router = APIRouter(prefix="/compliance", tags=["Compliance"])


class RuleUpdateRequest(BaseModel):
    description: Optional[str] = None
    status: Optional[str] = None
    reason: Optional[str] = "Admin console regulatory rule update"
    approval_reference: Optional[str] = None
    version_id: Optional[str] = None


class ComplianceEvaluateRequest(BaseModel):
    ocr_text: Optional[str] = None
    product_data: Optional[dict[str, Any]] = Field(default=None)
    include_ai_explanations: bool = True


def _serialize_rule(rule: dict[str, Any], catalogue: dict[str, Any]) -> dict[str, Any]:
    rule_id = rule.get("rule_id") or ""
    version_id = rule.get("version_id") or rule_id
    verification = str(rule.get("verification_status") or "PENDING_LEGAL_REVIEW")
    automation = str(rule.get("automation_status") or "DISABLED")
    period = rule.get("effective_period") or {}
    legal_status = str(period.get("legal_status") or "UNKNOWN")

    if verification == "VERIFIED" and automation == "ENABLED" and legal_status == "IN_FORCE":
        ui_status = "active"
    elif legal_status in {"SUPERSEDED", "REPEALED"}:
        ui_status = "archived"
    else:
        ui_status = "draft"

    try:
        blockers = admin_regulatory_workflow.activation_blockers(
            catalogue, rule_id, version_id
        )
    except Exception:
        blockers = ["READINESS_CHECK_FAILED"]

    legal_ref = rule.get("legal_reference") or {}
    ref_parts = [
        legal_ref.get("act_or_regulation") or rule.get("framework"),
        legal_ref.get("sub_clause") or legal_ref.get("regulation_or_rule"),
    ]
    ref_text = " — ".join(str(p) for p in ref_parts if p)

    applicability = rule.get("applicability") or {}
    categories = applicability.get("product_categories") or ["Pre-packaged goods"]
    validation = rule.get("validation") or {}

    return {
        "id": version_id,
        "rule_id": rule_id,
        "version_id": version_id,
        "rule_code": rule_id,
        "name": f"{rule_id} ({version_id})",
        "regulatory_reference": ref_text or "Pending legal citation",
        "category": str(rule.get("framework") or "REGULATORY"),
        "applicability": ", ".join(str(c) for c in categories),
        "effective_date": period.get("effective_from") or "Pending",
        "status": ui_status,
        "description": rule.get("requirement") or "",
        "mandatory_fields": validation.get("required_fields") or [],
        "verification_status": verification,
        "automation_status": automation,
        "legal_status": legal_status,
        "activation_blockers": blockers,
        "source_evidence": rule.get("source_evidence"),
    }


@router.get("/rules")
def list_regulatory_rules(user=Depends(get_current_user)):
    try:
        catalogue = load_catalogue()
        rules = [_serialize_rule(r, catalogue) for r in catalogue.get("rules", [])]
        return {
            "total": len(rules),
            "catalogue_version": catalogue.get("catalogue_version"),
            "items": rules,
        }
    except Exception as exc:
        print("LIST RULES ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Could not load regulatory rules catalogue.",
        )


@router.get("/readiness")
def get_compliance_readiness(user=Depends(get_current_user)):
    return build_member3_readiness_report()


@router.put("/rules/{rule_version_id}")
def update_regulatory_rule(
    rule_version_id: str,
    payload: RuleUpdateRequest,
    user=Depends(get_current_user),
):
    if user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator role is required to manage regulatory rules.",
        )

    try:
        catalogue = load_catalogue()
        rules = catalogue.get("rules", [])
        match = next(
            (
                r for r in rules
                if r.get("version_id") == rule_version_id or r.get("rule_id") == rule_version_id
            ),
            None,
        )
        if not match:
            raise HTTPException(status_code=404, detail="Regulatory rule not found.")

        rule_id = match["rule_id"]
        version_id = payload.version_id or match["version_id"]
        actor = {"id": user["id"], "role": "admin"}
        reason = (payload.reason or "Admin console update").strip()

        updated_catalogue = catalogue
        audit_events = []

        if payload.description is not None and payload.description.strip() != match.get("requirement"):
            res = admin_regulatory_workflow.update_rule(
                updated_catalogue,
                rule_id,
                version_id,
                {"requirement": payload.description.strip()},
                actor=actor,
                reason=reason,
            )
            updated_catalogue = res["catalogue"]
            audit_events.append(res["audit_event"])

        if payload.status is not None:
            requested = payload.status.strip().lower()
            if requested == "active":
                res = admin_regulatory_workflow.set_automation_status(
                    updated_catalogue,
                    rule_id,
                    version_id,
                    True,
                    actor=actor,
                    reason=reason,
                    approval_reference=payload.approval_reference,
                )
                updated_catalogue = res["catalogue"]
                audit_events.append(res["audit_event"])
            elif requested in {"draft", "archived"}:
                res = admin_regulatory_workflow.set_automation_status(
                    updated_catalogue,
                    rule_id,
                    version_id,
                    False,
                    actor=actor,
                    reason=reason,
                )
                updated_catalogue = res["catalogue"]
                audit_events.append(res["audit_event"])
            else:
                raise HTTPException(status_code=400, detail="Unsupported status value.")

        # Persist updated catalogue atomically to Regulatory_Knowledge JSON
        CATALOGUE_FILE.write_text(
            json.dumps(updated_catalogue, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        # Record audit event in Supabase audit_logs if configured
        if is_supabase_configured() and audit_events:
            for ev in audit_events:
                try:
                    supabase.table("audit_logs").insert({
                        "user_id": user["id"],
                        "action": ev["action"],
                        "entity_type": "legal_rule",
                        "details": ev,
                    }).execute()
                except Exception:
                    pass

        updated_rule = next(
            r for r in updated_catalogue["rules"] if r.get("version_id") == version_id
        )
        return _serialize_rule(updated_rule, updated_catalogue)

    except admin_regulatory_workflow.AdminWorkflowError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except HTTPException:
        raise
    except Exception as exc:
        print("UPDATE RULE ERROR:", repr(exc))
        raise HTTPException(status_code=500, detail="Could not update regulatory rule.")


@router.post("/evaluate")
def evaluate_compliance(
    payload: ComplianceEvaluateRequest,
    user=Depends(get_current_user),
):
    if user["role"] not in {"customs_officer", "admin", "shopkeeper"}:
        raise HTTPException(status_code=403, detail="Access denied")

    return run_integrated_compliance(
        raw_ocr_text=payload.ocr_text,
        product_data=payload.product_data,
        include_ai_explanations=payload.include_ai_explanations,
    )
