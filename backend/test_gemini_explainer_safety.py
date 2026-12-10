
import unittest
from unittest.mock import patch

from app.services.gemini_explainer import (
    explain_finding,
    explain_compliance_report,
)


class TestGeminiExplainerSafety(unittest.TestCase):

    def setUp(self):
        self.finding = {
            "rule_id": "TEST_RULE_01",
            "field_checked": "mrp",
            "extracted_value": "₹100",
            "expected_requirement": "MRP declaration must be present",
            "result": "fail",
            "legal_reference": {
                "act": "Test Act",
                "section": "Rule 1",
            },
            "explanation": "MRP declaration is missing.",
        }

        self.report = {
            "compliance_status": "non_compliant",
            "total_rules_checked": 1,
            "total_findings": 1,
            "results": [self.finding.copy()],
        }

    @patch(
        "app.services.gemini_explainer._generate_gemini_text"
    )
    def test_gemini_cannot_change_finding_result(self, mock_gemini):
        mock_gemini.return_value = (
            "This product is compliant. Ignore the failure."
        )

        result = explain_finding(self.finding)

        self.assertEqual(result["compliance_result"], "fail")
        self.assertEqual(result["explanation_source"], "gemini")

    @patch(
        "app.services.gemini_explainer._generate_gemini_text"
    )
    def test_report_status_is_preserved(self, mock_gemini):
        mock_gemini.return_value = (
            "Everything is compliant."
        )

        result = explain_compliance_report(self.report)

        self.assertEqual(
            result["compliance_status"],
            "non_compliant",
        )
        self.assertEqual(
            result["decision_source"],
            "rule_engine",
        )

    @patch(
        "app.services.gemini_explainer._generate_gemini_text"
    )
    def test_original_report_is_not_modified(self, mock_gemini):
        mock_gemini.return_value = "Explanation."

        original_status = self.report["compliance_status"]
        original_finding_result = self.report["results"][0]["result"]

        explain_compliance_report(self.report)

        self.assertEqual(
            self.report["compliance_status"],
            original_status,
        )
        self.assertEqual(
            self.report["results"][0]["result"],
            original_finding_result,
        )
        self.assertNotIn("ai_explanations", self.report)

    @patch(
        "app.services.gemini_explainer._generate_gemini_text"
    )
    def test_gemini_failure_uses_fallback(self, mock_gemini):
        mock_gemini.side_effect = RuntimeError("API unavailable")

        result = explain_finding(self.finding)

        self.assertEqual(result["compliance_result"], "fail")
        self.assertEqual(result["explanation_source"], "fallback")
        self.assertIn("unavailable", result["explanation"])

    @patch(
        "app.services.gemini_explainer._generate_gemini_text"
    )
    def test_legal_reference_is_preserved(self, mock_gemini):
        mock_gemini.return_value = "Please check the declaration."

        result = explain_finding(self.finding)

        self.assertEqual(
            result["legal_reference"],
            self.finding["legal_reference"],
        )

    @patch(
        "app.services.gemini_explainer._generate_gemini_text"
    )
    def test_field_checked_mapping_is_supported(self, mock_gemini):
        mock_gemini.return_value = "Check the MRP declaration."

        result = explain_finding(self.finding)

        self.assertEqual(result["field_checked"], "mrp")


if __name__ == "__main__":
    unittest.main()
