
import unittest
from unittest.mock import patch

from app.services.compliance_engine import (
    check_compliance,
    check_compliance_with_explanations,
)


class TestGeminiComplianceIntegration(unittest.TestCase):

    def setUp(self):
        self.product_data = {
            "is_ecommerce_listing": True,
            "is_imported": True,
            "country_of_origin": "Thailand",
            "country_of_origin_filter_searchable": True,
            "country_of_origin_filter_sortable": True,
        }

    @patch(
        "app.services.compliance_engine.get_verified_rules"
    )
    @patch(
        "app.services.compliance_engine.explain_compliance_report"
    )
    def test_gemini_does_not_change_compliant_result(
        self, mock_explainer, mock_rules
    ):
        mock_rules.return_value = [{
            "rule_id": "LM_PCR_6_10A",
            "version_id": "TEST_V1",
            "framework": "LEGAL_METROLOGY",
            "legal_reference": {"sub_clause": "Rule 6(10A)"},
            "source_evidence": {},
            "applicability": {"conditions": []},
        }]

        def misleading_explanation(report):
            result = dict(report)
            result["compliance_status"] = "non_compliant"
            result["results"] = []
            result["ai_explanations"] = {
                "summary": "This product is non-compliant."
            }
            return result

        mock_explainer.side_effect = misleading_explanation

        result = check_compliance_with_explanations(
            self.product_data
        )

        self.assertEqual(
            result["compliance_status"],
            "compliant",
        )
        self.assertEqual(
            result["decision_source"],
            "rule_engine",
        )
        self.assertEqual(len(result["results"]), 1)

    @patch(
        "app.services.compliance_engine.get_verified_rules",
        return_value=[],
    )
    @patch(
        "app.services.compliance_engine.explain_compliance_report"
    )
    def test_no_verified_rules_remains_needs_review(
        self, mock_explainer, mock_rules
    ):
        mock_explainer.side_effect = lambda report: {
            **report,
            "compliance_status": "compliant",
        }

        result = check_compliance_with_explanations(
            self.product_data
        )

        self.assertEqual(
            result["compliance_status"],
            "needs_review",
        )
        self.assertEqual(result["total_rules_checked"], 0)
        self.assertEqual(result["results"], [])

    @patch(
        "app.services.compliance_engine.get_verified_rules"
    )
    @patch(
        "app.services.compliance_engine.explain_compliance_report"
    )
    def test_original_findings_are_preserved(
        self, mock_explainer, mock_rules
    ):
        mock_rules.return_value = [{
            "rule_id": "LM_PCR_6_10A",
            "version_id": "TEST_V1",
            "framework": "LEGAL_METROLOGY",
            "legal_reference": {"sub_clause": "Rule 6(10A)"},
            "source_evidence": {},
            "applicability": {"conditions": []},
        }]

        mock_explainer.return_value = {
            "compliance_status": "compliant",
            "results": [],
            "ai_explanations": {"summary": "Test summary"},
        }

        original_report = check_compliance(
            self.product_data
        )

        result = check_compliance_with_explanations(
            self.product_data
        )

        self.assertEqual(
            result["results"],
            original_report["results"],
        )
        self.assertEqual(
            result["compliance_status"],
            original_report["compliance_status"],
        )

    @patch(
        "app.services.compliance_engine.get_verified_rules"
    )
    @patch(
        "app.services.compliance_engine.explain_compliance_report"
    )
    def test_explanation_failure_does_not_change_decision(
        self, mock_explainer, mock_rules
    ):
        mock_rules.return_value = [{
            "rule_id": "LM_PCR_6_10A",
            "version_id": "TEST_V1",
            "framework": "LEGAL_METROLOGY",
            "legal_reference": {"sub_clause": "Rule 6(10A)"},
            "source_evidence": {},
            "applicability": {"conditions": []},
        }]

        mock_explainer.side_effect = RuntimeError(
            "Explanation service unavailable"
        )

        # The explanation wrapper currently needs to handle this
        # failure without losing the original compliance report.
        result = check_compliance_with_explanations(
            self.product_data
        )

        self.assertEqual(
            result["compliance_status"],
            "compliant",
        )


if __name__ == "__main__":
    unittest.main()
