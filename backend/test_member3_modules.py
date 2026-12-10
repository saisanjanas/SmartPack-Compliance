
import unittest
from datetime import date, timedelta
from unittest.mock import patch

from app.services.field_extractor import extract_product_fields
from app.services.expiry_checker import check_expiry
from app.services.compliance_engine import (
    check_compliance,
    assess_field_completeness
)
from app.services.gemini_explainer import explain_finding
from app.services.notification_scheduler import generate_expiry_notifications


class TestMember3Modules(unittest.TestCase):

    def test_ocr_field_extraction(self):
        text = """
        Product: Mango Juice
        Net Quantity: 1 L
        MRP: Rs. 100
        Best Before: 6 Months
        Customer Care: 1800123456
        Manufactured by: ABC Foods, Kolkata
        """

        result = extract_product_fields(text)
        fields = result["extracted_fields"]

        self.assertIn("product_name", fields)
        self.assertIn("mrp", fields)
        self.assertIn("net_quantity", fields)
        self.assertIn("date_marking", fields)
        self.assertIn("consumer_care", fields)
        self.assertIn("manufacturer_details", fields)

    def test_empty_ocr_text(self):
        result = extract_product_fields("")
        self.assertTrue(result["review_required"])
        self.assertEqual(result["extracted_fields"], {})

    def test_expired_product(self):
        expiry = (date.today() - timedelta(days=5)).isoformat()
        result = check_expiry(expiry)
        self.assertEqual(result["status"], "expired")

    def test_product_expires_today(self):
        result = check_expiry(date.today().isoformat())
        self.assertEqual(result["status"], "expires_today")

    def test_product_expiring_soon(self):
        expiry = (date.today() + timedelta(days=10)).isoformat()
        result = check_expiry(expiry)
        self.assertEqual(result["status"], "expiring_soon")

    def test_product_not_near_expiry(self):
        expiry = (date.today() + timedelta(days=60)).isoformat()
        result = check_expiry(expiry)
        self.assertEqual(result["status"], "safe")

    def test_missing_expiry_date(self):
        result = check_expiry(None)
        self.assertEqual(result["status"], "needs_review")

    def test_no_verified_rules(self):
        with patch(
            "app.services.compliance_engine.get_verified_rules",
            return_value=[]
        ):
            result = check_compliance({"mrp": "Rs. 100"})

        self.assertEqual(result["compliance_status"], "needs_review")
        self.assertEqual(result["total_rules_checked"], 0)

    def test_gemini_fallback(self):
        finding = {
            "rule_id": "R6_05",
            "result": "needs_review"
        }

        with patch.dict("os.environ", {}, clear=True):
            result = explain_finding(finding)

        self.assertEqual(result["explanation_source"], "fallback")
        self.assertEqual(
            result["compliance_result"], "needs_review"
        )
    
    def test_preliminary_field_assessment(self):
        product_data = {
            "manufacturer_details": "ABC Foods, Kolkata",
            "product_name": "Mango Juice",
            "net_quantity": "1 L",
            "date_marking": "Best Before: 6 Months",
            "mrp": "Rs. 100",
            "consumer_care": "1800123456"
        }

        result = assess_field_completeness(product_data)

        self.assertEqual(result["total_research_rules"], 7)
        self.assertEqual(result["fields_detected"], 6)
        self.assertEqual(result["fields_not_detected"], 1)

        for item in result["results"]:
            self.assertEqual(item["result"], "needs_review")
    

    
    def test_expiry_notification_scheduler(self):
        from datetime import date, timedelta
        from app.services.notification_scheduler import generate_expiry_notifications

        today = date(2026, 12, 10)

        products = [
            {
                "product_id": "P001",
                "product_name": "Product A",
                "expiry_date": (today + timedelta(days=30)).isoformat(),
            },
            {
                "product_id": "P002",
                "product_name": "Product B",
                "expiry_date": (today + timedelta(days=7)).isoformat(),
            },
            {
                "product_id": "P003",
                "product_name": "Product C",
                "expiry_date": (today - timedelta(days=1)).isoformat(),
            },
        ]

        result = generate_expiry_notifications(
            products,
            today=today,
        )

        self.assertEqual(len(result), 3)
        self.assertEqual(result[0]["product_id"], "P001")
        self.assertEqual(result[1]["product_id"], "P002")
        self.assertEqual(result[2]["product_id"], "P003")




if __name__ == "__main__":
    unittest.main(verbosity=2)
