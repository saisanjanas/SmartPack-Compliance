import copy
import unittest
from datetime import date
from app.services.regulatory_lifecycle_governance import (
    audit_rule_lifecycle, validate_amendment_registration,
    preview_rule_version_transition, audit_amendment_register,
)


def base_catalogue():
    return {"rules": [{"rule_id": "R1", "version_id": "R1_V1", "framework": "LEGAL_METROLOGY",
                       "verification_status": "VERIFIED", "automation_status": "DISABLED",
                       "effective_period": {"effective_from": "2020-01-01", "effective_until": "2026-12-31", "legal_status": "IN_FORCE"}}],
            "amendments": [{"amendment_id": "A1", "affected_rule": "R1", "verification_status": "SOURCE_VERIFIED",
                            "notification_number": "G.S.R. 1(E)", "notification_date": "2026-01-01",
                            "effective_date": "2027-01-01", "official_source": "https://fssai.gov.in/a.pdf"}]}


def amendment_record():
    return {"amendment_id": "A2", "notification_title": "Test amendment", "notification_number": "G.S.R. 2(E)",
            "notification_date": "2026-01-01", "gazette_publication_date": "2026-01-02",
            "effective_date": "2027-01-01", "official_source": "https://fssai.gov.in/a.pdf",
            "affected_rule": "R1", "change_type": "SUBSTITUTION", "clause_reference": "Rule 6(1)",
            "source_page": 2, "transition_policy": "NOT_STATED"}


class LifecycleGovernanceTests(unittest.TestCase):
    def test_coherent_timeline_is_accepted(self):
        result = audit_rule_lifecycle(base_catalogue(), as_of="2026-12-12")
        self.assertEqual(result["summary"]["error_count"], 0)
        self.assertEqual(result["summary"]["warning_count"], 0)

    def test_overlapping_versions_are_error(self):
        c = base_catalogue(); r = copy.deepcopy(c["rules"][0])
        r.update(version_id="R1_V2", effective_period={"effective_from": "2026-06-01", "effective_until": None, "legal_status": "SCHEDULED"})
        c["rules"].append(r)
        self.assertIn("RULE_VERSION_PERIOD_OVERLAP", [x["code"] for x in audit_rule_lifecycle(c)["findings"]])

    def test_gap_between_versions_is_warning(self):
        c = base_catalogue(); c["rules"][0]["effective_period"]["effective_until"] = "2026-06-30"
        r = copy.deepcopy(c["rules"][0]); r.update(version_id="R1_V2", effective_period={"effective_from": "2026-08-01", "effective_until": None, "legal_status": "SCHEDULED"})
        c["rules"].append(r)
        self.assertIn("RULE_VERSION_PERIOD_GAP", [x["code"] for x in audit_rule_lifecycle(c)["findings"]])

    def test_duplicate_version_id_is_error(self):
        c = base_catalogue(); c["rules"].append(copy.deepcopy(c["rules"][0]))
        self.assertIn("DUPLICATE_VERSION_ID", [x["code"] for x in audit_rule_lifecycle(c)["findings"]])

    def test_unverified_enabled_rule_is_error(self):
        c = base_catalogue(); c["rules"][0]["verification_status"] = "PENDING_LEGAL_REVIEW"; c["rules"][0]["automation_status"] = "ENABLED"
        self.assertIn("UNVERIFIED_RULE_AUTOMATION_ENABLED", [x["code"] for x in audit_rule_lifecycle(c)["findings"]])

    def test_scheduled_date_arrival_does_not_auto_activate(self):
        c = base_catalogue(); c["rules"][0]["effective_period"].update(effective_from="2026-01-01", effective_until=None, legal_status="SCHEDULED")
        r = audit_rule_lifecycle(c, as_of="2026-12-12")
        self.assertIn("SCHEDULED_DATE_REACHED", [x["code"] for x in r["findings"]])
        self.assertEqual(c["rules"][0]["effective_period"]["legal_status"], "SCHEDULED")

    def test_invalid_amendment_registration_missing_transition_policy(self):
        a = amendment_record(); a.pop("transition_policy")
        self.assertFalse(validate_amendment_registration(a)["valid"])

    def test_duplicate_amendment_registration_rejected(self):
        a = amendment_record()
        self.assertFalse(validate_amendment_registration(a, [a])["valid"])

    def test_amendment_effective_before_publication_rejected(self):
        a = amendment_record(); a["effective_date"] = "2026-01-01"
        self.assertFalse(validate_amendment_registration(a)["valid"])

    def test_invalid_official_source_rejected(self):
        a = amendment_record(); a["official_source"] = "https://example.com/law.pdf"
        self.assertFalse(validate_amendment_registration(a)["valid"])

    def test_valid_source_identified_amendment_registration(self):
        result = validate_amendment_registration(amendment_record())
        self.assertTrue(result["valid"])
        self.assertEqual(result["registration_status"], "SOURCE_IDENTIFIED")
        self.assertFalse(result["automation_authorized"])

    def test_transition_preview_closes_old_version_and_disables_new(self):
        c = base_catalogue()
        new = {"rule_id": "R1", "version_id": "R1_V2", "framework": "LEGAL_METROLOGY",
               "verification_status": "PENDING_LEGAL_REVIEW", "effective_period": {"effective_from": "2027-01-01"}}
        result = preview_rule_version_transition(c, "R1", new, "A1", "reviewer", as_of=date(2026, 12, 12))
        self.assertTrue(result["valid"], result.get("errors"))
        updated = result["preview_catalogue"]
        self.assertEqual(updated["rules"][0]["effective_period"]["effective_until"], "2026-12-31")
        self.assertEqual(updated["rules"][1]["automation_status"], "DISABLED")
        self.assertEqual(c["rules"][0]["effective_period"]["effective_until"], "2026-12-31")
        self.assertFalse(result["automation_authorized"])

    def test_transition_preview_rejects_unverified_amendment(self):
        c = base_catalogue(); c["amendments"][0]["verification_status"] = "PENDING_LEGAL_REVIEW"
        new = {"rule_id": "R1", "version_id": "R1_V2", "framework": "LEGAL_METROLOGY", "effective_period": {}}
        result = preview_rule_version_transition(c, "R1", new, "A1", "reviewer", as_of="2026-12-12")
        self.assertFalse(result["valid"])

    def test_transition_preview_rejects_unknown_rule(self):
        result = preview_rule_version_transition(base_catalogue(), "NOPE", {"rule_id": "NOPE", "version_id": "X", "effective_period": {}}, "A1", "reviewer", as_of="2026-12-12")
        self.assertFalse(result["valid"])

    def test_transition_preview_rejects_duplicate_version(self):
        c = base_catalogue(); new = {"rule_id": "R1", "version_id": "R1_V1", "framework": "LEGAL_METROLOGY", "effective_period": {}}
        self.assertFalse(preview_rule_version_transition(c, "R1", new, "A1", "reviewer", as_of="2026-12-12")["valid"])

    def test_transition_preview_rejects_framework_change(self):
        c = base_catalogue(); new = {"rule_id": "R1", "version_id": "R1_V2", "framework": "FSSAI", "effective_period": {}}
        self.assertFalse(preview_rule_version_transition(c, "R1", new, "A1", "reviewer", as_of="2026-12-12")["valid"])

    def test_transition_preview_rejects_missing_reviewer(self):
        c = base_catalogue(); new = {"rule_id": "R1", "version_id": "R1_V2", "framework": "LEGAL_METROLOGY", "effective_period": {}}
        self.assertFalse(preview_rule_version_transition(c, "R1", new, "A1", " ", as_of="2026-12-12")["valid"])

    def test_transition_preview_is_non_mutating_on_failure(self):
        c = base_catalogue(); before = copy.deepcopy(c)
        new = {"rule_id": "R1", "version_id": "R1_V2", "framework": "FSSAI", "effective_period": {}}
        preview_rule_version_transition(c, "R1", new, "A1", "reviewer", as_of="2026-12-12")
        self.assertEqual(c, before)


    def test_fssai_amendment_register_audits_local_sources_and_unknown_dates(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1] / "Regulatory_Knowledge"
        import json
        register = json.loads((root / "regulatory_amendment_register.json").read_text(encoding="utf-8"))
        result = audit_amendment_register(register, root, as_of="2026-12-12")
        self.assertEqual(result["summary"]["amendments_audited"], 6)
        self.assertEqual(result["summary"]["error_count"], 0)
        self.assertGreater(result["summary"]["warning_count"], 0)
        self.assertIn("AMENDMENT_PUBLICATION_DATE_UNVERIFIED", [x["code"] for x in result["findings"]])

    def test_amendment_register_missing_source_file_is_error(self):
        from pathlib import Path
        import tempfile
        register = {"records": [{"amendment_id": "A", "notification_date": "2020-01-01",
            "gazette_publication_date": "2020-01-02", "effective_date": "2020-02-01",
            "official_source": "https://fssai.gov.in/a", "source_page": 1,
            "source_document": "absent.pdf", "legal_verification_status": "PENDING_LEGAL_REVIEW"}]}
        with tempfile.TemporaryDirectory() as folder:
            result = audit_amendment_register(register, Path(folder), as_of="2026-12-12")
        self.assertIn("AMENDMENT_LOCAL_SOURCE_MISSING", [x["code"] for x in result["findings"]])



if __name__ == "__main__": unittest.main()
