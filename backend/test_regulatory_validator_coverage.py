import json
import unittest
from pathlib import Path

from app.services.regulatory_validator_coverage import audit_catalogue


class TestRegulatoryValidatorCoverage(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        path = root / "Regulatory_Knowledge" / "regulatory_rule_catalogue.json"
        self.catalogue = json.loads(path.read_text(encoding="utf-8"))
        self.report = audit_catalogue(self.catalogue)

    def test_audit_is_read_only_and_covers_every_rule(self):
        self.assertEqual(self.report["total_rules"], len(self.catalogue["rules"]))
        self.assertEqual(len(self.report["rules"]), len(self.catalogue["rules"]))

    def test_rule_6_10a_has_machine_readable_applicability(self):
        rows = [row for row in self.report["rules"] if row["rule_id"] == "LM_PCR_6_10A"]
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["applicability_conditions"] == "MACHINE_READABLE" for row in rows))

    def test_infant_nutrition_rule_is_reported_as_descriptive(self):
        row = next(row for row in self.report["rules"] if row["rule_id"] == "FSSAI_LD_5_3_B_IV_INFANT_NUTRITION")
        self.assertEqual(row["applicability_conditions"], "DESCRIPTIVE_OR_UNSTRUCTURED")
        self.assertEqual(row["automation_status"], "DISABLED")

    def test_pending_scope_rules_are_visible(self):
        self.assertGreater(self.report["scope_counts"].get("PENDING_LEGAL_REVIEW", 0), 0)


    def test_no_catalogue_rule_is_activated_by_batch_10(self):
        from app.services.regulatory_rule_manager import get_catalogue_statistics
        stats = get_catalogue_statistics()
        self.assertEqual(stats["currently_usable_rules"], 0)
        self.assertEqual(stats["automation_not_enabled"], stats["total_rules"])

    def test_report_explicitly_disclaims_legal_activation(self):
        self.assertIn("does not verify legal wording", self.report["activation_note"])


if __name__ == "__main__":
    unittest.main()
