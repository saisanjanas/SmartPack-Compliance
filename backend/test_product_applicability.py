import unittest
from datetime import date
from app.services.product_applicability import assess_product_applicability


class TestProductApplicabilityOrchestration(unittest.TestCase):
    def test_frameworks_reported_separately(self):
        result = assess_product_applicability({
            "package_quantity": 1, "package_unit": "kg", "buyer_type": "RETAIL",
            "food_category": "Infant nutrition products", "is_infant_nutrition": True
        })
        self.assertEqual(result["assessment_type"], "PRODUCT_APPLICABILITY_ONLY")
        self.assertEqual(result["overall_compliance_status"], "not_evaluated")
        self.assertEqual(result["legal_metrology_chapter_ii_scope"]["status"], "APPLICABLE")
        self.assertEqual(result["fssai_infant_nutrition_exemption"]["exemption_status"], "not_evaluated")

    def test_fssai_exemption_does_not_override_lm_scope(self):
        rule = {
            "rule_id": "FSSAI_LD_5_3_B_IV_INFANT_NUTRITION",
            "verification_status": "VERIFIED", "automation_status": "ENABLED",
            "effective_period": {"effective_from": "2027-07-01", "effective_until": None, "legal_status": "SCHEDULED"}
        }
        result = assess_product_applicability({
            "package_quantity": 1, "package_unit": "kg", "buyer_type": "RETAIL",
            "food_category": "Infant nutrition products", "is_infant_nutrition": True
        }, rule, date(2027, 7, 1))
        self.assertEqual(result["legal_metrology_chapter_ii_scope"]["status"], "APPLICABLE")
        self.assertEqual(result["fssai_infant_nutrition_exemption"]["exemption_status"], "exemption_applies")
        self.assertEqual(result["overall_compliance_status"], "not_evaluated")

    def test_scope_uncertainty_is_preserved(self):
        result = assess_product_applicability({"package_quantity": 2, "package_unit": "kg"})
        self.assertEqual(result["legal_metrology_chapter_ii_scope"]["status"], "NEEDS_REVIEW")
        self.assertTrue(result["review_required"])

    def test_invalid_product_input_is_reviewed_not_crashed(self):
        result = assess_product_applicability(None)
        self.assertEqual(result["overall_compliance_status"], "not_evaluated")
        self.assertTrue(result["review_required"])

    def test_rule_automation_not_changed_by_assessment(self):
        rule = {
            "rule_id": "FSSAI_LD_5_3_B_IV_INFANT_NUTRITION",
            "verification_status": "PENDING_LEGAL_REVIEW", "automation_status": "DISABLED",
            "effective_period": {"effective_from": "2027-07-01", "legal_status": "SCHEDULED"}
        }
        result = assess_product_applicability({
            "package_quantity": 1, "package_unit": "kg", "buyer_type": "RETAIL",
            "food_category": "Infant nutrition products", "is_infant_nutrition": True
        }, rule, date(2027, 7, 1))
        self.assertEqual(result["fssai_infant_nutrition_exemption"]["exemption_status"], "not_authorized")
        self.assertEqual(rule["automation_status"], "DISABLED")


if __name__ == "__main__":
    unittest.main()
