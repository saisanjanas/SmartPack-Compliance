import copy
import json
import unittest
from pathlib import Path

from app.services.rule_evaluator import (
    FAIL, NEEDS_REVIEW, NOT_APPLICABLE, PASS, WARNING,
    aggregate_findings, evaluate_rule,
)
from app.services.regulatory_validator_coverage import audit_catalogue


class TestBatch15OverallStatusContract(unittest.TestCase):
    def test_all_pass_is_compliant(self):
        self.assertEqual(aggregate_findings([{"result": PASS}]), "compliant")

    def test_clear_failure_is_non_compliant(self):
        self.assertEqual(aggregate_findings([{"result": FAIL}]), "non_compliant")

    def test_uncertainty_is_needs_review(self):
        self.assertEqual(aggregate_findings([{"result": NEEDS_REVIEW}]), NEEDS_REVIEW)

    def test_warning_finding_cannot_make_overall_status_warning(self):
        self.assertEqual(aggregate_findings([{"result": WARNING}]), NEEDS_REVIEW)

    def test_warning_and_pass_aggregate_to_review(self):
        self.assertEqual(aggregate_findings([{"result": PASS}, {"result": WARNING}]), NEEDS_REVIEW)

    def test_failure_has_priority_over_review(self):
        self.assertEqual(aggregate_findings([{"result": NEEDS_REVIEW}, {"result": FAIL}]), "non_compliant")

    def test_only_not_applicable_does_not_claim_compliance(self):
        self.assertEqual(aggregate_findings([{"result": NOT_APPLICABLE}]), NEEDS_REVIEW)

    def test_pass_with_not_applicable_is_compliant(self):
        self.assertEqual(aggregate_findings([{"result": NOT_APPLICABLE}, {"result": PASS}]), "compliant")

    def test_empty_findings_fail_closed(self):
        self.assertEqual(aggregate_findings([]), NEEDS_REVIEW)

    def test_overall_status_is_always_one_of_three_brief_states(self):
        allowed = {"compliant", "non_compliant", "needs_review"}
        samples = [[], [{"result": WARNING}], [{"result": PASS}], [{"result": FAIL}], [{"result": NOT_APPLICABLE}]]
        self.assertTrue(all(aggregate_findings(sample) in allowed for sample in samples))


class TestBatch15MalformedRuleConfiguration(unittest.TestCase):
    def test_checks_string_instead_of_list_requires_review(self):
        rule = {"rule_id": "R", "validation": {"method": "CHECKS", "checks": "mrp"}}
        result = evaluate_rule(rule, {"mrp": "₹100"})
        self.assertEqual(result[0]["result"], NEEDS_REVIEW)

    def test_empty_checks_requires_review(self):
        rule = {"rule_id": "R", "validation": {"method": "CHECKS", "checks": []}}
        result = evaluate_rule(rule, {})
        self.assertEqual(result[0]["result"], NEEDS_REVIEW)

    def test_malformed_check_record_requires_review(self):
        rule = {"rule_id": "R", "validation": {"method": "CHECKS", "checks": ["not-a-check"]}}
        result = evaluate_rule(rule, {})
        self.assertEqual(result[0]["result"], NEEDS_REVIEW)

    def test_missing_check_field_requires_review(self):
        rule = {"rule_id": "R", "validation": {"method": "CHECKS", "checks": [{"type": "PRESENT"}]}}
        result = evaluate_rule(rule, {})
        self.assertEqual(result[0]["result"], NEEDS_REVIEW)

    def test_required_fields_string_requires_review(self):
        rule = {"rule_id": "R", "validation": {"method": "REQUIRED_FIELDS", "required_fields": "mrp"}}
        result = evaluate_rule(rule, {"mrp": "₹100"})
        self.assertEqual(result[0]["result"], NEEDS_REVIEW)

    def test_required_fields_with_blank_entry_requires_review(self):
        rule = {"rule_id": "R", "validation": {"method": "REQUIRED_FIELDS", "required_fields": ["mrp", " "]}}
        result = evaluate_rule(rule, {"mrp": "₹100"})
        self.assertEqual(result[0]["result"], NEEDS_REVIEW)

    def test_missing_required_field_does_not_become_confirmed_failure(self):
        rule = {"rule_id": "R", "validation": {"method": "REQUIRED_FIELDS", "required_fields": ["mrp"]}}
        result = evaluate_rule(rule, {})
        self.assertEqual(result[0]["result"], NEEDS_REVIEW)


class TestBatch15CoverageAudit(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        path = root / "Regulatory_Knowledge" / "regulatory_rule_catalogue.json"
        self.catalogue = json.loads(path.read_text(encoding="utf-8"))

    def test_catalogue_audit_is_read_only(self):
        original = copy.deepcopy(self.catalogue)
        audit_catalogue(self.catalogue)
        self.assertEqual(self.catalogue, original)

    def test_date_order_is_recognised_as_implemented_dispatch(self):
        catalogue = {"rules": [{"rule_id": "R", "validation": {"method": "CHECKS", "checks": [{"field": "expiry", "type": "DATE_ORDER", "compare_field": "manufacture", "operator": "after"}]}, "applicability": {"conditions": [{"field": "category", "operator": "equals", "value": "food"}], "scope_status": "VERIFIED"}, "verification_status": "VERIFIED", "automation_status": "ENABLED", "source_evidence": {"official_source": "https://fssai.gov.in/rule.pdf"}}]}
        row = audit_catalogue(catalogue)["rules"][0]
        self.assertEqual(row["validator_status"], "SUPPORTED")
        self.assertEqual(row["check_types"], ["DATE_ORDER"])

    def test_unknown_check_type_is_reported_unsupported(self):
        catalogue = {"rules": [{"rule_id": "R", "validation": {"method": "CHECKS", "checks": [{"field": "x", "type": "MAGIC"}]}}]}
        row = audit_catalogue(catalogue)["rules"][0]
        self.assertEqual(row["validator_status"], "UNSUPPORTED_CHECK_TYPE")
        self.assertFalse(row["production_automation_eligible"])

    def test_required_fields_must_be_a_non_empty_list(self):
        catalogue = {"rules": [{"rule_id": "R", "validation": {"method": "REQUIRED_FIELDS", "required_fields": "mrp"}}]}
        row = audit_catalogue(catalogue)["rules"][0]
        self.assertEqual(row["validator_status"], "MISSING_OR_INVALID_REQUIRED_FIELDS")

    def test_specialised_methods_are_not_claimed_as_generic_supported(self):
        catalogue = {"rules": [{"rule_id": "R", "validation": {"method": "CATEGORY_AND_EFFECTIVE_DATE_CHECK"}}]}
        row = audit_catalogue(catalogue)["rules"][0]
        self.assertEqual(row["validator_status"], "SPECIALISED_HANDLER_REQUIRES_EXPLICIT_REVIEW")

    def test_rule_6_10a_specialised_handler_is_explicitly_recognised(self):
        catalogue = {"rules": [{"rule_id": "LM_PCR_6_10A", "validation": {"method": "CONDITIONAL_METADATA_CHECK"}}]}
        row = audit_catalogue(catalogue)["rules"][0]
        self.assertEqual(row["validator_status"], "SPECIALISED_HANDLER_IMPLEMENTED")
        self.assertIn("AUTOMATION_NOT_ENABLED", row["production_blockers"])

    def test_legal_and_automation_gates_block_catalogue_rules(self):
        report = audit_catalogue(self.catalogue)
        self.assertEqual(report["production_automation_eligible_count"], 0)
        self.assertTrue(all(not row["production_automation_eligible"] for row in report["rules"]))

    def test_pending_rule_has_explicit_blocker(self):
        report = audit_catalogue(self.catalogue)
        row = next(item for item in report["rules"] if item["verification_status"] != "VERIFIED")
        self.assertIn("LEGAL_VERIFICATION_NOT_APPROVED", row["production_blockers"])

    def test_audit_disclaims_legal_approval(self):
        report = audit_catalogue(self.catalogue)
        self.assertIn("does not verify legal wording", report["activation_note"])


if __name__ == "__main__":
    unittest.main()
