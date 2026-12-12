
from datetime import date, datetime

from app.services.rule_loader import (
    get_all_rules as get_research_rules,
)

from app.services.regulatory_rule_manager import (
    get_verified_rules,
)

from app.services.rule_evaluator import (
    evaluate_rule,
    aggregate_findings,
)

from app.services.gemini_explainer import explain_compliance_report

from app.services.fssai_exemption_evaluator import evaluate_infant_nutrition_exemption

from app.services.legal_metrology_scope import (
    APPLICABLE,
    NOT_APPLICABLE,
    NEEDS_REVIEW,
    evaluate_legal_metrology_scope,
)


# Preliminary research-field mapping.
# These checks do not independently establish legal compliance.
RULE_FIELD_MAP = {
    "R6_01": "manufacturer_details",
    "R6_02": "product_name",
    "R6_03": "net_quantity",
    "R6_04": "date_marking",
    "R6_05": "mrp",
    "R6_06": "consumer_care",
    "R6_07": "dimensions",
}


def has_value(value):
    return value is not None and str(value).strip() != ""


def assess_field_completeness(product_data: dict):
    """
    Preliminary assessment using the research rule file.

    Detection does not mean that a declaration is legally compliant.
    """

    research_rules = get_research_rules()
    results = []

    for rule in research_rules:
        rule_id = rule.get("rule_id")
        field_name = RULE_FIELD_MAP.get(rule_id)

        if not field_name:
            continue

        value = product_data.get(field_name)
        detected = has_value(value)

        results.append({
            "rule_id": rule_id,
            "field_checked": field_name,
            "requirement": rule.get("requirement"),
            "extracted_value": value,
            "field_status": (
                "detected" if detected else "not_detected"
            ),
            "result": "needs_review",
            "legal_verification_status": rule.get(
                "verification_status",
                "PENDING_VERIFICATION"
            ),
            "explanation": (
                "Text was detected. Legal compliance has not "
                "been established."
                if detected else
                "No matching text was detected. Check the original "
                "package manually. This is not a confirmed violation."
            )
        })

    detected_count = sum(
        item["field_status"] == "detected"
        for item in results
    )

    return {
        "assessment_status": "preliminary_review",
        "total_research_rules": len(results),
        "fields_detected": detected_count,
        "fields_not_detected": len(results) - detected_count,
        "message": "Manual legal and label review is required.",
        "results": results
    }


def evaluate_country_of_origin_filter(rule, product_data):
    """
    Evaluate the conditional e-commerce country-of-origin
    filter requirement.

    This evaluates online listing metadata, NOT package OCR.
    Applicability flags and filter capabilities must be actual
    booleans. Strings such as "false", numbers, and nulls are
    treated as uncertain input and never coerced into legal facts.
    """

    if not isinstance(rule, dict) or not isinstance(product_data, dict):
        return {
            "rule_id": rule.get("rule_id") if isinstance(rule, dict) else None,
            "result": "needs_review",
            "field_checked": "applicability",
            "explanation": "Rule and listing metadata must be structured objects.",
        }

    applicability = rule.get("applicability", {})
    if not isinstance(applicability, dict):
        return {
            "rule_id": rule.get("rule_id"),
            "result": "needs_review",
            "field_checked": "applicability",
            "explanation": "Rule applicability configuration is malformed.",
        }
    conditions = applicability.get("conditions", [])

    is_listing = product_data.get("is_ecommerce_listing")
    is_imported = product_data.get("is_imported")

    # Either explicit false fact is sufficient to disprove this AND-scope.
    # Unknown companion facts must not turn a known non-applicable case into
    # a false violation or unnecessary uncertainty.
    if is_listing is False or is_imported is False:
        return {
            "rule_id": rule.get("rule_id"),
            "result": "not_applicable",
            "field_checked": "applicability",
            "explanation": (
                "The product is explicitly not an e-commerce listing or "
                "is explicitly not imported; the conditional requirement does not apply."
            ),
            "legal_reference": rule.get("legal_reference"),
        }

    # Require explicit boolean facts before deciding applicability.
    if type(is_listing) is not bool or type(is_imported) is not bool:
        return {
            "rule_id": rule.get("rule_id"),
            "result": "needs_review",
            "field_checked": "applicability",
            "missing_or_invalid_fields": [
                field for field, value in (
                    ("is_ecommerce_listing", is_listing),
                    ("is_imported", is_imported),
                )
                if type(value) is not bool
            ],
            "explanation": (
                "Applicability requires explicit boolean values for "
                "e-commerce listing status and imported-product status. "
                "Missing or non-boolean metadata cannot establish whether "
                "the requirement applies."
            ),
            "legal_reference": rule.get("legal_reference"),
            "applicability_conditions": conditions,
        }

    if not is_listing or not is_imported:
        return {
            "rule_id": rule.get("rule_id"),
            "result": "not_applicable",
            "field_checked": "applicability",
            "explanation": (
                "The requirement is not applicable because the supplied "
                "metadata explicitly confirms that this is not an "
                "e-commerce listing or that the product is not imported."
            ),
            "legal_reference": rule.get("legal_reference"),
        }

    required_fields = [
        "country_of_origin",
        "country_of_origin_filter_searchable",
        "country_of_origin_filter_sortable",
    ]

    # The source integration must distinguish a missing value from an
    # explicitly observed false value. Do not infer false from absence.
    missing_fields = [
        field for field in required_fields
        if field not in product_data or product_data[field] is None
    ]

    if missing_fields:
        return {
            "rule_id": rule.get("rule_id"),
            "result": "needs_review",
            "field_checked": "country_of_origin_filter",
            "missing_fields": missing_fields,
            "explanation": (
                "Required listing metadata is missing. A violation cannot "
                "be confirmed until the source listing is inspected."
            ),
            "legal_reference": rule.get("legal_reference"),
        }

    origin = product_data["country_of_origin"]
    if not isinstance(origin, str):
        return {
            "rule_id": rule.get("rule_id"),
            "result": "needs_review",
            "field_checked": "country_of_origin",
            "explanation": (
                "Country-of-origin metadata is not a text value. "
                "Manual review is required."
            ),
            "legal_reference": rule.get("legal_reference"),
        }

    if not origin.strip():
        return {
            "rule_id": rule.get("rule_id"),
            "result": "needs_review",
            "field_checked": "country_of_origin",
            "explanation": (
                "The country-of-origin value is blank. Confirm the source "
                "listing directly before treating this as a violation."
            ),
            "legal_reference": rule.get("legal_reference"),
        }

    searchable = product_data["country_of_origin_filter_searchable"]
    sortable = product_data["country_of_origin_filter_sortable"]

    invalid_capabilities = [
        field for field, value in (
            ("country_of_origin_filter_searchable", searchable),
            ("country_of_origin_filter_sortable", sortable),
        )
        if type(value) is not bool
    ]

    if invalid_capabilities:
        return {
            "rule_id": rule.get("rule_id"),
            "result": "needs_review",
            "field_checked": "country_of_origin_filter",
            "invalid_fields": invalid_capabilities,
            "explanation": (
                "Searchable and sortable capabilities must be supplied as "
                "explicit booleans. Non-boolean values cannot establish "
                "whether the filter satisfies the requirement."
            ),
            "legal_reference": rule.get("legal_reference"),
        }

    failed_checks = []
    if searchable is False:
        failed_checks.append("searchable")
    if sortable is False:
        failed_checks.append("sortable")

    if failed_checks:
        return {
            "rule_id": rule.get("rule_id"),
            "result": "fail",
            "field_checked": "country_of_origin_filter",
            "failed_checks": failed_checks,
            "explanation": (
                "The applicable listing does not satisfy all required "
                "searchable and sortable filter conditions."
            ),
            "legal_reference": rule.get("legal_reference"),
        }

    return {
        "rule_id": rule.get("rule_id"),
        "result": "pass",
        "field_checked": "country_of_origin_filter",
        "extracted_value": origin.strip(),
        "explanation": (
            "Country of origin is provided, and the listing filter is "
            "explicitly confirmed as searchable and sortable."
        ),
        "legal_reference": rule.get("legal_reference"),
    }


def is_lm_chapter_ii_rule(rule):
    """
    Identifies Legal Metrology Chapter II rules that require
    the Rule 3 applicability assessment.

    Rule 6(10A) retains its specialised e-commerce evaluation.
    """

    framework = str(
        rule.get("framework", "")
    ).strip().upper()

    rule_id = str(
        rule.get("rule_id", "")
    ).strip().upper()

    chapter = str(
        rule.get("chapter", "")
    ).strip().upper()

    is_legal_metrology = (
        framework in {
            "LEGAL_METROLOGY",
            "LEGAL METROLOGY",
            "LM"
        }
        or rule_id.startswith("LM_PCR_")
    )

    is_chapter_ii = (
        rule_id.startswith("LM_PCR_6_")
        or chapter in {
            "II",
            "CHAPTER II",
            "CHAPTER_II"
        }
    )

    # Rule 6(10A) has its own specialised applicability logic.
    if rule_id == "LM_PCR_6_10A":
        return False

    return is_legal_metrology and is_chapter_ii


def check_compliance(product_data: dict, on_date=None):
    """
    Main deterministic compliance pipeline.

    1. Loads verified, effective and enabled rules.
    2. Preserves specialised Rule 6(10A) evaluation.
    3. Evaluates Legal Metrology Chapter II applicability.
    4. Skips only excluded Chapter II requirements.
    5. Keeps uncertain scope decisions under review.
    6. Evaluates FSSAI rules independently.
    7. Aggregates deterministic findings.
    """

    if on_date is not None:
        if isinstance(on_date, str):
            try:
                on_date = date.fromisoformat(on_date)
            except ValueError:
                on_date = None
        if type(on_date) is not date:
            return {
                "compliance_status": "needs_review",
                "message": "Evaluation date is invalid; manual review is required.",
                "evaluation_state": "INVALID_EVALUATION_DATE",
                "review_required": True,
                "total_rules_available": 0,
                "total_rules_checked": 0,
                "total_rules_skipped": 0,
                "total_findings": 0,
                "scope_assessment": None,
                "results": [],
            }
        active_rules = get_verified_rules(on_date)
    else:
        active_rules = get_verified_rules()

    invalid_product_input = not isinstance(product_data, dict)
    if invalid_product_input:
        product_data = {}

    findings = []

    # Determine whether a Legal Metrology scope assessment
    # is needed for the currently active rules.
    has_lm_chapter_ii_rules = any(
        is_lm_chapter_ii_rule(rule)
        for rule in active_rules
    )

    scope_assessment = None

    if has_lm_chapter_ii_rules:
        scope_assessment = evaluate_legal_metrology_scope(
            product_data
        )

    total_rules_checked = 0
    total_rules_skipped = 0

    for rule in active_rules:

        rule_id = str(
            rule.get("rule_id", "")
        ).strip().upper()

        # 1. FSSAI infant-nutrition exemption is evaluated independently.
        # It never substitutes for the base declaration requirements.
        if rule_id == "FSSAI_LD_5_3_B_IV_INFANT_NUTRITION":
            exemption = evaluate_infant_nutrition_exemption(
                rule, product_data, on_date=on_date
            )
            exemption_status = exemption.get("exemption_status")
            if exemption_status in {"exemption_applies", "does_not_apply"}:
                result = "not_applicable"
            else:
                result = "needs_review"
            rule_findings = [{
                "rule_id": rule.get("rule_id"),
                "version_id": rule.get("version_id"),
                "framework": rule.get("framework"),
                "field_checked": "fssai_infant_nutrition_exemption",
                "result": result,
                "exemption_status": exemption_status,
                "explanation": exemption.get("reason"),
                "legal_reference": rule.get("legal_reference"),
                "source_evidence": rule.get("source_evidence"),
            }]

        # 2. Preserve the specialised e-commerce evaluation.
        # This must happen before the general scope assessment.
        elif rule_id == "LM_PCR_6_10A":

            finding = evaluate_country_of_origin_filter(
                rule,
                product_data
            )

            rule_findings = [finding]

        # 2. Apply Rule 3 scope assessment to other
        # Legal Metrology Chapter II rules.
        elif is_lm_chapter_ii_rule(rule):

            scope_status = (
                scope_assessment.get("status", NEEDS_REVIEW)
                if isinstance(scope_assessment, dict)
                else NEEDS_REVIEW
            )

            scope_authorized = (
                isinstance(scope_assessment, dict)
                and scope_assessment.get("decision_authorized") is True
            )

            if not scope_authorized:
                scope_reason = (
                    scope_assessment.get(
                        "reason",
                        "The scope assessment is not authorized for automated legal decisions."
                    )
                    if isinstance(scope_assessment, dict)
                    else "The scope assessment was unavailable."
                )
                finding = {
                    "rule_id": rule.get("rule_id"),
                    "result": "needs_review",
                    "field_checked": "legal_metrology_scope",
                    "explanation": (
                        "The Legal Metrology Chapter II scope policy has not "
                        "passed legal verification and automation approval. "
                        "The engine did not skip or evaluate this requirement. "
                        + str(scope_reason)
                    ),
                    "scope_assessment": scope_assessment,
                }
                rule_findings = [finding]

            elif scope_status == NOT_APPLICABLE:
                total_rules_skipped += 1
                continue

            elif scope_status == NEEDS_REVIEW:
                scope_reason = (
                    scope_assessment.get(
                        "reason",
                        "The scope assessment did not establish applicability."
                    )
                    if isinstance(scope_assessment, dict)
                    else "The scope assessment was unavailable."
                )
                finding = {
                    "rule_id": rule.get("rule_id"),
                    "result": "needs_review",
                    "field_checked": "legal_metrology_scope",
                    "explanation": (
                        "The applicability of this Legal Metrology "
                        "Chapter II requirement could not be established. "
                        + str(scope_reason)
                    ),
                    "scope_assessment": scope_assessment,
                }
                rule_findings = [finding]

            elif scope_status == APPLICABLE:
                rule_findings = evaluate_rule(
                    rule,
                    product_data
                )

            else:
                # Unknown scope statuses must never silently
                # allow or exclude a legal requirement.
                finding = {
                    "rule_id": rule.get("rule_id"),
                    "result": "needs_review",
                    "field_checked": "legal_metrology_scope",
                    "explanation": (
                        "An unrecognised Legal Metrology scope "
                        "assessment status was returned. Manual "
                        "review is required."
                    ),
                    "scope_assessment": scope_assessment,
                }

                rule_findings = [finding]

        # 3. FSSAI and other non-Chapter-II rules are
        # evaluated independently.
        else:

            rule_findings = evaluate_rule(
                rule,
                product_data
            )

        total_rules_checked += 1

        # Preserve existing rule metadata.
        for finding in rule_findings:

            finding.setdefault(
                "rule_id",
                rule.get("rule_id")
            )

            finding.setdefault(
                "version_id",
                rule.get("version_id")
            )

            finding.setdefault(
                "framework",
                rule.get("framework")
            )

            finding.setdefault(
                "legal_reference",
                rule.get("legal_reference")
            )

            finding.setdefault(
                "source_evidence",
                rule.get("source_evidence")
            )

        findings.extend(rule_findings)

    # No findings never means compliant. Distinguish an engine with no
    # usable rules from a run where active rules produced no findings.
    if not findings:
        no_usable_rules = len(active_rules) == 0
        if no_usable_rules:
            message = (
                "No legally verified, automation-enabled, currently effective "
                "rules are available to evaluate this product. The engine did "
                "not perform a legal compliance check. Manual review is required."
            )
            evaluation_state = "NO_USABLE_RULES"
        else:
            message = (
                "No applicable rule findings were produced from the available "
                "rules. This is not a pass result; manual review may still be necessary."
            )
            evaluation_state = "NO_FINDINGS"

        return {
            "compliance_status": "needs_review",
            "message": message,
            "evaluation_state": evaluation_state,
            "review_required": True,
            "total_rules_available": len(active_rules),
            "total_rules_checked": total_rules_checked,
            "total_rules_skipped": total_rules_skipped,
            "total_findings": 0,
            "scope_assessment": scope_assessment,
            "results": []
        }

    status = aggregate_findings(findings)
    if invalid_product_input:
        # A malformed request cannot produce a legal conclusion, even if a
        # mocked or future validator unexpectedly returns a passing result.
        status = "needs_review"
        findings.append({
            "rule_id": None,
            "result": "needs_review",
            "field_checked": "product_data",
            "explanation": "Product data must be a structured object. Manual review is required.",
        })

    messages = {
        "compliant": (
            "All evaluated applicable requirements passed."
        ),
        "non_compliant": (
            "One or more applicable requirements failed."
        ),
        "needs_review": (
            "Some requirements need manual review."
        ),
        "warning": (
            "One or more requirements require attention."
        )
    }

    return {
        "compliance_status": status,
        "message": messages.get(
            status,
            "Manual compliance review is required."
        ),
        "evaluation_state": "EVALUATED",
        "review_required": status == "needs_review",
        "total_rules_available": len(active_rules),
        "total_rules_checked": total_rules_checked,
        "total_rules_skipped": total_rules_skipped,
        "total_findings": len(findings),
        "scope_assessment": scope_assessment,
        "results": findings
    }


def check_compliance_with_explanations(product_data: dict):
    """
    Run deterministic compliance evaluation first.

    Gemini may explain findings but must never modify
    authoritative compliance decisions or rule-engine results.
    """

    # Step 1: The deterministic rule engine makes the decision.
    compliance_report = check_compliance(product_data)

    # Step 2: Attempt AI explanations separately.
    try:
        explained_report = explain_compliance_report(
            compliance_report
        )

        if not isinstance(explained_report, dict):
            raise ValueError("Invalid explanation report.")

        # Avoid modifying the original deterministic report.
        explained_report = dict(explained_report)

    except Exception:
        explained_report = dict(compliance_report)

        explained_report["ai_explanations"] = {
            "summary": (
                "AI explanation is unavailable. "
                "Please review the compliance findings manually."
            ),
            "summary_source": "fallback",
            "findings": [],
        }

    # Step 3: Restore all authoritative rule-engine outputs.
    # Gemini cannot change the compliance decision.
    authoritative_fields = [
        "compliance_status",
        "message",
        "total_rules_checked",
        "total_rules_skipped",
        "total_findings",
        "scope_assessment",
        "results",
        "evaluation_state",
        "review_required",
        "total_rules_available",
    ]

    for field in authoritative_fields:
        explained_report[field] = compliance_report.get(field)

    explained_report["decision_source"] = "rule_engine"

    return explained_report


if __name__ == "__main__":

    print("SMARTPACK COMPLIANCE ENGINE")
    print("-" * 45)

    sample_product = {
        "is_ecommerce_listing": True,
        "is_imported": True,
        "country_of_origin": "India",
        "country_of_origin_filter_searchable": True,
        "country_of_origin_filter_sortable": True
    }

    print("\nProduction compliance check:")
    print(check_compliance(sample_product))

    print("\nPreliminary package-field assessment:")
    print(assess_field_completeness({
        "product_name": "Mango Juice",
        "mrp": "₹100",
        "net_quantity": "500 ml"
    }))
