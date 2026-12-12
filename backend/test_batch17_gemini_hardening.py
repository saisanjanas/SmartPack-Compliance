import os
import unittest
from unittest.mock import patch

from app.services import gemini_explainer as g


class TestBatch17GeminiHardening(unittest.TestCase):
    def setUp(self):
        self.finding = {
            "rule_id": "TEST-01", "field_checked": "mrp",
            "extracted_value": "₹100", "expected_requirement": "MRP declaration",
            "result": "fail", "legal_reference": "Test Rule 6",
            "explanation": "MRP evidence needs checking", "confidence": 0.92,
        }

    def test_timeout_default(self):
        with patch.dict(os.environ, {"GEMINI_TIMEOUT_MS": "bad"}):
            self.assertEqual(g._timeout_ms(), 15000)

    def test_timeout_lower_bound(self):
        with patch.dict(os.environ, {"GEMINI_TIMEOUT_MS": "999"}):
            self.assertEqual(g._timeout_ms(), 15000)

    def test_timeout_upper_bound(self):
        with patch.dict(os.environ, {"GEMINI_TIMEOUT_MS": "120001"}):
            self.assertEqual(g._timeout_ms(), 15000)

    def test_timeout_accepts_boundary(self):
        with patch.dict(os.environ, {"GEMINI_TIMEOUT_MS": "120000"}):
            self.assertEqual(g._timeout_ms(), 120000)

    def test_safe_text_bounds_length(self):
        self.assertEqual(len(g._safe_text("x" * 5000)), 2000)

    def test_safe_text_serializes_mapping(self):
        self.assertIn('"a": 1', g._safe_text({"a": 1}))

    def test_safe_text_removes_control_characters(self):
        self.assertNotIn("\x00", g._safe_text("a\x00b"))

    def test_validator_rejects_empty_output(self):
        with self.assertRaises(ValueError):
            g._validate_explanation("  ")

    def test_validator_caps_output(self):
        self.assertEqual(len(g._validate_explanation("x" * 5000)), 4000)

    def test_validator_rejects_non_string(self):
        with self.assertRaises(ValueError):
            g._validate_explanation({"text": "no"})

    def test_finding_requires_mapping(self):
        with self.assertRaises(TypeError):
            g.explain_finding("not a finding")

    @patch("app.services.gemini_explainer._generate_gemini_text", return_value="Check the printed MRP.")
    def test_original_result_is_preserved(self, _):
        self.assertEqual(g.explain_finding(self.finding)["compliance_result"], "fail")

    @patch("app.services.gemini_explainer._generate_gemini_text", return_value="This is compliant.")
    def test_model_text_does_not_replace_decision(self, _):
        result = g.explain_finding(self.finding)
        self.assertEqual(result["compliance_result"], "fail")
        self.assertEqual(result["explanation"], "This is compliant.")

    @patch("app.services.gemini_explainer._generate_gemini_text", return_value="Please review manually.")
    def test_legal_reference_is_preserved(self, _):
        self.assertEqual(g.explain_finding(self.finding)["legal_reference"], "Test Rule 6")

    @patch("app.services.gemini_explainer._generate_gemini_text", side_effect=RuntimeError("offline"))
    def test_failure_uses_fallback(self, _):
        result = g.explain_finding(self.finding)
        self.assertEqual(result["explanation_source"], "fallback")
        self.assertIn("unavailable", result["explanation"])

    @patch.dict(os.environ, {}, clear=True)
    @patch("app.services.gemini_explainer._generate_gemini_text", return_value=None)
    def test_missing_key_path_uses_fallback(self, _):
        self.assertEqual(g.explain_finding(self.finding)["explanation_source"], "fallback")

    def test_report_requires_mapping(self):
        with self.assertRaises(TypeError):
            g.explain_compliance_report([])

    @patch("app.services.gemini_explainer._generate_gemini_text", return_value="Summary.")
    def test_report_status_preserved(self, _):
        report = {"compliance_status": "non_compliant", "results": [self.finding]}
        output = g.explain_compliance_report(report)
        self.assertEqual(output["compliance_status"], "non_compliant")
        self.assertEqual(output["decision_source"], "rule_engine")

    @patch("app.services.gemini_explainer._generate_gemini_text", return_value="Summary.")
    def test_report_does_not_mutate_input(self, _):
        report = {"compliance_status": "needs_review", "results": [self.finding.copy()]}
        before = repr(report)
        g.explain_compliance_report(report)
        self.assertEqual(repr(report), before)

    @patch("app.services.gemini_explainer._generate_gemini_text", return_value="Summary.")
    def test_report_caps_explained_findings(self, _):
        report = {"compliance_status": "needs_review", "results": [self.finding] * 105}
        output = g.explain_compliance_report(report)
        self.assertEqual(output["ai_explanations"]["explained_findings_count"], 100)
        self.assertEqual(output["ai_explanations"]["omitted_findings_count"], 5)

    def test_prompt_treats_context_as_data(self):
        context = g._finding_context(self.finding)
        prompt = g._finding_prompt(context)
        self.assertIn("untrusted evidence data", prompt)
        self.assertIn("must not be changed", prompt)


if __name__ == "__main__":
    unittest.main()
