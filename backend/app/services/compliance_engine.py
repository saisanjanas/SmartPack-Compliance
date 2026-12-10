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
    """

    applicability = rule.get("applicability", {})
    conditions = applicability.get("conditions", [])

    # The rule applies only to e-commerce listings of imported
    # packaged commodities.
    is_listing = product_data.get("is_ecommerce_listing")
    is_imported = product_data.get("is_imported")

    if is_listing is None or is_imported is None:
        return {
            "rule_id": rule.get("rule_id"),
            "result": "needs_review",
            "field_checked": "applicability",
            "explanation": (
                "Cannot establish whether this is an e-commerce "
                "listing of an imported product."
            ),
            "legal_reference": rule.get("legal_reference"),
            "applicability_conditions": conditions
        }

    if is_listing is not True or is_imported is not True:
        return {
            "rule_id": rule.get("rule_id"),
            "result": "not_applicable",
            "field_checked": "applicability",
            "explanation": (
                "This requirement does not apply because the "
                "product is not confirmed as an imported product "
                "sold through an e-commerce listing."
            ),
            "legal_reference": rule.get("legal_reference")
        }

    # For applicable products, check the required listing metadata.
    required_fields = [
        "country_of_origin",
        "country_of_origin_filter_searchable",
        "country_of_origin_filter_sortable"
    ]

    missing_fields = [
        field for field in required_fields
        if field not in product_data
        or product_data[field] is None
    ]

    if missing_fields:
        return {
            "rule_id": rule.get("rule_id"),
            "result": "needs_review",
            "field_checked": "country_of_origin_filter",
            "missing_fields": missing_fields,
            "explanation": (
                "Required listing information is missing. "
                "A violation cannot be confirmed until the "
                "listing is checked."
            ),
            "legal_reference": rule.get("legal_reference")
        }

    # An explicitly empty country name is also a failed declaration.
    if not has_value(product_data["country_of_origin"]):
        return {
            "rule_id": rule.get("rule_id"),
            "result": "fail",
            "field_checked": "country_of_origin",
            "extracted_value": product_data["country_of_origin"],
            "explanation": (
                "The applicable listing does not provide a "
                "country-of-origin value."
            ),
            "legal_reference": rule.get("legal_reference")
        }

    failed_checks = []

    if product_data["country_of_origin_filter_searchable"] is not True:
        failed_checks.append("searchable")

    if product_data["country_of_origin_filter_sortable"] is not True:
        failed_checks.append("sortable")

    if failed_checks:
        return {
            "rule_id": rule.get("rule_id"),
            "result": "fail",
            "field_checked": "country_of_origin_filter",
            "failed_checks": failed_checks,
            "explanation": (
                "The country-of-origin filter does not satisfy "
                "all required searchable and sortable conditions."
            ),
            "legal_reference": rule.get("legal_reference")
        }

    return {
        "rule_id": rule.get("rule_id"),
        "result": "pass",
        "field_checked": "country_of_origin_filter",
        "extracted_value": product_data["country_of_origin"],
        "explanation": (
            "Country of origin is provided, and the listing "
            "filter is searchable and sortable."
        ),
        "legal_reference": rule.get("legal_reference")
    }



def check_compliance(product_data: dict):
    """
    Main deterministic compliance pipeline.

    Evaluates all legally verified, effective and
    automation-enabled rules returned by the rule manager.
    """

    active_rules = get_verified_rules()
    findings = []

    
    for rule in active_rules:
        if rule.get("rule_id") == "LM_PCR_6_10A":
            finding = evaluate_country_of_origin_filter(
                rule,
                product_data
            )
            rule_findings = [finding]

        else:
            rule_findings = evaluate_rule(
                rule,
                product_data
            )

        # Keep rule metadata consistent across specialised
        # and generic evaluation results.
        for finding in rule_findings:
            finding.setdefault("rule_id", rule.get("rule_id"))
            finding.setdefault("version_id", rule.get("version_id"))
            finding.setdefault("framework", rule.get("framework"))
            finding.setdefault(
                "legal_reference",
                rule.get("legal_reference")
            )
            finding.setdefault(
                "source_evidence",
                rule.get("source_evidence")
            )

        findings.extend(rule_findings)


    if not findings:
        return {
            "compliance_status": "needs_review",
            "message": (
                "No legally verified, effective and "
                "automation-enabled rules are currently available."
            ),
            "total_rules_checked": 0,
            "total_findings": 0,
            "results": []
        }

    status = aggregate_findings(findings)

    messages = {
        "compliant": "All evaluated applicable requirements passed.",
        "non_compliant": "One or more applicable requirements failed.",
        "needs_review": "Some requirements need manual review.",
        "warning": "One or more requirements require attention."
    }

    return {
        "compliance_status": status,
        "message": messages.get(
            status,
            "Manual compliance review is required."
        ),
        "total_rules_checked": len(active_rules),
        "total_findings": len(findings),
        "results": findings
    }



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
