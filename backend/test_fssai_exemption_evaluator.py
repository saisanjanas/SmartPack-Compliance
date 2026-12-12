import unittest
from datetime import date

from app.services.fssai_exemption_evaluator import (
    evaluate_infant_nutrition_exemption,
)


class TestFSSAIExemptionEvaluator(unittest.TestCase):

    def setUp(self):
        self.rule = {
            "rule_id": "FSSAI_LD_5_3_B_IV_INFANT_NUTRITION",
            "verification_status": "VERIFIED",
            "automation_status": "ENABLED",
            "effective_period": {
                "effective_from": "2027-07-01",
                "effective_until": None,
                "legal_status": "SCHEDULED",
            },
        }

        self.product = {
            "food_category": "Infant nutrition products",
            "is_infant_nutrition": True,
        }

    def test_exemption_not_effective_before_date(self):
        result = evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 6, 30)
        )
        self.assertEqual(
            result["exemption_status"], "not_yet_effective"
        )

    def test_exemption_applies_after_effective_date(self):
        result = evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )
        self.assertEqual(
            result["exemption_status"], "exemption_applies"
        )

    def test_pending_verification_blocks_exemption(self):
        self.rule["verification_status"] = "PENDING_LEGAL_REVIEW"
        result = evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )
        self.assertEqual(
            result["exemption_status"], "not_authorized"
        )

    def test_disabled_automation_blocks_exemption(self):
        self.rule["automation_status"] = "DISABLED"
        result = evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )
        self.assertEqual(
            result["exemption_status"], "not_authorized"
        )

    def test_non_infant_product_does_not_receive_exemption(self):
        self.product["is_infant_nutrition"] = False
        result = evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )
        self.assertEqual(
            result["exemption_status"], "does_not_apply"
        )

    def test_missing_classification_requires_review(self):
        self.product.pop("is_infant_nutrition")
        result = evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )
        self.assertEqual(
            result["exemption_status"], "needs_review"
        )


if __name__ == "__main__":
    unittest.main()