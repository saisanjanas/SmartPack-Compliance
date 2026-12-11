import copy
import unittest
from pathlib import Path
from unittest.mock import patch

from app.services import rule_version_integrity as integrity


class TestRule610AVersionContinuity(unittest.TestCase):
    def setUp(self):
        self.catalogue = {
            "statistics": {"evidence_records": 84},
            "rules": [
                {
                    "rule_id": integrity.RULE_ID,
                    "version_id": integrity.V1_ID,
                    "verification_status": "VERIFIED",
                    "automation_status": "DISABLED",
                    "effective_period": {
                        "effective_from": "2026-07-01",
                        "effective_until": "2027-06-30",
                        "legal_status": "SUPERSEDED"
                    }
                },
                {
                    "rule_id": integrity.RULE_ID,
                    "version_id": integrity.V2_ID,
                    "verification_status": "VERIFIED",
                    "automation_status": "DISABLED",
                    "effective_period": {
                        "effective_from": "2027-07-01",
                        "effective_until": None,
                        "legal_status": "SCHEDULED"
                    }
                }
            ],
            "amendments": [{
                "amendment_id": integrity.AMENDMENT_ID,
                "effective_date": "2027-07-01"
            }]
        }

    def test_repairs_v1_status_and_preserves_disabled_engine_support(self):
        original = copy.deepcopy(self.catalogue)
        with (
            patch.object(integrity.version_manager, "load_catalogue",
                         return_value=copy.deepcopy(original)),
            patch.object(integrity.version_manager, "save_catalogue_atomically") as save,
            patch.object(integrity, "datetime") as mock_datetime,
            patch.object(integrity.shutil, "copy2") as copy_file
        ):
            mock_datetime.now.return_value.strftime.return_value = "20261211_170000"
            result = integrity.repair_rule_6_10a_v1_continuity()

        self.assertTrue(result["success"])
        self.assertEqual(result["v1_legal_status"], "IN_FORCE")
        self.assertEqual(result["v1_automation_status"], "PENDING_ENGINE_SUPPORT")
        saved = save.call_args.args[0]
        v1 = next(r for r in saved["rules"] if r["version_id"] == integrity.V1_ID)
        v2 = next(r for r in saved["rules"] if r["version_id"] == integrity.V2_ID)
        self.assertEqual(v1["effective_period"]["legal_status"], "IN_FORCE")
        self.assertEqual(v1["automation_status"], "PENDING_ENGINE_SUPPORT")
        self.assertEqual(v2["effective_period"]["legal_status"], "SCHEDULED")
        self.assertEqual(v2["automation_status"], "DISABLED")
        self.assertEqual(saved["statistics"]["evidence_records"], 84)
        copy_file.assert_called_once()

    def test_refuses_unexpected_v2_automation_state(self):
        self.catalogue["rules"][1]["automation_status"] = "ENABLED"
        with patch.object(
            integrity.version_manager, "load_catalogue",
            return_value=self.catalogue
        ):
            with self.assertRaises(integrity.RuleVersionIntegrityError):
                integrity.repair_rule_6_10a_v1_continuity()

    def test_rejects_missing_or_duplicate_versions(self):
        self.catalogue["rules"].pop(0)
        with patch.object(
            integrity.version_manager, "load_catalogue",
            return_value=self.catalogue
        ):
            with self.assertRaises(integrity.RuleVersionIntegrityError):
                integrity.repair_rule_6_10a_v1_continuity()


if __name__ == "__main__":
    unittest.main(verbosity=2)
