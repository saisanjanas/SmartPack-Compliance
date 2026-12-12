import copy
import unittest
from datetime import date
from app.services.regulatory_source_audit import audit_catalogue


class RegulatorySourceAuditTests(unittest.TestCase):
    def setUp(self):
        self.catalogue = {
            "catalogue_version": "test",
            "rules": [{
                "rule_id": "R1", "version_id": "R1_V1",
                "source_evidence": {"official_source": "https://fssai.gov.in/example.pdf", "page": 2, "notification_date": "2026-01-01"},
                "effective_period": {"effective_from": "2026-02-01", "effective_until": None, "legal_status": "SCHEDULED"},
                "verification_status": "PENDING_LEGAL_REVIEW", "automation_status": "DISABLED",
            }],
            "amendments": [{
                "amendment_id": "A1", "notification_number": "G.S.R. 1(E)",
                "notification_date": "2026-01-01", "effective_date": "2026-07-01",
                "official_source": "https://consumeraffairs.gov.in/a.pdf", "source_page": 2,
            }],
            "evidence_records": [{"evidence_id": "E1"}],
        }

    def test_complete_provenance_record_has_no_findings(self):
        result = audit_catalogue(self.catalogue, as_of="2026-01-15")
        self.assertEqual(result["summary"]["error_count"], 0)
        self.assertEqual(result["summary"]["warning_count"], 0)

    def test_audit_does_not_mutate_catalogue(self):
        original = copy.deepcopy(self.catalogue)
        audit_catalogue(self.catalogue, as_of="2026-01-15")
        self.assertEqual(self.catalogue, original)

    def test_missing_direct_official_url_is_warning(self):
        self.catalogue["rules"][0]["source_evidence"].pop("official_source")
        result = audit_catalogue(self.catalogue, as_of="2026-01-01")
        self.assertIn("RULE_OFFICIAL_URL_MISSING", [f["code"] for f in result["findings"]])
        self.assertEqual(result["summary"]["error_count"], 0)

    def test_unapproved_host_is_error(self):
        self.catalogue["rules"][0]["source_evidence"]["official_source"] = "https://example.com/law.pdf"
        result = audit_catalogue(self.catalogue, as_of="2026-01-01")
        self.assertIn("RULE_SOURCE_NOT_ALLOWLISTED_HTTPS", [f["code"] for f in result["findings"]])

    def test_http_source_is_error(self):
        self.catalogue["rules"][0]["source_evidence"]["official_source"] = "http://fssai.gov.in/law.pdf"
        result = audit_catalogue(self.catalogue, as_of="2026-01-01")
        self.assertIn("RULE_SOURCE_NOT_ALLOWLISTED_HTTPS", [f["code"] for f in result["findings"]])

    def test_invalid_effective_date_is_error(self):
        self.catalogue["rules"][0]["effective_period"]["effective_from"] = "not-a-date"
        result = audit_catalogue(self.catalogue, as_of="2026-01-01")
        self.assertIn("RULE_EFFECTIVE_DATE_INVALID", [f["code"] for f in result["findings"]])

    def test_reversed_effective_period_is_error(self):
        self.catalogue["rules"][0]["effective_period"]["effective_from"] = "2026-08-01"
        self.catalogue["rules"][0]["effective_period"]["effective_until"] = "2026-07-01"
        result = audit_catalogue(self.catalogue, as_of="2026-01-01")
        self.assertIn("RULE_EFFECTIVE_PERIOD_REVERSED", [f["code"] for f in result["findings"]])

    def test_scheduled_date_reached_warns_without_activation(self):
        result = audit_catalogue(self.catalogue, as_of="2026-02-01")
        self.assertIn("SCHEDULED_DATE_REACHED_OR_PASSED", [f["code"] for f in result["findings"]])
        self.assertEqual(self.catalogue["rules"][0]["automation_status"], "DISABLED")

    def test_pending_legal_review_is_informational_and_preserved(self):
        result = audit_catalogue(self.catalogue, as_of="2026-01-01")
        self.assertIn("RULE_LEGAL_REVIEW_PENDING", [f["code"] for f in result["findings"]])
        self.assertEqual(self.catalogue["rules"][0]["verification_status"], "PENDING_LEGAL_REVIEW")

    def test_amendment_missing_source_is_error(self):
        self.catalogue["amendments"][0]["official_source"] = ""
        result = audit_catalogue(self.catalogue, as_of="2026-01-01")
        self.assertIn("AMENDMENT_SOURCE_NOT_ALLOWLISTED_HTTPS", [f["code"] for f in result["findings"]])

    def test_amendment_date_order_is_checked(self):
        self.catalogue["amendments"][0]["effective_date"] = "2025-12-31"
        result = audit_catalogue(self.catalogue, as_of="2026-01-01")
        self.assertIn("AMENDMENT_EFFECTIVE_BEFORE_NOTIFICATION", [f["code"] for f in result["findings"]])

    def test_invalid_catalogue_fails_closed(self):
        result = audit_catalogue(None, as_of=date(2026, 1, 1))
        self.assertEqual(result["audit_status"], "INVALID_CATALOGUE")

    def test_missing_page_is_warning(self):
        self.catalogue["amendments"][0].pop("source_page")
        result = audit_catalogue(self.catalogue, as_of="2026-01-01")
        self.assertIn("AMENDMENT_SOURCE_PAGE_MISSING", [f["code"] for f in result["findings"]])


if __name__ == "__main__":
    unittest.main()
