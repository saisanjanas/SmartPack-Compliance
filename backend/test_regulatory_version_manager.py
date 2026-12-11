import unittest
from unittest.mock import patch
from datetime import date as RealDate

from app.services import regulatory_version_manager as vm


class FixedDate:
    current = RealDate(2026, 12, 11)

    @classmethod
    def today(cls):
        return cls.current

    @staticmethod
    def fromisoformat(value):
        return RealDate.fromisoformat(value)


class TestRegulatoryVersionManager(unittest.TestCase):
    def setUp(self):
        self.catalogue = {
            "catalogue_version": "2.0.0",
            "statistics": {"evidence_records": 84},
            "rules": [{
                "rule_id": "TEST_RULE",
                "version_id": "TEST_V1",
                "framework": "LEGAL_METROLOGY",
                "verification_status": "VERIFIED",
                "automation_status": "PENDING_ENGINE_SUPPORT",
                "effective_period": {
                    "effective_from": "2026-01-01",
                    "effective_until": None,
                    "legal_status": "IN_FORCE"
                }
            }],
            "amendments": [{
                "amendment_id": "TEST_AMENDMENT",
                "affected_rule": "TEST_RULE",
                "verification_status": "SOURCE_VERIFIED",
                "implementation_status": "SCHEDULED"
            }]
        }

    def _amendment(self):
        return {
            "amendment_id": "TEST_AMENDMENT",
            "notification_title": "Test Amendment",
            "notification_number": "G.S.R. TEST",
            "notification_date": "2026-04-27",
            "effective_date": "2027-07-01",
            "official_source": "https://example.com/test.pdf"
        }

    def _new_rule(self):
        return {
            "rule_id": "TEST_RULE",
            "version_id": "TEST_V2",
            "framework": "LEGAL_METROLOGY",
            "verification_status": "VERIFIED",
            "automation_status": "PENDING_ENGINE_SUPPORT",
            "effective_period": {
                "effective_from": "2027-07-01",
                "effective_until": None,
                "legal_status": "SCHEDULED"
            },
            "amendment_history": []
        }

    def test_future_replacement_keeps_old_version_in_force_until_end_date(self):
        saved = {}
        with (
            patch.object(vm, "load_catalogue", return_value=self.catalogue),
            patch.object(vm, "save_catalogue_atomically",
                         side_effect=lambda data: saved.update(data)),
            patch.object(vm, "date", FixedDate)
        ):
            FixedDate.current = RealDate(2026, 12, 11)
            result = vm.create_rule_version(
                "TEST_RULE", self._new_rule(), self._amendment(), "tester"
            )

        self.assertTrue(result["success"])
        old = next(r for r in saved["rules"] if r["version_id"] == "TEST_V1")
        new = next(r for r in saved["rules"] if r["version_id"] == "TEST_V2")
        self.assertEqual(old["effective_period"]["effective_until"], "2027-06-30")
        self.assertEqual(old["effective_period"]["legal_status"], "IN_FORCE")
        self.assertEqual(old["automation_status"], "PENDING_ENGINE_SUPPORT")
        self.assertEqual(new["effective_period"]["legal_status"], "SCHEDULED")
        self.assertEqual(new["automation_status"], "DISABLED")
        self.assertEqual(saved["statistics"]["evidence_records"], 84)

    def test_effective_replacement_supersedes_old_version(self):
        saved = {}
        with (
            patch.object(vm, "load_catalogue", return_value=self.catalogue),
            patch.object(vm, "save_catalogue_atomically",
                         side_effect=lambda data: saved.update(data)),
            patch.object(vm, "date", FixedDate)
        ):
            FixedDate.current = RealDate(2027, 7, 1)
            amendment = self._amendment()
            amendment["effective_date"] = "2027-07-01"
            result = vm.create_rule_version(
                "TEST_RULE", self._new_rule(), amendment, "tester"
            )

        self.assertTrue(result["success"])
        old = next(r for r in saved["rules"] if r["version_id"] == "TEST_V1")
        self.assertEqual(old["effective_period"]["legal_status"], "SUPERSEDED")

    def test_invalid_amendment_dates_rejected(self):
        amendment = self._amendment()
        amendment["notification_date"] = "bad-date"
        with self.assertRaises(vm.VersionManagementError):
            vm.validate_amendment(amendment)

    def test_statistics_preserve_evidence_count(self):
        vm.update_statistics(self.catalogue)
        self.assertEqual(self.catalogue["statistics"]["evidence_records"], 84)


if __name__ == "__main__":
    unittest.main(verbosity=2)
