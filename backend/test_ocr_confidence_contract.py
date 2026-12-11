import unittest

from app.services.field_extractor import (
    extract_product_fields,
    normalize_ocr_confidence,
)


class TestOCRConfidenceContract(unittest.TestCase):

    def test_fraction_confidence_is_preserved(self):
        result = extract_product_fields(
            "MRP: Rs. 100.00",
            {"mrp": 0.96},
        )
        self.assertEqual(result["ocr_confidence"]["mrp"], 0.96)
        self.assertEqual(result["field_metadata"]["mrp"]["confidence_level"], "HIGH")

    def test_percentage_confidence_is_normalized(self):
        result = extract_product_fields(
            "MRP: Rs. 100.00",
            {"mrp": 94},
        )
        self.assertEqual(result["ocr_confidence"]["mrp"], 0.94)

    def test_percent_string_is_normalized(self):
        self.assertEqual(normalize_ocr_confidence("87%"), 0.87)

    def test_low_confidence_is_labelled_low(self):
        result = extract_product_fields(
            "MRP: Rs. 100.00",
            {"mrp": 0.42},
        )
        self.assertEqual(result["field_metadata"]["mrp"]["confidence_level"], "LOW")

    def test_missing_confidence_is_unknown(self):
        result = extract_product_fields("MRP: Rs. 100.00")
        self.assertEqual(result["field_metadata"]["mrp"]["confidence_level"], "UNKNOWN")
        self.assertNotIn("mrp", result["ocr_confidence"])

    def test_invalid_confidence_is_not_forwarded(self):
        result = extract_product_fields(
            "MRP: Rs. 100.00",
            {"mrp": 101},
        )
        self.assertNotIn("mrp", result["ocr_confidence"])
        self.assertEqual(len(result["confidence_issues"]), 1)

    def test_negative_confidence_is_rejected(self):
        self.assertIsNone(normalize_ocr_confidence(-0.1))

    def test_boolean_confidence_is_rejected(self):
        self.assertIsNone(normalize_ocr_confidence(True))

    def test_non_finite_confidence_is_rejected(self):
        self.assertIsNone(normalize_ocr_confidence(float("nan")))

    def test_undetected_field_confidence_is_not_added(self):
        result = extract_product_fields(
            "MRP: Rs. 100.00",
            {"net_quantity": 0.99},
        )
        self.assertNotIn("net_quantity", result["ocr_confidence"])

    def test_metadata_never_removes_manual_review(self):
        result = extract_product_fields(
            "MRP: Rs. 100.00",
            {"mrp": 0.999},
        )
        self.assertTrue(result["review_required"])
        self.assertTrue(result["field_metadata"]["mrp"]["review_required"])

    def test_empty_ocr_returns_confidence_contract(self):
        result = extract_product_fields("")
        self.assertEqual(result["ocr_confidence"], {})
        self.assertEqual(result["field_metadata"], {})
        self.assertTrue(result["review_required"])


if __name__ == "__main__":
    unittest.main()
