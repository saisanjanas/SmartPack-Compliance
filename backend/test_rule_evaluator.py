
import unittest

from app.services.rule_evaluator import (
    PASS,
    FAIL,
    WARNING,
    NEEDS_REVIEW,
    NOT_APPLICABLE,
    evaluate_rule,
    check_conditions,
    aggregate_findings,
)


class TestRuleEvaluator(unittest.TestCase):

    def make_rule(self, checks, conditions=None):
        return {
            "rule_id": "TEST_RULE_001",
            "version_id": "TEST_V1",
            "framework": "TEST",
            "requirement": "Test requirement",
            "verification_status": "VERIFIED",
            "legal_reference": {
                "provision": "Test provision"
            },
            "source_evidence": {
                "source": "Test source"
            },
            "applicability": {
                "conditions": conditions or []
            },
            "validation": {
                "method": "CHECKS",
                "checks": checks
            }
        }

    def test_presence_returns_warning_not_pass(self):
        rule = self.make_rule([
            {"field": "mrp", "type": "PRESENT"}
        ])

        findings = evaluate_rule(rule, {"mrp": "₹100"})

        self.assertEqual(findings[0]["result"], WARNING)

    def test_missing_field_requires_review(self):
        rule = self.make_rule([
            {"field": "mrp", "type": "PRESENT"}
        ])

        findings = evaluate_rule(rule, {})

        self.assertEqual(findings[0]["result"], NEEDS_REVIEW)

    def test_allowed_value_pass(self):
        rule = self.make_rule([
            {
                "field": "vegetarian_status",
                "type": "ALLOWED_VALUES",
                "allowed_values": ["VEG", "NON_VEG"]
            }
        ])

        findings = evaluate_rule(
            rule, {"vegetarian_status": "VEG"}
        )

        self.assertEqual(findings[0]["result"], PASS)

    def test_allowed_value_fail(self):
        rule = self.make_rule([
            {
                "field": "vegetarian_status",
                "type": "ALLOWED_VALUES",
                "allowed_values": ["VEG", "NON_VEG"]
            }
        ])

        findings = evaluate_rule(
            rule, {"vegetarian_status": "UNKNOWN"}
        )

        self.assertEqual(findings[0]["result"], FAIL)

    def test_regex_pass(self):
        rule = self.make_rule([
            {
                "field": "batch_code",
                "type": "REGEX",
                "pattern": r"[A-Z]{2}\d{4}"
            }
        ])

        findings = evaluate_rule(
            rule, {"batch_code": "AB1234"}
        )

        self.assertEqual(findings[0]["result"], PASS)

    def test_numeric_range_pass(self):
        rule = self.make_rule([
            {
                "field": "test_value",
                "type": "NUMERIC_RANGE",
                "minimum": 10,
                "maximum": 100
            }
        ])

        findings = evaluate_rule(
            rule, {"test_value": "50"}
        )

        self.assertEqual(findings[0]["result"], PASS)

    def test_numeric_range_fail(self):
        rule = self.make_rule([
            {
                "field": "test_value",
                "type": "NUMERIC_RANGE",
                "minimum": 10,
                "maximum": 100
            }
        ])

        findings = evaluate_rule(
            rule, {"test_value": "150"}
        )

        self.assertEqual(findings[0]["result"], FAIL)

    def test_unreadable_numeric_value_requires_review(self):
        rule = self.make_rule([
            {
                "field": "test_value",
                "type": "NUMERIC_RANGE",
                "minimum": 10,
                "maximum": 100
            }
        ])

        findings = evaluate_rule(
            rule, {"test_value": "unclear"}
        )

        self.assertEqual(findings[0]["result"], NEEDS_REVIEW)

    def test_date_order_pass(self):
        rule = self.make_rule([
            {
                "field": "manufacture_date",
                "type": "DATE_ORDER",
                "compare_field": "expiry_date",
                "operator": "before"
            }
        ])

        findings = evaluate_rule(
            rule,
            {
                "manufacture_date": "2026-01-01",
                "expiry_date": "2027-01-01"
            }
        )

        self.assertEqual(findings[0]["result"], PASS)

    def test_date_order_fail(self):
        rule = self.make_rule([
            {
                "field": "manufacture_date",
                "type": "DATE_ORDER",
                "compare_field": "expiry_date",
                "operator": "before"
            }
        ])

        findings = evaluate_rule(
            rule,
            {
                "manufacture_date": "2027-01-01",
                "expiry_date": "2026-01-01"
            }
        )

        self.assertEqual(findings[0]["result"], FAIL)

    def test_applicability_not_met(self):
        conditions = [
            {
                "field": "is_imported",
                "operator": "is_true"
            }
        ]

        result = check_conditions(
            conditions,
            {"is_imported": False}
        )

        self.assertEqual(result, NOT_APPLICABLE)

    def test_missing_applicability_data_requires_review(self):
        conditions = [
            {
                "field": "is_imported",
                "operator": "is_true"
            }
        ]

        result = check_conditions(conditions, {})

        self.assertEqual(result, NEEDS_REVIEW)

    def test_unsupported_check_requires_review(self):
        rule = self.make_rule([
            {
                "field": "some_field",
                "type": "UNKNOWN_CHECK"
            }
        ])

        findings = evaluate_rule(
            rule, {"some_field": "value"}
        )

        self.assertEqual(findings[0]["result"], NEEDS_REVIEW)

    def test_aggregation_prioritizes_failure(self):
        findings = [
            {"result": PASS},
            {"result": FAIL},
            {"result": NEEDS_REVIEW}
        ]

        self.assertEqual(
            aggregate_findings(findings),
            "non_compliant"
        )

    def test_aggregation_preserves_uncertainty(self):
        findings = [
            {"result": PASS},
            {"result": NEEDS_REVIEW}
        ]

        self.assertEqual(
            aggregate_findings(findings),
            NEEDS_REVIEW
        )


if __name__ == "__main__":
    unittest.main()
