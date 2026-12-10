
import unittest
from unittest.mock import patch
from datetime import date

from app.services import regulatory_version_manager as vm


class TestRegulatoryVersionManager(unittest.TestCase):

    def setUp(self):
        self.catalogue = {
            "catalogue_version": "2.0.0",
            "statistics": {
                "evidence_records": 84,
                "total_rules": 1,
                "verified_rules": 1,
                "pending_rules": 0,
                "total_amendments": 1
            },
            "rules": [
                {
                    "rule_id": "TEST_RULE",
                    "version_id": "TEST_V1",
                    "framework": "LEGAL_METROLOGY",
                    "verification_status": "VERIFIED",
                    "automation_status": "ENABLED",
                    "effective_period": {
                        "effective_from": "2026-01-01",
                        "effective_until": None,
                        "legal_status": "IN_FORCE"
                    }
                }
            ],
            "amendments": [
                {
                    "amendment_id": "TEST_AMENDMENT",
                    "affected_rule": "TEST_RULE",
                    "verification_status": "SOURCE_VERIFIED",
                    "implementation_status": "SCHEDULED"
                }
            ]
        }

    def test_rule_history_reads_v2_rules(self):
        with patch.object(vm, "load_catalogue", return_value=self.catalogue):
            history = vm.get_rule_history("TEST_RULE")

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["version_id"], "TEST_V1")

    def test_unknown_rule_returns_empty_history(self):
        with patch.object(vm, "load_catalogue", return_value=self.catalogue):
            history = vm.get_rule_history("UNKNOWN")

        self.assertEqual(history, [])

    def test_statistics_preserve_evidence_count(self):
        vm.update_statistics(self.catalogue)

        self.assertEqual(
            self.catalogue["statistics"]["evidence_records"],
            84
        )
        self.assertEqual(
            self.catalogue["statistics"]["total_rules"],
            1
        )

    def test_invalid_amendment_date_is_rejected(self):
        amendment = {
            "amendment_id": "BAD",
            "notification_title": "Test",
            "notification_number": "TEST",
            "notification_date": "invalid-date",
            "effective_date": "2027-01-01",
            "official_source": "https://example.com"
        }

        with self.assertRaises(vm.VersionManagementError):
            vm.validate_amendment(amendment)

    def test_effective_date_before_notification_is_rejected(self):
        amendment = {
            "amendment_id": "BAD",
            "notification_title": "Test",
            "notification_number": "TEST",
            "notification_date": "2027-01-01",
            "effective_date": "2026-01-01",
            "official_source": "https://example.com"
        }

        with self.assertRaises(vm.VersionManagementError):
            vm.validate_amendment(amendment)

    def test_register_future_replacement_without_enabling_it(self):
        saved_catalogue = {}

        amendment = {
            "amendment_id": "TEST_AMENDMENT",
            "notification_title": "Test Amendment",
            "notification_number": "G.S.R. TEST",
            "notification_date": "2026-04-27",
            "effective_date": "2027-07-01",
            "official_source": "https://example.com/test.pdf"
        }

        new_rule = {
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

        with (
            patch.object(
                vm, "load_catalogue",
                return_value=self.catalogue
            ),
            patch.object(
                vm, "save_catalogue_atomically",
                side_effect=lambda data: saved_catalogue.update(data)
            )
        ):
            result = vm.create_rule_version(
                "TEST_RULE",
                new_rule,
                amendment,
                "test_reviewer"
            )

        self.assertTrue(result["success"])
        self.assertEqual(result["legal_status"], "SCHEDULED")
        self.assertEqual(result["automation_status"], "DISABLED")

        rules = saved_catalogue["rules"]
        old_rule = next(r for r in rules if r["version_id"] == "TEST_V1")
        replacement = next(r for r in rules if r["version_id"] == "TEST_V2")

        self.assertEqual(
            old_rule["effective_period"]["effective_until"],
            "2027-06-30"
        )
        self.assertEqual(
            old_rule["effective_period"]["legal_status"],
            "SUPERSEDED"
        )
        self.assertEqual(
            replacement["effective_period"]["legal_status"],
            "SCHEDULED"
        )
        self.assertEqual(replacement["automation_status"], "DISABLED")
        self.assertEqual(
            saved_catalogue["statistics"]["evidence_records"],
            84
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
