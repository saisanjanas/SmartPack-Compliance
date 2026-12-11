import unittest
from datetime import date

from app.services.rule_evaluator import NEEDS_REVIEW, WARNING, evaluate_rule
from app.services import regulatory_rule_manager


def make_production_rule(scope_status="VERIFIED", conditions=None):
    if conditions is None:
        conditions = [{"field": "is_imported", "operator": "is_true"}]
    return {
        "rule_id": "TEST_PRODUCTION_RULE",
        "version_id": "TEST_PRODUCTION_RULE_V1",
        "framework": "LEGAL_METROLOGY",
        "requirement": "Test requirement",
        "legal_reference": {"sub_clause": "Rule 6"},
        "source_evidence": {"official_source": "https://example.com/source.pdf"},
        "verification_status": "VERIFIED",
        "automation_status": "ENABLED",
        "applicability": {
            "scope_status": scope_status,
            "conditions": conditions,
        },
        "effective_period": {
            "effective_from": "2026-01-01",
            "effective_until": None,
            "legal_status": "IN_FORCE",
        },
        "validation": {
            "method": "CHECKS",
            "checks": [{"field": "mrp", "type": "PRESENT"}],
        },
    }


class TestProductionApplicabilityHardening(unittest.TestCase):
    def test_verified_machine_condition_allows_validator_to_run(self):
        rule = make_production_rule()
        findings = evaluate_rule(rule, {"is_imported": True, "mrp": "Rs 100"})
        self.assertEqual(findings[0]["result"], WARNING)

    def test_machine_condition_not_met_is_not_applicable(self):
        rule = make_production_rule()
        findings = evaluate_rule(rule, {"is_imported": False, "mrp": "Rs 100"})
        self.assertEqual(findings[0]["result"], "not_applicable")

    def test_missing_condition_data_requires_review(self):
        rule = make_production_rule()
        findings = evaluate_rule(rule, {"mrp": "Rs 100"})
        self.assertEqual(findings[0]["result"], NEEDS_REVIEW)

    def test_descriptive_condition_does_not_run_validator(self):
        rule = make_production_rule(conditions=["Imported packaged products only"])
        findings = evaluate_rule(rule, {"is_imported": True, "mrp": "Rs 100"})
        self.assertEqual(findings[0]["result"], NEEDS_REVIEW)
        self.assertIn("machine-readable", findings[0]["explanation"])

    def test_empty_condition_list_does_not_run_validator(self):
        rule = make_production_rule(conditions=[])
        findings = evaluate_rule(rule, {"is_imported": True, "mrp": "Rs 100"})
        self.assertEqual(findings[0]["result"], NEEDS_REVIEW)

    def test_unverified_scope_does_not_run_validator(self):
        rule = make_production_rule(scope_status="PENDING_LEGAL_REVIEW")
        findings = evaluate_rule(rule, {"is_imported": True, "mrp": "Rs 100"})
        self.assertEqual(findings[0]["result"], NEEDS_REVIEW)
        self.assertIn("scope is not verified", findings[0]["explanation"])

    def test_rule_manager_rejects_descriptive_conditions(self):
        rule = make_production_rule(conditions=["Imported products only"])
        result = regulatory_rule_manager.validate_rule(rule)
        self.assertFalse(result["valid"])
        self.assertTrue(any("structured object" in error for error in result["errors"]))

    def test_rule_manager_rejects_unverified_scope(self):
        rule = make_production_rule(scope_status="PENDING_LEGAL_REVIEW")
        result = regulatory_rule_manager.validate_rule(rule)
        self.assertFalse(result["valid"])
        self.assertTrue(any("scope has not passed verification" in error for error in result["errors"]))

    def test_rule_manager_rejects_empty_conditions(self):
        rule = make_production_rule(conditions=[])
        result = regulatory_rule_manager.validate_rule(rule)
        self.assertFalse(result["valid"])
        self.assertTrue(any("conditions are missing" in error for error in result["errors"]))


    def test_malformed_applicability_object_requires_review(self):
        rule = make_production_rule()
        rule["applicability"] = None
        findings = evaluate_rule(rule, {"is_imported": True, "mrp": "Rs 100"})
        self.assertEqual(findings[0]["result"], NEEDS_REVIEW)

    def test_rule_manager_rejects_unsupported_condition_operator(self):
        rule = make_production_rule(conditions=[
            {"field": "is_imported", "operator": "contains", "value": True}
        ])
        result = regulatory_rule_manager.validate_rule(rule)
        self.assertFalse(result["valid"])
        self.assertTrue(any("unsupported operator" in error for error in result["errors"]))

    def test_rule_manager_rejects_missing_comparison_value(self):
        rule = make_production_rule(conditions=[
            {"field": "is_imported", "operator": "equals"}
        ])
        result = regulatory_rule_manager.validate_rule(rule)
        self.assertFalse(result["valid"])
        self.assertTrue(any("missing its comparison value" in error for error in result["errors"]))

    def test_rule_manager_rejects_empty_in_operator_values(self):
        rule = make_production_rule(conditions=[
            {"field": "food_category", "operator": "in", "value": []}
        ])
        result = regulatory_rule_manager.validate_rule(rule)
        self.assertFalse(result["valid"])
        self.assertTrue(any("non-empty list" in error for error in result["errors"]))

    def test_rule_manager_accepts_complete_machine_conditions(self):
        rule = make_production_rule()
        result = regulatory_rule_manager.validate_rule(rule)
        self.assertTrue(result["valid"], result["errors"])
        self.assertTrue(regulatory_rule_manager.is_rule_effective(rule, date(2026, 12, 11)))


if __name__ == "__main__":
    unittest.main()
