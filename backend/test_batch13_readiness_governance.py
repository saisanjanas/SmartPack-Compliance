import unittest
from unittest.mock import patch

from app.services import member3_readiness_audit as audit


class ReadinessGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.rules = [
            {"rule_id": "RULE_A", "version_id": "RULE_A_V1"},
            {"rule_id": "RULE_A", "version_id": "RULE_A_V2"},
        ]
        self.stats = {"total_rules": 2, "currently_usable_rules": 0}

    @patch.object(audit, "get_all_rules")
    @patch.object(audit, "get_catalogue_statistics")
    @patch.object(audit, "validate_rule")
    def test_same_rule_id_with_distinct_versions_is_allowed(self, validate, stats, get_rules):
        get_rules.return_value = self.rules
        stats.return_value = self.stats
        validate.return_value = {"valid": False, "errors": ["blocked"]}
        report = audit.build_member3_readiness_report()
        self.assertEqual(report["total_rule_versions"], 2)
        self.assertEqual(report["catalogue_integrity_issues"], [])
        self.assertEqual(
            [r["version_id"] for r in report["blocked_rule_versions"]],
            ["RULE_A_V1", "RULE_A_V2"],
        )

    @patch.object(audit, "get_all_rules")
    @patch.object(audit, "get_catalogue_statistics")
    @patch.object(audit, "validate_rule")
    def test_duplicate_version_id_is_reported(self, validate, stats, get_rules):
        get_rules.return_value = [self.rules[0], {"rule_id": "RULE_B", "version_id": "RULE_A_V1"}]
        stats.return_value = self.stats
        validate.return_value = {"valid": False, "errors": ["blocked"]}
        report = audit.build_member3_readiness_report()
        self.assertEqual(len(report["catalogue_integrity_issues"]), 2)
        self.assertTrue(all(x["type"] == "DUPLICATE_VERSION_ID" for x in report["catalogue_integrity_issues"]))
        self.assertEqual(report["readiness_status"], "catalogue_integrity_needs_review")

    @patch.object(audit, "get_all_rules")
    @patch.object(audit, "get_catalogue_statistics")
    @patch.object(audit, "validate_rule")
    def test_missing_version_id_is_reported(self, validate, stats, get_rules):
        get_rules.return_value = [{"rule_id": "RULE_A"}]
        stats.return_value = {"total_rules": 1}
        validate.return_value = {"valid": False, "errors": ["blocked"]}
        report = audit.build_member3_readiness_report()
        self.assertIn("MISSING_VERSION_ID", [x["type"] for x in report["catalogue_integrity_issues"]])

    @patch.object(audit, "get_all_rules")
    @patch.object(audit, "get_catalogue_statistics")
    @patch.object(audit, "validate_rule")
    def test_one_usable_rule_does_not_mean_production_ready(self, validate, stats, get_rules):
        get_rules.return_value = self.rules
        stats.return_value = self.stats
        validate.side_effect = [
            {"valid": True, "errors": []},
            {"valid": False, "errors": ["pending"]},
        ]
        report = audit.build_member3_readiness_report()
        self.assertTrue(report["limited_rule_evaluation_ready"])
        self.assertFalse(report["production_legal_automation_ready"])
        self.assertFalse(report["production_system_ready"])
        self.assertEqual(report["readiness_status"], "limited_rule_evaluation_available")

    @patch.object(audit, "get_all_rules")
    @patch.object(audit, "get_catalogue_statistics")
    @patch.object(audit, "validate_rule")
    def test_no_usable_rules_remains_blocked(self, validate, stats, get_rules):
        get_rules.return_value = self.rules
        stats.return_value = self.stats
        validate.return_value = {"valid": False, "errors": ["not verified"]}
        report = audit.build_member3_readiness_report()
        self.assertFalse(report["limited_rule_evaluation_ready"])
        self.assertFalse(report["production_legal_automation_ready"])
        self.assertEqual(report["readiness_status"], "regulatory_rules_blocked")

    @patch.object(audit, "get_all_rules", side_effect=RuntimeError("catalogue unavailable"))
    @patch.object(audit, "get_catalogue_statistics", return_value={})
    def test_catalogue_failure_fails_closed(self, stats, get_rules):
        report = audit.build_member3_readiness_report()
        self.assertFalse(report["catalogue_loaded"])
        self.assertFalse(report["production_legal_automation_ready"])
        self.assertFalse(report["production_system_ready"])

    def test_production_gates_are_not_silently_assumed_true(self):
        self.assertTrue(audit.SYSTEM_PRODUCTION_GATES)
        self.assertFalse(any(audit.SYSTEM_PRODUCTION_GATES.values()))


if __name__ == "__main__":
    unittest.main()
