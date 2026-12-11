
import unittest

from app.services.rule_evaluator import (
    WARNING,
    FAIL,
    NEEDS_REVIEW,
    validate_lm_mrp_format,
    validate_lm_net_quantity_format,
    validate_fssai_license_format,
    validate_fssai_nutrition_panel,
)
from app.services.rule_evaluator import (
    WARNING,
    FAIL,
    NEEDS_REVIEW,
    validate_lm_mrp_format,
    validate_lm_net_quantity_format,
    validate_fssai_license_format,
    validate_fssai_nutrition_panel,
    evaluate_rule,
)

class TestRegulatorySpecificValidators(unittest.TestCase):

    def test_valid_mrp_format(self):
        result = validate_lm_mrp_format(
            "₹250.00", {"_ocr_confidence": 0.99}
        )
        self.assertEqual(result[0], WARNING)

    def test_invalid_mrp_with_high_confidence(self):
        result = validate_lm_mrp_format(
            "not a price", {"_ocr_confidence": 0.99}
        )
        self.assertEqual(result[0], FAIL)

    def test_invalid_mrp_without_confidence(self):
        result = validate_lm_mrp_format(
            "not a price", {}
        )
        self.assertEqual(result[0], NEEDS_REVIEW)

    def test_valid_net_quantity(self):
        result = validate_lm_net_quantity_format(
            "500 g", {"_ocr_confidence": 0.99}
        )
        self.assertEqual(result[0], WARNING)

    def test_invalid_net_quantity(self):
        result = validate_lm_net_quantity_format(
            "unknown quantity", {"_ocr_confidence": 0.99}
        )
        self.assertEqual(result[0], FAIL)

    def test_valid_fssai_license_format(self):
        result = validate_fssai_license_format(
            "12345678901234", {"_ocr_confidence": 0.99}
        )
        self.assertEqual(result[0], WARNING)

    def test_invalid_fssai_license_format(self):
        result = validate_fssai_license_format(
            "12345", {"_ocr_confidence": 0.99}
        )
        self.assertEqual(result[0], FAIL)

    def test_fssai_license_low_confidence(self):
        result = validate_fssai_license_format(
            "12345", {"_ocr_confidence": 0.50}
        )
        self.assertEqual(result[0], NEEDS_REVIEW)

    def test_valid_nutrition_panel(self):
        panel = {
            "energy": 250,
            "protein": 5,
            "carbohydrates": 30,
            "sugars": 10,
            "added_sugars": 5,
            "fat": 8,
            "saturated_fat": 3,
            "trans_fat": 0,
            "sodium": 120,
        }
        check = {
            "required_nutrients": list(panel.keys()),
            "_ocr_confidence": 0.99,
        }

        result = validate_fssai_nutrition_panel(panel, check)
        self.assertEqual(result[0], WARNING)

    def test_missing_nutrition_configuration_requires_review(self):
        result = validate_fssai_nutrition_panel(
            {"energy": 100}, {"_ocr_confidence": 0.99}
        )
        self.assertEqual(result[0], NEEDS_REVIEW)

    
    def test_invalid_mrp_with_low_confidence(self):
        result = validate_lm_mrp_format(
            "not a price", {"_ocr_confidence": 0.50}
        )
        self.assertEqual(result[0], NEEDS_REVIEW)

    def test_invalid_net_quantity_with_low_confidence(self):
        result = validate_lm_net_quantity_format(
            "unknown quantity", {"_ocr_confidence": 0.50}
        )
        self.assertEqual(result[0], NEEDS_REVIEW)

    def test_missing_required_nutrient(self):
        result = validate_fssai_nutrition_panel(
            {"energy": 250},
            {
                "required_nutrients": ["energy", "protein"],
                "_ocr_confidence": 0.99,
            }
        )
        self.assertEqual(result[0], FAIL)

    def test_negative_nutrient_value(self):
        result = validate_fssai_nutrition_panel(
            {"energy": -10},
            {
                "required_nutrients": ["energy"],
                "_ocr_confidence": 0.99,
            }
        )
        self.assertEqual(result[0], FAIL)

    
    def test_mrp_validator_through_rule_engine(self):
        rule = {
            "rule_id": "TEST_LM_MRP",
            "validation": {
                "method": "CHECKS",
                "checks": [
                    {
                        "field": "mrp",
                        "type": "LM_MRP_FORMAT",
                        "confidence_field": "mrp_confidence",
                    }
                ],
            },
        }

        product = {
            "mrp": "₹250.00",
            "mrp_confidence": 0.99,
        }

        findings = evaluate_rule(rule, product)
        self.assertEqual(findings[0]["result"], WARNING)

    def test_net_quantity_validator_through_rule_engine(self):
        rule = {
            "rule_id": "TEST_LM_QUANTITY",
            "validation": {
                "method": "CHECKS",
                "checks": [
                    {
                        "field": "net_quantity",
                        "type": "LM_NET_QUANTITY_FORMAT",
                        "confidence_field": "quantity_confidence",
                    }
                ],
            },
        }

        product = {
            "net_quantity": "500 g",
            "quantity_confidence": 0.99,
        }

        findings = evaluate_rule(rule, product)
        self.assertEqual(findings[0]["result"], WARNING)

    def test_fssai_license_validator_through_rule_engine(self):
        rule = {
            "rule_id": "TEST_FSSAI_LICENSE",
            "validation": {
                "method": "CHECKS",
                "checks": [
                    {
                        "field": "fssai_license",
                        "type": "FSSAI_LICENSE_FORMAT",
                        "confidence_field": "license_confidence",
                    }
                ],
            },
        }

        product = {
            "fssai_license": "12345678901234",
            "license_confidence": 0.99,
        }

        findings = evaluate_rule(rule, product)
        self.assertEqual(findings[0]["result"], WARNING)

    def test_fssai_nutrition_validator_through_rule_engine(self):
        nutrients = {
            "energy": 250,
            "protein": 5,
            "carbohydrates": 30,
            "sugars": 10,
            "added_sugars": 5,
            "fat": 8,
            "saturated_fat": 3,
            "trans_fat": 0,
            "sodium": 120,
        }

        rule = {
            "rule_id": "TEST_FSSAI_NUTRITION",
            "validation": {
                "method": "CHECKS",
                "checks": [
                    {
                        "field": "nutrition",
                        "type": "FSSAI_NUTRITION_PANEL",
                        "confidence_field": "nutrition_confidence",
                        "required_nutrients": list(nutrients.keys()),
                    }
                ],
            },
        }

        product = {
            "nutrition": nutrients,
            "nutrition_confidence": 0.99,
        }

        findings = evaluate_rule(rule, product)
        self.assertEqual(findings[0]["result"], WARNING)




if __name__ == "__main__":
    unittest.main()
