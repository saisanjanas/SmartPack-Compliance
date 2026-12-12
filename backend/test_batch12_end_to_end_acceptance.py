import unittest
from unittest.mock import patch

from app.services.member3_pipeline import run_member3_pipeline
from app.services.member3_readiness_audit import build_member3_readiness_report


SAMPLE_OCR = """ABC FOODS PRIVATE LIMITED
Manufactured by: ABC Foods, Kolkata
Product: Mango Juice
Net Quantity: 1 L
MRP: Rs. 100.00
Best Before: 6 Months
Customer Care: 1800123456
"""


class Batch12PipelineAcceptanceTests(unittest.TestCase):
    def test_end_to_end_pipeline_keeps_no_usable_rules_under_review(self):
        result = run_member3_pipeline(SAMPLE_OCR, include_ai_explanations=False)
        self.assertEqual(result["pipeline_status"], "needs_review")
        self.assertEqual(result["decision_source"], "rule_engine")
        self.assertTrue(result["review_required"])
        self.assertEqual(result["compliance_report"]["evaluation_state"], "NO_USABLE_RULES")
        self.assertIsInstance(result["extraction"]["extracted_fields"], dict)
        self.assertEqual(result["admin_view"]["compliance_status"], "needs_review")

    def test_empty_ocr_fails_closed(self):
        result = run_member3_pipeline("   ")
        self.assertEqual(result["pipeline_status"], "needs_review")
        self.assertEqual(result["compliance_report"]["evaluation_state"], "INVALID_INPUT")
        self.assertTrue(result["review_required"])

    def test_extraction_failure_fails_closed(self):
        with patch("app.services.member3_pipeline.extract_product_fields", side_effect=RuntimeError("broken OCR adapter")):
            result = run_member3_pipeline(SAMPLE_OCR, include_ai_explanations=False)
        self.assertEqual(result["pipeline_status"], "needs_review")
        self.assertTrue(result["stage_errors"])
        self.assertEqual(result["decision_source"], "rule_engine")

    def test_compliance_engine_failure_fails_closed(self):
        with patch("app.services.member3_pipeline.check_compliance", side_effect=RuntimeError("engine failure")):
            result = run_member3_pipeline(SAMPLE_OCR, include_ai_explanations=False)
        self.assertEqual(result["pipeline_status"], "needs_review")
        self.assertEqual(result["compliance_report"]["evaluation_state"], "ENGINE_ERROR")
        self.assertTrue(result["review_required"])

    def test_ai_cannot_change_engine_decision(self):
        fake_engine_report = {
            "compliance_status": "non_compliant",
            "review_required": True,
            "total_rules_checked": 1,
            "total_findings": 1,
            "results": [{"rule_id": "TEST_RULE", "result": "fail", "field_checked": "mrp"}],
        }
        fake_ai_report = dict(fake_engine_report, compliance_status="compliant")
        with patch("app.services.member3_pipeline.check_compliance", return_value=fake_engine_report), \
             patch("app.services.member3_pipeline.explain_compliance_report", return_value=fake_ai_report):
            result = run_member3_pipeline(SAMPLE_OCR, include_ai_explanations=True)
        self.assertEqual(result["pipeline_status"], "non_compliant")
        self.assertEqual(result["compliance_report"]["compliance_status"], "non_compliant")
        self.assertEqual(result["decision_source"], "rule_engine")

    def test_readiness_audit_does_not_enable_unverified_rules(self):
        before = build_member3_readiness_report()
        self.assertTrue(before["catalogue_loaded"])
        self.assertFalse(before["production_legal_automation_ready"])
        self.assertTrue(before["blocked_rules"])


if __name__ == "__main__":
    unittest.main()
