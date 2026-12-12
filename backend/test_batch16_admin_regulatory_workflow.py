import copy
import unittest
from datetime import date

from app.services.admin_regulatory_workflow import (
    AdminWorkflowError, activation_blockers, add_rule, create_version,
    list_rules, record_legal_review, set_automation_status, update_rule,
)


ADMIN = {"id": "admin-123", "role": "admin"}
NON_ADMIN = {"id": "officer-1", "role": "customs_officer"}


def make_rule():
    return {
        "rule_id": "TEST_RULE",
        "version_id": "TEST_RULE_V1",
        "framework": "LEGAL_METROLOGY",
        "rule_type": "DECLARATION",
        "requirement": "Display a tested declaration.",
        "legal_reference": {"sub_clause": "Rule 6(1)(a)"},
        "applicability": {
            "product_categories": ["packaged goods"],
            "conditions": [{"field": "is_packaged", "operator": "is_true"}],
            "exemptions": [],
            "scope_status": "VERIFIED",
        },
        "effective_period": {
            "effective_from": "2020-01-01",
            "effective_until": None,
            "legal_status": "IN_FORCE",
        },
        "validation": {"method": "REQUIRED_FIELDS", "required_fields": ["mrp"]},
        "source_evidence": {"official_source": "https://example.gov.in/rule.pdf", "page": 2},
        "verification_status": "VERIFIED",
        "automation_status": "DISABLED",
    }


def make_catalogue(rule=None):
    return {"catalogue_version": "2.0.0", "rules": [copy.deepcopy(rule or make_rule())],
            "evidence_records": [], "amendments": []}


class TestBatch16AdminRegulatoryWorkflow(unittest.TestCase):
    def test_list_rules_returns_filtered_copies(self):
        cat = make_catalogue()
        rows = list_rules(cat, framework="LEGAL_METROLOGY")
        self.assertEqual(len(rows), 1)
        rows[0]["requirement"] = "changed"
        self.assertNotEqual(cat["rules"][0]["requirement"], "changed")

    def test_list_filters_verification_and_automation(self):
        cat = make_catalogue()
        self.assertEqual(len(list_rules(cat, verification_status="VERIFIED")), 1)
        self.assertEqual(list_rules(cat, automation_status="ENABLED"), [])

    def test_non_admin_cannot_list_mutating_operation(self):
        with self.assertRaises(AdminWorkflowError):
            add_rule(make_catalogue(), make_rule(), actor=NON_ADMIN, reason="draft")

    def test_missing_actor_id_rejected(self):
        with self.assertRaises(AdminWorkflowError):
            add_rule(make_catalogue(), make_rule(), actor={"role": "admin"}, reason="draft")

    def test_add_rule_always_creates_pending_disabled_draft(self):
        cat = make_catalogue()
        candidate = make_rule()
        candidate["rule_id"] = "NEW_RULE"
        candidate["version_id"] = "NEW_RULE_V1"
        candidate["verification_status"] = "VERIFIED"
        candidate["automation_status"] = "ENABLED"
        result = add_rule(cat, candidate, actor=ADMIN, reason="New legal source submitted")
        self.assertEqual(result["rule"]["verification_status"], "PENDING_LEGAL_REVIEW")
        self.assertEqual(result["rule"]["automation_status"], "DISABLED")
        self.assertEqual(len(cat["rules"]), 1)
        self.assertEqual(len(result["catalogue"]["rules"]), 2)

    def test_add_duplicate_version_id_rejected(self):
        candidate = make_rule()
        candidate["rule_id"] = "ANOTHER_RULE"
        with self.assertRaises(AdminWorkflowError):
            add_rule(make_catalogue(), candidate, actor=ADMIN, reason="duplicate")

    def test_add_requires_https_source(self):
        candidate = make_rule()
        candidate["version_id"] = "NEW_V1"
        candidate["source_evidence"]["official_source"] = "http://example.gov.in/x"
        with self.assertRaises(AdminWorkflowError):
            add_rule(make_catalogue(), candidate, actor=ADMIN, reason="source")

    def test_add_requires_effective_date(self):
        candidate = make_rule()
        candidate["version_id"] = "NEW_V1"
        candidate["effective_period"]["effective_from"] = "not-a-date"
        with self.assertRaises(AdminWorkflowError):
            add_rule(make_catalogue(), candidate, actor=ADMIN, reason="date")

    def test_add_requires_audit_reason(self):
        candidate = make_rule()
        candidate["version_id"] = "NEW_V1"
        with self.assertRaises(AdminWorkflowError):
            add_rule(make_catalogue(), candidate, actor=ADMIN, reason=" ")

    def test_update_non_legal_metadata_preserves_approval(self):
        result = update_rule(make_catalogue(), "TEST_RULE", "TEST_RULE_V1",
                             {"admin_note": "labelling"}, actor=ADMIN, reason="Metadata correction")
        self.assertEqual(result["rule"]["verification_status"], "VERIFIED")
        self.assertEqual(result["rule"]["automation_status"], "DISABLED")

    def test_update_legal_requirement_resets_approval_and_disables(self):
        cat = make_catalogue()
        cat["rules"][0]["automation_status"] = "ENABLED"
        result = update_rule(cat, "TEST_RULE", "TEST_RULE_V1",
                             {"requirement": "Changed requirement"}, actor=ADMIN, reason="Legal text changed")
        self.assertEqual(result["rule"]["verification_status"], "PENDING_LEGAL_REVIEW")
        self.assertEqual(result["rule"]["automation_status"], "DISABLED")
        self.assertTrue(result["audit_event"]["details"]["legal_review_reset"])

    def test_update_cannot_edit_governance_fields(self):
        with self.assertRaises(AdminWorkflowError):
            update_rule(make_catalogue(), "TEST_RULE", "TEST_RULE_V1",
                        {"verification_status": "VERIFIED"}, actor=ADMIN, reason="bypass")

    def test_update_cannot_change_identity(self):
        with self.assertRaises(AdminWorkflowError):
            update_rule(make_catalogue(), "TEST_RULE", "TEST_RULE_V1",
                        {"version_id": "OTHER"}, actor=ADMIN, reason="identity")

    def test_create_version_preserves_old_and_creates_pending_new(self):
        cat = make_catalogue()
        result = create_version(cat, "TEST_RULE", "TEST_RULE_V1", "TEST_RULE_V2",
                                {"requirement": "Updated declaration"}, actor=ADMIN, reason="Amendment")
        self.assertEqual(len(result["catalogue"]["rules"]), 2)
        self.assertEqual(cat["rules"][0]["requirement"], "Display a tested declaration.")
        self.assertEqual(result["rule"]["verification_status"], "PENDING_LEGAL_REVIEW")
        self.assertEqual(result["rule"]["automation_status"], "DISABLED")
        self.assertEqual(result["rule"]["effective_period"]["legal_status"], "DRAFT")

    def test_create_version_duplicate_rejected(self):
        with self.assertRaises(AdminWorkflowError):
            create_version(make_catalogue(), "TEST_RULE", "TEST_RULE_V1", "TEST_RULE_V1",
                           {}, actor=ADMIN, reason="duplicate")

    def test_create_version_cannot_inject_automation(self):
        with self.assertRaises(AdminWorkflowError):
            create_version(make_catalogue(), "TEST_RULE", "TEST_RULE_V1", "TEST_RULE_V2",
                           {"automation_status": "ENABLED"}, actor=ADMIN, reason="bypass")

    def test_legal_review_approval_records_reference_but_keeps_disabled(self):
        result = record_legal_review(make_catalogue(), "TEST_RULE", "TEST_RULE_V1", "APPROVE",
                                    actor=ADMIN, approval_reference="LEGAL-REVIEW-101",
                                    reason="Qualified review recorded")
        self.assertEqual(result["rule"]["verification_status"], "VERIFIED")
        self.assertEqual(result["rule"]["automation_status"], "DISABLED")
        self.assertEqual(result["rule"]["legal_review"]["approval_reference"], "LEGAL-REVIEW-101")

    def test_legal_review_rejection_keeps_rule_pending_and_disabled(self):
        cat = make_catalogue()
        cat["rules"][0]["automation_status"] = "ENABLED"
        result = record_legal_review(cat, "TEST_RULE", "TEST_RULE_V1", "REJECT",
                                    actor=ADMIN, approval_reference="LEGAL-REVIEW-102",
                                    reason="Source evidence insufficient")
        self.assertEqual(result["rule"]["verification_status"], "PENDING_LEGAL_REVIEW")
        self.assertEqual(result["rule"]["automation_status"], "DISABLED")

    def test_legal_review_requires_reference(self):
        with self.assertRaises(AdminWorkflowError):
            record_legal_review(make_catalogue(), "TEST_RULE", "TEST_RULE_V1", "APPROVE",
                                actor=ADMIN, approval_reference=" ", reason="review")

    def test_legal_review_rejects_unknown_decision(self):
        with self.assertRaises(AdminWorkflowError):
            record_legal_review(make_catalogue(), "TEST_RULE", "TEST_RULE_V1", "MAYBE",
                                actor=ADMIN, approval_reference="LEGAL-1", reason="review")

    def test_activation_blocked_without_legal_verification(self):
        cat = make_catalogue()
        cat["rules"][0]["verification_status"] = "PENDING_LEGAL_REVIEW"
        self.assertIn("LEGAL_VERIFICATION_NOT_APPROVED",
                      activation_blockers(cat, "TEST_RULE", "TEST_RULE_V1", on_date=date(2026, 12, 11)))

    def test_activation_blocked_for_future_rule(self):
        cat = make_catalogue()
        cat["rules"][0]["effective_period"]["effective_from"] = "2027-07-01"
        self.assertIn("FUTURE_EFFECTIVE_DATE",
                      activation_blockers(cat, "TEST_RULE", "TEST_RULE_V1", on_date=date(2026, 12, 11)))

    def test_activation_blocked_for_unverified_scope(self):
        cat = make_catalogue()
        cat["rules"][0]["applicability"]["scope_status"] = "PENDING_LEGAL_REVIEW"
        self.assertIn("APPLICABILITY_SCOPE_NOT_VERIFIED",
                      activation_blockers(cat, "TEST_RULE", "TEST_RULE_V1", on_date=date(2026, 12, 11)))

    def test_enable_requires_approval_reference(self):
        with self.assertRaises(AdminWorkflowError):
            set_automation_status(make_catalogue(), "TEST_RULE", "TEST_RULE_V1", True,
                                  actor=ADMIN, reason="enable", on_date=date(2026, 12, 11))

    def test_enable_passes_when_all_gates_pass(self):
        result = set_automation_status(make_catalogue(), "TEST_RULE", "TEST_RULE_V1", True,
                                       actor=ADMIN, reason="Approved by legal reviewer",
                                       approval_reference="LEGAL-APPROVAL-42", on_date=date(2026, 12, 11))
        self.assertEqual(result["rule"]["automation_status"], "ENABLED")
        self.assertEqual(result["audit_event"]["action"], "RULE_AUTOMATION_ENABLED")

    def test_disable_does_not_need_legal_approval_reference(self):
        cat = make_catalogue()
        cat["rules"][0]["automation_status"] = "ENABLED"
        result = set_automation_status(cat, "TEST_RULE", "TEST_RULE_V1", False,
                                       actor=ADMIN, reason="Emergency disable")
        self.assertEqual(result["rule"]["automation_status"], "DISABLED")

    def test_catalogue_version_conflict_rejected(self):
        with self.assertRaises(AdminWorkflowError):
            add_rule(make_catalogue(), make_rule(), actor=ADMIN, reason="draft",
                     expected_catalogue_version="1.0.0")

    def test_audit_event_contains_actor_and_reason(self):
        candidate = make_rule()
        candidate["version_id"] = "NEW_V1"
        event = add_rule(make_catalogue(), candidate, actor=ADMIN, reason="review requested")["audit_event"]
        self.assertEqual(event["actor_id"], "admin-123")
        self.assertEqual(event["reason"], "review requested")
        self.assertIn("occurred_at", event)

    def test_workflow_does_not_mutate_input_catalogue(self):
        cat = make_catalogue()
        before = copy.deepcopy(cat)
        update_rule(cat, "TEST_RULE", "TEST_RULE_V1", {"admin_note": "x"}, actor=ADMIN, reason="metadata")
        self.assertEqual(cat, before)


if __name__ == "__main__":
    unittest.main()
