import copy
import unittest
from unittest.mock import patch

from app.services import rule_6_10a_version as transition


class TestRule610AVersionTransition(unittest.TestCase):
    def setUp(self):
        self.v1 = {
            "rule_id": transition.RULE_ID,
            "version_id": transition.OLD_VERSION_ID,
            "framework": "LEGAL_METROLOGY",
            "requirement": "Old wording",
            "verification_status": "VERIFIED",
            "automation_status": "PENDING_ENGINE_SUPPORT",
            "effective_period": {
                "effective_from": "2026-07-01",
                "effective_until": None,
                "legal_status": "IN_FORCE",
            },
            "amendment_history": [],
        }
        self.amendment = {
            "amendment_id": transition.AMENDMENT_ID,
            "notification_title": "Legal Metrology (Packaged Commodities) Second Amendment Rules, 2026",
            "notification_number": "G.S.R. 312(E)",
            "notification_date": "2026-04-27",
            "effective_date": "2027-07-01",
            "official_source": transition.OFFICIAL_SOURCE,
            "verification_status": "SOURCE_VERIFIED",
            "affected_rule": transition.RULE_ID,
        }

    def test_builds_exact_scheduled_v2_without_enabling_automation(self):
        before = copy.deepcopy(self.v1)
        v2 = transition.build_replacement_rule(self.v1)

        self.assertEqual(v2["version_id"], transition.NEW_VERSION_ID)
        self.assertEqual(v2["effective_period"]["effective_from"], "2027-07-01")
        self.assertEqual(v2["effective_period"]["legal_status"], "SCHEDULED")
        self.assertEqual(v2["verification_status"], "VERIFIED")
        self.assertEqual(v2["automation_status"], "DISABLED")
        self.assertIn("offering for sale any imported product", v2["requirement"])
        self.assertEqual(v2["source_evidence"]["notification_number"], "G.S.R. 312(E)")
        self.assertEqual(self.v1, before)

    def test_registration_uses_version_manager_and_stays_disabled(self):
        catalogue = {
            "rules": [self.v1],
            "amendments": [self.amendment],
        }
        expected = {
            "success": True,
            "rule_id": transition.RULE_ID,
            "new_version": transition.NEW_VERSION_ID,
            "effective_date": "2027-07-01",
            "legal_status": "SCHEDULED",
            "verification_status": "VERIFIED",
            "automation_status": "DISABLED",
        }

        with (
            patch.object(transition.version_manager, "load_catalogue", return_value=catalogue),
            patch.object(transition.version_manager, "create_governed_rule_version", return_value=expected) as create,
        ):
            result = transition.register_rule_6_10a_v2("member3-review")

        self.assertEqual(result, expected)
        args = create.call_args.args
        self.assertEqual(args[0], transition.RULE_ID)
        self.assertEqual(args[1]["automation_status"], "DISABLED")
        self.assertEqual(args[2]["amendment_id"], transition.AMENDMENT_ID)
        self.assertEqual(args[3], "member3-review")

    def test_existing_v2_is_not_registered_twice(self):
        v2 = transition.build_replacement_rule(self.v1)
        v2["effective_period"]["legal_status"] = "SCHEDULED"
        catalogue = {
            "rules": [self.v1, v2],
            "amendments": [self.amendment],
        }

        with (
            patch.object(transition.version_manager, "load_catalogue", return_value=catalogue),
            patch.object(transition.version_manager, "create_governed_rule_version") as create,
        ):
            result = transition.register_rule_6_10a_v2("member3-review")

        self.assertTrue(result["already_registered"])
        self.assertEqual(result["version_id"], transition.NEW_VERSION_ID)
        create.assert_not_called()

    def test_missing_v1_does_not_register(self):
        with patch.object(
            transition.version_manager,
            "load_catalogue",
            return_value={"rules": [], "amendments": [self.amendment]},
        ):
            with self.assertRaises(transition.RuleTransitionError):
                transition.register_rule_6_10a_v2("member3-review")

    def test_blank_reviewer_is_rejected(self):
        with self.assertRaises(transition.RuleTransitionError):
            transition.register_rule_6_10a_v2(" ")


if __name__ == "__main__":
    unittest.main(verbosity=2)
