import unittest
from datetime import date, datetime
from app.services.fssai_exemption_evaluator import evaluate_infant_nutrition_exemption


class TestFSSAIExemptionHardening(unittest.TestCase):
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
        self.product = {"food_category": "Infant nutrition products", "is_infant_nutrition": True}

    def test_datetime_evaluation_date_rejected(self):
        self.assertEqual(evaluate_infant_nutrition_exemption(
            self.rule, self.product, datetime(2027, 7, 1)
        )["exemption_status"], "needs_review")

    def test_non_string_category_rejected(self):
        for value in ([], {}, 123, True):
            with self.subTest(value=value):
                self.product["food_category"] = value
                self.assertEqual(evaluate_infant_nutrition_exemption(
                    self.rule, self.product, date(2027, 7, 1)
                )["exemption_status"], "needs_review")

    def test_blank_category_rejected(self):
        self.product["food_category"] = "  "
        self.assertEqual(evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )["exemption_status"], "needs_review")

    def test_truthy_string_classification_rejected(self):
        self.product["is_infant_nutrition"] = "true"
        self.assertEqual(evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )["exemption_status"], "needs_review")

    def test_integer_classification_rejected(self):
        self.product["is_infant_nutrition"] = 1
        self.assertEqual(evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )["exemption_status"], "needs_review")

    def test_malformed_effective_period_rejected(self):
        self.rule["effective_period"] = []
        self.assertEqual(evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )["exemption_status"], "needs_review")

    def test_invalid_end_date_rejected(self):
        self.rule["effective_period"]["effective_until"] = "not-a-date"
        self.assertEqual(evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )["exemption_status"], "needs_review")

    def test_expired_rule_not_authorized(self):
        self.rule["effective_period"]["effective_until"] = "2027-06-30"
        self.assertEqual(evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )["exemption_status"], "not_authorized")

    def test_rule_not_effective_on_previous_day(self):
        self.assertEqual(evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 6, 30)
        )["exemption_status"], "not_yet_effective")

    def test_valid_scheduled_rule_only_applies_on_effective_date(self):
        result = evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )
        self.assertEqual(result["exemption_status"], "exemption_applies")
        self.assertNotIn("compliance_status", result)

    def test_false_classification_does_not_apply(self):
        self.product["is_infant_nutrition"] = False
        self.assertEqual(evaluate_infant_nutrition_exemption(
            self.rule, self.product, date(2027, 7, 1)
        )["exemption_status"], "does_not_apply")


if __name__ == "__main__":
    unittest.main()
