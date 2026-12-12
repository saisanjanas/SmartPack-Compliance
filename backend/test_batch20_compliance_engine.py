import unittest
from datetime import date
from unittest.mock import patch

from app.services import compliance_engine
from app.services.rule_evaluator import (
    parse_decimal, aggregate_findings, evaluate_rule, NEEDS_REVIEW, WARNING,
)
from app.services.regulatory_rule_manager import validate_rule
from app.services.product_applicability import assess_product_applicability


class TestBatch20ComplianceEngine(unittest.TestCase):
    def test_numeric_parser_rejects_embedded_numbers(self):
        self.assertIsNone(parse_decimal("approximately 100 rupees"))
        self.assertIsNone(parse_decimal("100 ml"))
        self.assertIsNone(parse_decimal("1,2"))
        self.assertEqual(str(parse_decimal("Rs. 1,200.50")), "1200.50")
        self.assertIsNone(parse_decimal(float("inf")))
        self.assertIsNone(parse_decimal(True))

    def test_warning_never_aggregates_to_compliant(self):
        self.assertEqual(aggregate_findings([{"result": WARNING}]), NEEDS_REVIEW)

    def test_only_not_applicable_never_aggregates_to_compliant(self):
        self.assertEqual(aggregate_findings([{"result": "not_applicable"}]), NEEDS_REVIEW)

    def test_malformed_findings_require_review(self):
        self.assertEqual(aggregate_findings([None]), NEEDS_REVIEW)

    def test_category_requirement_blocks_validator_when_category_missing(self):
        rule = {
            "rule_id": "CAT_RULE",
            "applicability": {
                "scope_status": "VERIFIED",
                "product_categories": ["PACKAGED_FOOD"],
                "conditions": [{"field": "is_prepackaged", "operator": "is_true"}],
                "exemptions": [],
            },
            "verification_status": "VERIFIED",
            "automation_status": "ENABLED",
            "effective_period": {"effective_from": "2026-01-01", "effective_until": None, "legal_status": "IN_FORCE"},
            "validation": {"method": "CHECKS", "checks": [{"field": "mrp", "type": "REGEX", "pattern": r"\d+"}]},
        }
        findings = evaluate_rule(rule, {"is_prepackaged": True, "mrp": "100"})
        self.assertEqual(findings[0]["result"], NEEDS_REVIEW)
        self.assertEqual(findings[0]["field_checked"], "applicability")

    def test_non_dict_product_input_cannot_be_compliant(self):
        with patch.object(compliance_engine, "get_verified_rules", return_value=[]):
            result = compliance_engine.check_compliance(None)
        self.assertEqual(result["compliance_status"], NEEDS_REVIEW)
        self.assertTrue(result["review_required"])

    def test_invalid_engine_date_returns_review(self):
        result = compliance_engine.check_compliance({}, on_date="bad-date")
        self.assertEqual(result["compliance_status"], NEEDS_REVIEW)
        self.assertEqual(result["evaluation_state"], "INVALID_EVALUATION_DATE")

    def test_engine_report_has_consistent_governance_fields(self):
        with patch.object(compliance_engine, "get_verified_rules", return_value=[]):
            result = compliance_engine.check_compliance({})
        self.assertEqual(result["evaluation_state"], "NO_USABLE_RULES")
        self.assertEqual(result["total_rules_available"], 0)
        self.assertTrue(result["review_required"])

    def test_product_applicability_never_returns_compliance_decision(self):
        result = assess_product_applicability(
            {"package_quantity": 1, "package_unit": "kg", "buyer_type": "RETAIL"},
            rules=[],
        )
        self.assertEqual(result["overall_compliance_status"], "not_evaluated")
        self.assertEqual(result["rule_applicability_assessments"], [])

    def test_product_applicability_reports_rule_assessments(self):
        rule = {
            "rule_id": "CAT_RULE",
            "verification_status": "VERIFIED",
            "automation_status": "ENABLED",
            "effective_period": {"effective_from": "2026-01-01", "effective_until": None, "legal_status": "IN_FORCE"},
            "applicability": {
                "scope_status": "VERIFIED",
                "product_categories": ["PACKAGED_FOOD"],
                "conditions": [{"field": "is_prepackaged", "operator": "is_true"}],
                "exemptions": [],
            },
        }
        result = assess_product_applicability(
            {"package_quantity": 1, "package_unit": "kg", "buyer_type": "RETAIL",
             "product_category": "PACKAGED_FOOD", "is_prepackaged": True},
            rules=[rule], on_date=date(2026, 12, 1),
        )
        self.assertEqual(result["rule_applicability_assessments"][0]["status"], "APPLICABLE")
        self.assertEqual(result["overall_compliance_status"], "not_evaluated")

    def test_rule_manager_rejects_descriptive_exemption(self):
        rule = {
            "rule_id": "TEST_RULE",
            "version_id": "TEST_V1",
            "framework": "TEST",
            "requirement": "Requirement",
            "legal_reference": {"sub_clause": "Test clause"},
            "effective_period": {"effective_from": "2026-01-01", "effective_until": None, "legal_status": "IN_FORCE"},
            "source_evidence": {"official_source": "https://example.com/source"},
            "verification_status": "VERIFIED",
            "automation_status": "ENABLED",
            "applicability": {
                "scope_status": "VERIFIED",
                "conditions": [{"field": "is_imported", "operator": "is_true"}],
                "exemptions": ["industrial use"],
            },
            "validation": {"method": "CHECKS", "checks": [{"field": "mrp", "type": "PRESENT"}]},
        }
        result = validate_rule(rule)
        self.assertFalse(result["valid"])
        self.assertTrue(any("machine-readable object" in item for item in result["errors"]))

    def test_rule_manager_rejects_invalid_effective_until(self):
        rule = {
            "rule_id": "TEST_RULE",
            "version_id": "TEST_V1",
            "framework": "TEST",
            "requirement": "Requirement",
            "legal_reference": {"sub_clause": "Test clause"},
            "effective_period": {"effective_from": "2026-01-01", "effective_until": "bad", "legal_status": "IN_FORCE"},
            "source_evidence": {"official_source": "https://example.com/source"},
            "verification_status": "VERIFIED",
            "automation_status": "ENABLED",
            "applicability": {
                "scope_status": "VERIFIED",
                "conditions": [{"field": "is_imported", "operator": "is_true"}],
                "exemptions": [],
            },
            "validation": {"method": "CHECKS", "checks": [{"field": "mrp", "type": "PRESENT"}]},
        }
        result = validate_rule(rule)
        self.assertFalse(result["valid"])
        self.assertIn("Invalid effective-until date.", result["errors"])

    def test_infant_exemption_handler_is_integrated_without_claiming_compliance(self):
        infant_rule = {
            "rule_id": "FSSAI_LD_5_3_B_IV_INFANT_NUTRITION",
            "version_id": "INFANT_V1",
            "framework": "FSSAI",
            "verification_status": "VERIFIED",
            "automation_status": "ENABLED",
            "effective_period": {
                "effective_from": "2027-07-01",
                "effective_until": None,
                "legal_status": "SCHEDULED",
            },
            "legal_reference": {"sub_clause": "test-only"},
            "source_evidence": {"official_source": "https://example.com/test"},
        }
        product = {
            "food_category": "Infant nutrition products",
            "is_infant_nutrition": True,
        }
        with patch.object(compliance_engine, "get_verified_rules", return_value=[infant_rule]):
            result = compliance_engine.check_compliance(product, on_date=date(2027, 7, 1))
        self.assertEqual(result["results"][0]["exemption_status"], "exemption_applies")
        self.assertEqual(result["results"][0]["result"], "not_applicable")
        self.assertEqual(result["compliance_status"], "needs_review")

    def test_infant_exemption_unknown_classification_requires_review(self):
        infant_rule = {
            "rule_id": "FSSAI_LD_5_3_B_IV_INFANT_NUTRITION",
            "version_id": "INFANT_V1",
            "framework": "FSSAI",
            "verification_status": "VERIFIED",
            "automation_status": "ENABLED",
            "effective_period": {
                "effective_from": "2027-07-01",
                "effective_until": None,
                "legal_status": "SCHEDULED",
            },
        }
        with patch.object(compliance_engine, "get_verified_rules", return_value=[infant_rule]):
            result = compliance_engine.check_compliance(
                {"food_category": "Infant nutrition products"},
                on_date=date(2027, 7, 1),
            )
        self.assertEqual(result["results"][0]["result"], "needs_review")


    def test_unapproved_lm_scope_cannot_skip_a_legal_rule(self):
        rule = {
            "rule_id": "LM_PCR_6_1_C_NET_QUANTITY",
            "version_id": "LM_TEST_V1",
            "framework": "LEGAL_METROLOGY",
            "verification_status": "VERIFIED",
            "automation_status": "ENABLED",
            "applicability": {"scope_status": "VERIFIED", "conditions": [
                {"field": "is_prepackaged", "operator": "is_true"}
            ]},
            "effective_period": {"effective_from": "2026-01-01", "effective_until": None, "legal_status": "IN_FORCE"},
            "validation": {"method": "CHECKS", "checks": [{"field": "net_quantity", "type": "PRESENT"}]},
        }
        product = {
            "package_quantity": 30,
            "package_unit": "kg",
            "buyer_type": "RETAIL",
            "is_prepackaged": True,
            "net_quantity": "30 kg",
        }
        with patch.object(compliance_engine, "get_verified_rules", return_value=[rule]):
            result = compliance_engine.check_compliance(product, on_date=date(2026, 12, 1))
        self.assertEqual(result["total_rules_skipped"], 0)
        self.assertEqual(result["results"][0]["result"], "needs_review")
        self.assertIn("not passed legal verification", result["results"][0]["explanation"])

    def test_rule3_scope_is_provisional_until_legal_approval(self):
        from app.services.legal_metrology_scope import evaluate_legal_metrology_scope
        result = evaluate_legal_metrology_scope({
            "package_quantity": 1,
            "package_unit": "kg",
            "buyer_type": "RETAIL",
        })
        self.assertEqual(result["status"], "APPLICABLE")
        self.assertFalse(result["decision_authorized"])
        self.assertTrue(result["review_required"])

    def test_rule_manager_rejects_malformed_condition_field_path(self):
        rule = {
            "rule_id": "TEST_RULE",
            "version_id": "TEST_V1",
            "framework": "TEST",
            "requirement": "Requirement",
            "legal_reference": {"sub_clause": "Test clause"},
            "effective_period": {"effective_from": "2026-01-01", "effective_until": None, "legal_status": "IN_FORCE"},
            "source_evidence": {"official_source": "https://example.com/source"},
            "verification_status": "VERIFIED",
            "automation_status": "ENABLED",
            "applicability": {
                "scope_status": "VERIFIED",
                "conditions": [{"field": "is_imported..flag", "operator": "is_true"}],
                "exemptions": [],
            },
            "validation": {"method": "CHECKS", "checks": [{"field": "mrp", "type": "PRESENT"}]},
        }
        result = validate_rule(rule)
        self.assertFalse(result["valid"])
        self.assertTrue(any("valid field path" in item for item in result["errors"]))


if __name__ == "__main__":
    unittest.main()
