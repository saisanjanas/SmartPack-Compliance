import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app.services import regulatory_version_manager as vm


class GovernedVersionManagerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.catalogue_path = Path(self.tmp.name) / "catalogue.json"
        self.catalogue = {
            "catalogue_version": "test", "statistics": {"evidence_records": 0},
            "rules": [{"rule_id": "R1", "version_id": "R1_V1", "framework": "LEGAL_METROLOGY",
                       "verification_status": "VERIFIED", "automation_status": "DISABLED",
                       "effective_period": {"effective_from": "2020-01-01", "effective_until": "2026-12-31", "legal_status": "IN_FORCE"}}],
            "amendments": [{"amendment_id": "A1", "affected_rule": "R1", "verification_status": "SOURCE_VERIFIED",
                            "notification_title": "Test", "notification_number": "G.S.R. 1(E)",
                            "notification_date": "2026-01-01", "effective_date": "2027-01-01",
                            "official_source": "https://fssai.gov.in/a.pdf", "source_page": 2,
                            "clause_reference": "Rule 6(1)", "transition_policy": "NOT_STATED"}]
        }
        self.catalogue_path.write_text(json.dumps(self.catalogue), encoding="utf-8")
        self.patch_path = patch.object(vm, "CATALOGUE_FILE", self.catalogue_path)
        self.patch_path.start()

    def tearDown(self):
        self.patch_path.stop(); self.tmp.cleanup()

    def test_register_amendment_keeps_it_pending_and_disabled(self):
        record = {"amendment_id": "A2", "notification_title": "New", "notification_number": "G.S.R. 2(E)",
                  "notification_date": "2026-01-01", "gazette_publication_date": "2026-01-02",
                  "effective_date": "2027-01-01", "official_source": "https://fssai.gov.in/a.pdf",
                  "affected_rule": "R1", "change_type": "SUBSTITUTION", "clause_reference": "Rule 6(1)",
                  "source_page": 3, "transition_policy": "NOT_STATED"}
        result = vm.register_amendment_record(record, "legal-reviewer")
        saved = vm.load_catalogue()["amendments"][-1]
        self.assertTrue(result["success"])
        self.assertEqual(saved["verification_status"], "PENDING_LEGAL_REVIEW")
        self.assertEqual(saved["review_stage"], "SOURCE_IDENTIFIED")
        self.assertFalse(saved["automation_authorized"])

    def test_register_amendment_rejects_invalid_record_without_write(self):
        before = self.catalogue_path.read_text(encoding="utf-8")
        with self.assertRaises(vm.VersionManagementError):
            vm.register_amendment_record({"amendment_id": "A2"}, "reviewer")
        self.assertEqual(self.catalogue_path.read_text(encoding="utf-8"), before)

    def test_register_amendment_requires_reviewer(self):
        with self.assertRaises(vm.VersionManagementError):
            vm.register_amendment_record({}, " ")

    def test_lifecycle_audit_api_uses_persisted_catalogue(self):
        result = vm.audit_rule_lifecycle(as_of="2026-12-12")
        self.assertEqual(result["summary"]["rule_versions"], 1)

    def test_preview_api_does_not_modify_catalogue(self):
        before = self.catalogue_path.read_text(encoding="utf-8")
        new = {"rule_id": "R1", "version_id": "R1_V2", "framework": "LEGAL_METROLOGY",
               "verification_status": "PENDING_LEGAL_REVIEW", "effective_period": {"effective_from": "2027-01-01"}}
        result = vm.preview_governed_rule_version("R1", new, "A1", "reviewer", as_of="2026-12-12")
        self.assertTrue(result["valid"], result.get("errors"))
        self.assertEqual(self.catalogue_path.read_text(encoding="utf-8"), before)

    def test_governed_creation_uses_registered_amendment_record(self):
        new = {"rule_id": "R1", "version_id": "R1_V2", "framework": "LEGAL_METROLOGY",
               "verification_status": "PENDING_LEGAL_REVIEW", "effective_period": {"effective_from": "2027-01-01"}}
        supplied = dict(self.catalogue["amendments"][0]); supplied["effective_date"] = "2028-01-01"
        result = vm.create_governed_rule_version("R1", new, supplied, "reviewer", as_of="2026-12-12")
        self.assertTrue(result["success"])
        saved = vm.load_catalogue()
        new_version = next(r for r in saved["rules"] if r["version_id"] == "R1_V2")
        self.assertEqual(new_version["effective_period"]["effective_from"], "2027-01-01")
        self.assertEqual(new_version["automation_status"], "DISABLED")


if __name__ == "__main__": unittest.main()
