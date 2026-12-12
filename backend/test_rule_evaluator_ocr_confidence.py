import unittest

from app.services.rule_evaluator import (
    FAIL,
    NEEDS_REVIEW,
    evaluate_rule,
)


class TestRuleEvaluatorOCRConfidence(unittest.TestCase):

    def make_rule(self, threshold=0.90):
        return {
            "rule_id": "TEST_OCR_CONFIDENCE",
            "version_id": "TEST_V1",
            "framework": "TEST",
            "requirement": "Test confidence gating",
            "verification_status": "VERIFIED",
            "applicability": {"conditions": []},
            "validation": {
                "method": "CHECKS",
                "checks": [{
                    "field": "mrp",
                    "type": "LM_MRP_FORMAT",
                    "confidence_field": "ocr_confidence.mrp",
                    "minimum_confidence": threshold,
                }]
            }
        }

    def evaluate(self, confidence, threshold=0.90):
        return evaluate_rule(
            self.make_rule(threshold),
            {
                "mrp": "MRP: not-a-price",
                "ocr_confidence": {"mrp": confidence},
            }
        )[0]["result"]

    def test_high_confidence_can_establish_structural_failure(self):
        self.assertEqual(self.evaluate(0.99), FAIL)

    def test_percentage_confidence_is_supported(self):
        self.assertEqual(self.evaluate(99), FAIL)

    def test_low_confidence_requires_review(self):
        self.assertEqual(self.evaluate(0.60), NEEDS_REVIEW)

    def test_missing_confidence_requires_review(self):
        result = evaluate_rule(
            self.make_rule(),
            {"mrp": "MRP: not-a-price", "ocr_confidence": {}}
        )[0]["result"]
        self.assertEqual(result, NEEDS_REVIEW)

    def test_confidence_over_100_requires_review(self):
        self.assertEqual(self.evaluate(101), NEEDS_REVIEW)

    def test_negative_confidence_requires_review(self):
        self.assertEqual(self.evaluate(-1), NEEDS_REVIEW)

    def test_boolean_confidence_requires_review(self):
        self.assertEqual(self.evaluate(True), NEEDS_REVIEW)

    def test_invalid_threshold_requires_review(self):
        self.assertEqual(self.evaluate(0.99, threshold=-0.1), NEEDS_REVIEW)

    def test_threshold_over_one_requires_review(self):
        self.assertEqual(self.evaluate(0.99, threshold=1.1), NEEDS_REVIEW)

    def test_boolean_threshold_requires_review(self):
        self.assertEqual(self.evaluate(0.99, threshold=True), NEEDS_REVIEW)

    def test_valid_value_is_not_changed_by_confidence(self):
        rule = self.make_rule()
        rule["validation"]["checks"][0]["field"] = "mrp"
        result = evaluate_rule(
            rule,
            {"mrp": "MRP: Rs. 100.00", "ocr_confidence": {"mrp": 0.10}}
        )[0]["result"]
        # A recognized positive MRP format remains a warning; confidence
        # gates malformed/missing OCR findings, not legal correctness.
        self.assertEqual(result, "warning")


if __name__ == "__main__":
    unittest.main()
