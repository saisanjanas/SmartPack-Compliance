
import unittest

from app.services.field_extractor import (
    extract_product_fields,
    parse_package_quantity,
)


class TestFieldExtractor(unittest.TestCase):

    def test_extract_product_name(self):
        result = extract_product_fields(
            "Product: Mango Juice"
        )

        self.assertEqual(
            result["extracted_fields"]["product_name"],
            "Product: Mango Juice"
        )

    def test_extract_mrp(self):
        result = extract_product_fields(
            "MRP: Rs. 100.00"
        )

        self.assertIn(
            "mrp",
            result["extracted_fields"]
        )

    def test_extract_500_grams(self):
        result = extract_product_fields(
            "Net Weight: 500 g"
        )

        fields = result["extracted_fields"]

        self.assertEqual(fields["package_quantity"], 500.0)
        self.assertEqual(fields["package_unit"], "g")

    def test_extract_one_litre(self):
        result = extract_product_fields(
            "Net Quantity: 1 L"
        )

        fields = result["extracted_fields"]

        self.assertEqual(fields["package_quantity"], 1.0)
        self.assertEqual(fields["package_unit"], "l")

    def test_extract_millilitres(self):
        result = extract_product_fields(
            "Net Quantity: 750 ml"
        )

        fields = result["extracted_fields"]

        self.assertEqual(fields["package_quantity"], 750.0)
        self.assertEqual(fields["package_unit"], "ml")

    def test_extract_kilograms(self):
        result = extract_product_fields(
            "Net Weight: 2 kg"
        )

        fields = result["extracted_fields"]

        self.assertEqual(fields["package_quantity"], 2.0)
        self.assertEqual(fields["package_unit"], "kg")

    def test_decimal_quantity(self):
        quantity, unit = parse_package_quantity(
            "Net Quantity: 1.5 kg"
        )

        self.assertEqual(quantity, 1.5)
        self.assertEqual(unit, "kg")

    def test_comma_separated_quantity(self):
        quantity, unit = parse_package_quantity(
            "Net Quantity: 1,000 g"
        )

        self.assertEqual(quantity, 1000.0)
        self.assertEqual(unit, "g")

    def test_zero_quantity_rejected(self):
        quantity, unit = parse_package_quantity(
            "Net Quantity: 0 kg"
        )

        self.assertIsNone(quantity)
        self.assertIsNone(unit)

    def test_missing_quantity_returns_none(self):
        quantity, unit = parse_package_quantity(
            "Quantity not available"
        )

        self.assertIsNone(quantity)
        self.assertIsNone(unit)

    def test_empty_ocr_requires_review(self):
        result = extract_product_fields("")

        self.assertTrue(result["review_required"])
        self.assertEqual(result["extracted_fields"], {})

    def test_non_string_ocr_requires_review(self):
        result = extract_product_fields(None)

        self.assertTrue(result["review_required"])
        self.assertEqual(result["extracted_fields"], {})

    def test_missing_net_quantity_has_no_structured_quantity(self):
        result = extract_product_fields(
            "Product: Rice\nMRP: Rs. 100"
        )

        fields = result["extracted_fields"]

        self.assertNotIn("package_quantity", fields)
        self.assertNotIn("package_unit", fields)


if __name__ == "__main__":
    unittest.main()
