"""
Independent product and rule applicability assessments for Member 3.

Applicability is not overall compliance. Assessments do not activate rules,
change legal approval, or convert missing facts into exemptions.
"""
from datetime import date, datetime

from app.services.legal_metrology_scope import evaluate_legal_metrology_scope
from app.services.fssai_exemption_evaluator import evaluate_infant_nutrition_exemption
from app.services.applicability_engine import evaluate_rule_applicability


def assess_product_applicability(
    product_data,
    infant_nutrition_rule=None,
    on_date=None,
    rules=None,
):
    if not isinstance(product_data, dict):
        product_data = {}
        invalid_product_input = True
    else:
        invalid_product_input = False

    lm_scope = evaluate_legal_metrology_scope(product_data)

    if infant_nutrition_rule is None:
        fssai_exemption = {
            "exemption_status": "not_evaluated",
            "reason": "No FSSAI infant-nutrition rule was supplied for evaluation."
        }
    else:
        fssai_exemption = evaluate_infant_nutrition_exemption(
            infant_nutrition_rule, product_data, on_date
        )

    rule_assessments = []
    if rules is not None:
        if not isinstance(rules, list):
            rule_assessments.append({
                "rule_id": None,
                "status": "NEEDS_REVIEW",
                "reason": "Rules input must be a list.",
            })
        else:
            for rule in rules:
                assessment = evaluate_rule_applicability(
                    rule, product_data, on_date=on_date
                )
                rule_assessments.append({
                    "rule_id": rule.get("rule_id") if isinstance(rule, dict) else None,
                    "version_id": rule.get("version_id") if isinstance(rule, dict) else None,
                    **assessment,
                })

    review_required = (
        invalid_product_input
        or lm_scope.get("status") == "NEEDS_REVIEW"
        or lm_scope.get("decision_authorized") is not True
        or fssai_exemption.get("exemption_status") in {"needs_review", "not_authorized"}
        or any(
            item.get("status") in {"NEEDS_REVIEW", "NOT_AUTHORIZED", "EXPIRED"}
            for item in rule_assessments
        )
    )

    return {
        "assessment_type": "PRODUCT_APPLICABILITY_ONLY",
        "overall_compliance_status": "not_evaluated",
        "legal_metrology_chapter_ii_scope": lm_scope,
        "fssai_infant_nutrition_exemption": fssai_exemption,
        "rule_applicability_assessments": rule_assessments,
        "review_required": review_required,
        "safeguards": {
            "frameworks_evaluated_independently": True,
            "scope_exclusion_is_not_total_legal_exemption": True,
            "fssai_exemption_is_not_overall_compliance": True,
            "generic_rule_assessment_is_advisory_to_rule_selection": True,
            "missing_facts_never_establish_exemption": True,
            "no_rule_automation_enabled": True
        }
    }
