import unittest
from unittest.mock import patch

from app.services import compliance_engine as ce


class TestComplianceReadinessReporting(unittest.TestCase):

    @patch.object(ce, "get_verified_rules", return_value=[])
    def test_zero_usable_rules_is_explicitly_reported(self, _mock_rules):
        report = ce.check_compliance({"product_name": "Mango Juice"})

        self.assertEqual(report["compliance_status"], "needs_review")
        self.assertEqual(report["evaluation_state"], "NO_USABLE_RULES")
        self.assertTrue(report["review_required"])
        self.assertEqual(report["total_rules_available"], 0)
        self.assertEqual(report["total_rules_checked"], 0)
        self.assertIn("did not perform a legal compliance check", report["message"])
        self.assertEqual(report["results"], [])

    @patch.object(ce, "get_verified_rules", return_value=[])
    @patch.object(ce, "explain_compliance_report")
    def test_gemini_cannot_remove_no_rules_warning(
        self, mock_explainer, _mock_rules
    ):
        mock_explainer.return_value = {
            "compliance_status": "compliant",
            "message": "Everything passed.",
            "evaluation_state": "EVALUATED",
            "review_required": False,
            "total_rules_available": 99,
            "results": [],
        }

        report = ce.check_compliance_with_explanations(
            {"product_name": "Mango Juice"}
        )

        self.assertEqual(report["compliance_status"], "needs_review")
        self.assertEqual(report["evaluation_state"], "NO_USABLE_RULES")
        self.assertTrue(report["review_required"])
        self.assertEqual(report["total_rules_available"], 0)
        self.assertIn("did not perform a legal compliance check", report["message"])


if __name__ == "__main__":
    unittest.main()
