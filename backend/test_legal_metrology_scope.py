
import unittest

from app.services.legal_metrology_scope import (
    APPLICABLE,
    NOT_APPLICABLE,
    NEEDS_REVIEW,
    evaluate_legal_metrology_scope,
)


class TestLegalMetrologyScope(unittest.TestCase):

    def test_normal_retail_package_is_applicable(self):
        result = evaluate_legal_metrology_scope({
            "package_quantity": 1,
            "package_unit": "kg",
            "commodity_category": "FOOD",
            "package_type": "PACKET",
            "buyer_type": "RETAIL",
        })

        self.assertEqual(result["status"], APPLICABLE)

    def test_package_above_25kg_is_excluded(self):
        result = evaluate_legal_metrology_scope({
            "package_quantity": 30,
            "package_unit": "kg",
            "commodity_category": "OTHER",
            "package_type": "BAG",
            "buyer_type": "RETAIL",
        })

        self.assertEqual(result["status"], NOT_APPLICABLE)
        self.assertEqual(
            result["exclusion_id"],
            "LM_SCOPE_QUANTITY_OVER_25"
        )

    def test_package_exactly_25kg_is_not_excluded(self):
        result = evaluate_legal_metrology_scope({
            "package_quantity": 25,
            "package_unit": "kg",
            "buyer_type": "RETAIL",
        })

        self.assertEqual(result["status"], APPLICABLE)

    def test_cement_bag_of_30kg_is_not_excluded(self):
        result = evaluate_legal_metrology_scope({
            "package_quantity": 30,
            "package_unit": "kg",
            "commodity_category": "CEMENT",
            "package_type": "BAG",
            "buyer_type": "RETAIL",
        })

        self.assertEqual(result["status"], APPLICABLE)

    def test_cement_bag_above_50kg_is_excluded(self):
        result = evaluate_legal_metrology_scope({
            "package_quantity": 55,
            "package_unit": "kg",
            "commodity_category": "CEMENT",
            "package_type": "BAG",
            "buyer_type": "RETAIL",
        })

        self.assertEqual(result["status"], NOT_APPLICABLE)
        self.assertEqual(
            result["exclusion_id"],
            "LM_SCOPE_SPECIFIED_BAGS_OVER_50"
        )

    def test_package_above_25_litres_is_excluded(self):
        result = evaluate_legal_metrology_scope({
            "package_quantity": 26,
            "package_unit": "litre",
            "buyer_type": "RETAIL",
        })

        self.assertEqual(result["status"], NOT_APPLICABLE)

    def test_industrial_consumer_exclusion(self):
        result = evaluate_legal_metrology_scope({
            "package_quantity": 10,
            "package_unit": "kg",
            "buyer_type": "INDUSTRIAL",
            "purchased_directly_from_manufacturer": True,
            "intended_for_buyer_use": True,
        })

        self.assertEqual(result["status"], NOT_APPLICABLE)
        self.assertEqual(
            result["exclusion_id"],
            "LM_SCOPE_INDUSTRIAL_CONSUMER"
        )

    def test_industrial_purchase_not_direct_from_manufacturer(self):
        result = evaluate_legal_metrology_scope({
            "package_quantity": 10,
            "package_unit": "kg",
            "buyer_type": "INDUSTRIAL",
            "purchased_directly_from_manufacturer": False,
            "intended_for_buyer_use": True,
        })

        self.assertEqual(result["status"], APPLICABLE)

    def test_missing_buyer_category_needs_review(self):
        result = evaluate_legal_metrology_scope({
            "package_quantity": 5,
            "package_unit": "kg",
        })

        self.assertEqual(result["status"], NEEDS_REVIEW)

    def test_missing_quantity_needs_review(self):
        result = evaluate_legal_metrology_scope({
            "package_unit": "kg",
            "buyer_type": "RETAIL",
        })

        self.assertEqual(result["status"], NEEDS_REVIEW)

    def test_invalid_unit_needs_review(self):
        result = evaluate_legal_metrology_scope({
            "package_quantity": 5,
            "package_unit": "unknown",
            "buyer_type": "RETAIL",
        })

        self.assertEqual(result["status"], NEEDS_REVIEW)


if __name__ == "__main__":
    unittest.main()
