"""
Independent product applicability assessments for Member 3.

These assessments do not enable rules, establish overall compliance, or
replace legal review. Legal Metrology Rule 3 scope and the configured FSSAI
infant-nutrition exemption are reported separately.
"""
from app.services.legal_metrology_scope import evaluate_legal_metrology_scope
from app.services.fssai_exemption_evaluator import evaluate_infant_nutrition_exemption


def assess_product_applicability(product_data, infant_nutrition_rule=None, on_date=None):
    if not isinstance(product_data, dict):
        product_data = {}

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

    return {
        "assessment_type": "PRODUCT_APPLICABILITY_ONLY",
        "overall_compliance_status": "not_evaluated",
        "legal_metrology_chapter_ii_scope": lm_scope,
        "fssai_infant_nutrition_exemption": fssai_exemption,
        "review_required": (
            lm_scope.get("status") == "NEEDS_REVIEW"
            or fssai_exemption.get("exemption_status") == "needs_review"
        ),
        "safeguards": {
            "frameworks_evaluated_independently": True,
            "scope_exclusion_is_not_total_legal_exemption": True,
            "fssai_exemption_is_not_overall_compliance": True,
            "no_rule_automation_enabled": True
        }
    }
