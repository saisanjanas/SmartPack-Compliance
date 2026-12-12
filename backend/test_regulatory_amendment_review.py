import unittest
from datetime import date, datetime
from app.services.regulatory_amendment_review import assess_amendment_review


def valid_record():
    return {
        "amendment_id": "FSSAI_LD_2026_11_06",
        "gazette_number": "673",
        "source_url": "https://fssai.gov.in/",
        "clause_reference": "Schedule I, paragraph (3)",
        "notification_date": "2026-11-06",
        "gazette_publication_date": "2026-11-09",
        "effective_date": "2028-07-01",
        "review_stage": "SOURCE_REVIEWED",
        "source_reviewed": True,
        "applicability_reviewed": False,
        "effective_date_verified": False,
        "automation_tested": False,
        "authorized_by_governance": False,
    }


class TestRegulatoryAmendmentReview(unittest.TestCase):
    def test_valid_future_amendment_is_scheduled(self):
        result = assess_amendment_review(valid_record(), date(2026, 12, 11))
        self.assertEqual(result["status"], "review_record_valid")
        self.assertEqual(result["timing"], "scheduled")
        self.assertFalse(result["automation_authorized"])

    def test_effective_date_reached_is_not_activation(self):
        result = assess_amendment_review(valid_record(), date(2028, 7, 1))
        self.assertEqual(result["timing"], "effective_date_reached")
        self.assertFalse(result["automation_authorized"])

    def test_non_mapping_requires_review(self):
        self.assertEqual(assess_amendment_review(None, date.today())["status"], "needs_review")

    def test_datetime_evaluation_rejected(self):
        self.assertEqual(assess_amendment_review(valid_record(), datetime.now())["status"], "needs_review")

    def test_missing_gazette_number_rejected(self):
        record = valid_record()
        record["gazette_number"] = " "
        self.assertEqual(assess_amendment_review(record, date.today())["status"], "needs_review")

    def test_unapproved_source_host_rejected(self):
        record = valid_record()
        record["source_url"] = "https://example.com/law.pdf"
        self.assertEqual(assess_amendment_review(record, date.today())["status"], "needs_review")

    def test_http_source_rejected(self):
        record = valid_record()
        record["source_url"] = "http://fssai.gov.in/law.pdf"
        self.assertEqual(assess_amendment_review(record, date.today())["status"], "needs_review")

    def test_non_iso_date_rejected(self):
        record = valid_record()
        record["effective_date"] = "01/07/2028"
        self.assertEqual(assess_amendment_review(record, date.today())["status"], "needs_review")

    def test_publication_before_notification_rejected(self):
        record = valid_record()
        record["gazette_publication_date"] = "2026-11-05"
        self.assertEqual(assess_amendment_review(record, date.today())["status"], "needs_review")

    def test_effective_date_before_publication_rejected(self):
        record = valid_record()
        record["effective_date"] = "2026-11-08"
        self.assertEqual(assess_amendment_review(record, date.today())["status"], "needs_review")

    def test_unknown_review_stage_rejected(self):
        record = valid_record()
        record["review_stage"] = "APPROVED"
        self.assertEqual(assess_amendment_review(record, date.today())["status"], "needs_review")

    def test_truthy_string_review_flag_rejected(self):
        record = valid_record()
        record["source_reviewed"] = "true"
        self.assertEqual(assess_amendment_review(record, date.today())["status"], "needs_review")

    def test_legal_verified_requires_applicability_and_date_review(self):
        record = valid_record()
        record["review_stage"] = "LEGAL_VERIFIED"
        self.assertEqual(assess_amendment_review(record, date.today())["status"], "needs_review")

    def test_automation_validated_requires_automation_tests(self):
        record = valid_record()
        record.update(review_stage="AUTOMATION_VALIDATED",
                      applicability_reviewed=True, effective_date_verified=True)
        self.assertEqual(assess_amendment_review(record, date.today())["status"], "needs_review")

    def test_enabled_requires_governance_approval(self):
        record = valid_record()
        record.update(review_stage="ENABLED", applicability_reviewed=True,
                      effective_date_verified=True, automation_tested=True)
        self.assertEqual(assess_amendment_review(record, date.today())["status"], "needs_review")

    def test_fully_reviewed_record_still_does_not_enable_automation(self):
        record = valid_record()
        record.update(review_stage="ENABLED", applicability_reviewed=True,
                      effective_date_verified=True, automation_tested=True,
                      authorized_by_governance=True)
        result = assess_amendment_review(record, date(2028, 7, 1))
        self.assertEqual(result["status"], "review_record_valid")
        self.assertFalse(result["automation_authorized"])


if __name__ == "__main__":
    unittest.main()
