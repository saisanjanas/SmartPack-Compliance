import unittest
from datetime import date, datetime

from app.services.applicability_engine import (
    APPLICABLE, NOT_APPLICABLE, NEEDS_REVIEW, NOT_AUTHORIZED,
    NOT_YET_EFFECTIVE, EXPIRED, evaluate_conditions, evaluate_rule_applicability,
)


def make_rule():
    return {
        "rule_id": "TEST_RULE",
        "version_id": "TEST_RULE_V1",
        "verification_status": "VERIFIED",
        "automation_status": "ENABLED",
        "effective_period": {
            "effective_from": "2026-01-01",
            "effective_until": "2027-12-31",
            "legal_status": "IN_FORCE",
        },
        "applicability": {
            "scope_status": "VERIFIED",
            "product_categories": ["PACKAGED_FOOD"],
            "conditions": [
                {"field": "is_prepackaged", "operator": "is_true"}
            ],
            "exemptions": [],
        },
    }


class TestBatch20ApplicabilityEngine(unittest.TestCase):
    def test_all_explicit_conditions_satisfied(self):
        status, _ = evaluate_conditions(
            [{"field": "is_imported", "operator": "is_true"}],
            {"is_imported": True},
        )
        self.assertEqual(status, APPLICABLE)

    def test_explicit_false_condition_is_not_applicable(self):
        status, _ = evaluate_conditions(
            [{"field": "is_imported", "operator": "is_true"}],
            {"is_imported": False},
        )
        self.assertEqual(status, NOT_APPLICABLE)

    def test_missing_exists_fact_requires_review_not_exemption(self):
        status, _ = evaluate_conditions(
            [{"field": "listing_id", "operator": "exists"}], {}
        )
        self.assertEqual(status, NEEDS_REVIEW)

    def test_blank_exists_fact_requires_review(self):
        status, _ = evaluate_conditions(
            [{"field": "listing_id", "operator": "exists"}],
            {"listing_id": "  "},
        )
        self.assertEqual(status, NEEDS_REVIEW)

    def test_truthy_string_is_not_boolean(self):
        status, _ = evaluate_conditions(
            [{"field": "is_imported", "operator": "is_true"}],
            {"is_imported": "true"},
        )
        self.assertEqual(status, NEEDS_REVIEW)

    def test_missing_condition_fact_requires_review(self):
        status, _ = evaluate_conditions(
            [{"field": "is_imported", "operator": "is_true"}], {}
        )
        self.assertEqual(status, NEEDS_REVIEW)

    def test_category_exact_match_is_applicable(self):
        result = evaluate_rule_applicability(
            make_rule(),
            {"product_category": "packaged-food", "is_prepackaged": True},
            date(2026, 12, 1),
        )
        self.assertEqual(result["status"], APPLICABLE)

    def test_category_mismatch_is_not_applicable(self):
        result = evaluate_rule_applicability(
            make_rule(),
            {"product_category": "cosmetics", "is_prepackaged": True},
            date(2026, 12, 1),
        )
        self.assertEqual(result["status"], NOT_APPLICABLE)

    def test_missing_category_requires_review(self):
        result = evaluate_rule_applicability(
            make_rule(), {"is_prepackaged": True}, date(2026, 12, 1)
        )
        self.assertEqual(result["status"], NEEDS_REVIEW)

    def test_conflicting_category_fields_require_review(self):
        result = evaluate_rule_applicability(
            make_rule(),
            {
                "product_category": "PACKAGED_FOOD",
                "food_category": "INFANT_FORMULA",
                "is_prepackaged": True,
            },
            date(2026, 12, 1),
        )
        self.assertEqual(result["status"], NEEDS_REVIEW)

    def test_unverified_scope_blocks_rule(self):
        rule = make_rule()
        rule["applicability"]["scope_status"] = "PENDING_LEGAL_REVIEW"
        result = evaluate_rule_applicability(
            rule,
            {"product_category": "PACKAGED_FOOD", "is_prepackaged": True},
            date(2026, 12, 1),
        )
        self.assertEqual(result["status"], NEEDS_REVIEW)

    def test_disabled_automation_blocks_rule(self):
        rule = make_rule()
        rule["automation_status"] = "DISABLED"
        result = evaluate_rule_applicability(
            rule,
            {"product_category": "PACKAGED_FOOD", "is_prepackaged": True},
            date(2026, 12, 1),
        )
        self.assertEqual(result["status"], NOT_AUTHORIZED)

    def test_not_yet_effective_rule_is_not_applicable_yet(self):
        result = evaluate_rule_applicability(
            make_rule(),
            {"product_category": "PACKAGED_FOOD", "is_prepackaged": True},
            date(2025, 12, 31),
        )
        self.assertEqual(result["status"], NOT_YET_EFFECTIVE)

    def test_expired_rule_is_not_applied(self):
        result = evaluate_rule_applicability(
            make_rule(),
            {"product_category": "PACKAGED_FOOD", "is_prepackaged": True},
            date(2028, 1, 1),
        )
        self.assertEqual(result["status"], EXPIRED)

    def test_invalid_evaluation_date_requires_review(self):
        result = evaluate_rule_applicability(
            make_rule(),
            {"product_category": "PACKAGED_FOOD", "is_prepackaged": True},
            "not-a-date",
        )
        self.assertEqual(result["status"], NEEDS_REVIEW)

    def test_datetime_evaluation_date_requires_review(self):
        result = evaluate_rule_applicability(
            make_rule(),
            {"product_category": "PACKAGED_FOOD", "is_prepackaged": True},
            datetime(2026, 12, 1, 12),
        )
        self.assertEqual(result["status"], NEEDS_REVIEW)

    def test_structured_exemption_applies_without_mutation(self):
        rule = make_rule()
        rule["applicability"]["exemptions"] = [{
            "exemption_id": "EXEMPT_TEST",
            "reason": "Test-only structured exclusion.",
            "conditions": [{"field": "buyer_type", "operator": "equals", "value": "INDUSTRIAL"}],
        }]
        before = repr(rule)
        result = evaluate_rule_applicability(
            rule,
            {"product_category": "PACKAGED_FOOD", "is_prepackaged": True, "buyer_type": "INDUSTRIAL"},
            date(2026, 12, 1),
        )
        self.assertEqual(result["status"], NOT_APPLICABLE)
        self.assertEqual(result["exemption_id"], "EXEMPT_TEST")
        self.assertEqual(repr(rule), before)

    def test_descriptive_exemption_text_never_authorizes_exclusion(self):
        rule = make_rule()
        rule["applicability"]["exemptions"] = ["Industrial use exemption"]
        result = evaluate_rule_applicability(
            rule,
            {"product_category": "PACKAGED_FOOD", "is_prepackaged": True},
            date(2026, 12, 1),
        )
        self.assertEqual(result["status"], NEEDS_REVIEW)

    def test_invalid_effective_period_requires_review(self):
        rule = make_rule()
        rule["effective_period"]["effective_until"] = "bad-date"
        result = evaluate_rule_applicability(
            rule,
            {"product_category": "PACKAGED_FOOD", "is_prepackaged": True},
            date(2026, 12, 1),
        )
        self.assertEqual(result["status"], NEEDS_REVIEW)

    def test_false_condition_overrides_an_unrelated_missing_condition(self):
        status, _ = evaluate_conditions(
            [
                {"field": "unknown_flag", "operator": "exists"},
                {"field": "is_imported", "operator": "is_true"},
            ],
            {"is_imported": False},
        )
        self.assertEqual(status, NOT_APPLICABLE)

    def test_satisfied_exemption_overrides_another_unknown_exemption(self):
        rule = make_rule()
        rule["applicability"]["exemptions"] = [
            {
                "exemption_id": "EXEMPT_UNKNOWN",
                "reason": "First possible exemption.",
                "conditions": [{"field": "unknown_flag", "operator": "is_true"}],
            },
            {
                "exemption_id": "EXEMPT_MATCH",
                "reason": "Second possible exemption.",
                "conditions": [{"field": "buyer_type", "operator": "equals", "value": "INDUSTRIAL"}],
            },
        ]
        result = evaluate_rule_applicability(
            rule,
            {"product_category": "PACKAGED_FOOD", "is_prepackaged": True, "buyer_type": "INDUSTRIAL"},
            date(2026, 12, 1),
        )
        self.assertEqual(result["status"], NOT_APPLICABLE)
        self.assertEqual(result["exemption_id"], "EXEMPT_MATCH")

    def test_empty_rule_category_list_requires_review(self):
        rule = make_rule()
        rule["applicability"]["product_categories"] = []
        result = evaluate_rule_applicability(
            rule,
            {"product_category": "PACKAGED_FOOD", "is_prepackaged": True},
            date(2026, 12, 1),
        )
        self.assertEqual(result["status"], NEEDS_REVIEW)


if __name__ == "__main__":
    unittest.main()
