
import unittest
from datetime import date

from app.services import regulatory_rule_manager as rm


def make_rule(
    verification="VERIFIED",
    automation="ENABLED",
    legal_status="IN_FORCE",
    effective_from="2026-01-01",
    effective_until=None,
):
    return {
        "rule_id": "TEST_RULE",
        "version_id": "TEST_RULE_V1",
        "framework": "LEGAL_METROLOGY",
        "requirement": "Test legal requirement",
        "legal_reference": {
            "sub_clause": "Rule 6"
        },
        "applicability": {
            "scope_status": "VERIFIED",
            "conditions": [
                {"field": "is_test_product", "operator": "is_true"}
            ]
        },
        "effective_period": {
            "effective_from": effective_from,
            "effective_until": effective_until,
            "legal_status": legal_status,
        },
        "source_evidence": {
            "official_source": "https://example.com/official.pdf"
        },
        "verification_status": verification,
        "automation_status": automation,
        "validation": {
            "method": "CHECKS",
            "checks": [{"field": "test_field", "type": "PRESENT"}],
        },
    }


class TestRegulatoryRuleSafeguards(unittest.TestCase):

    def test_verified_enabled_effective_rule_is_accepted(self):
        rule = make_rule()
        self.assertTrue(
            rm.is_rule_effective(rule, date(2026, 12, 10))
        )

    def test_missing_validation_configuration_is_rejected(self):
        rule = make_rule()
        rule.pop("validation")
        self.assertFalse(rm.is_rule_effective(rule, date(2026, 12, 10)))

    def test_pending_legal_verification_is_rejected(self):
        rule = make_rule(verification="PENDING_LEGAL_REVIEW")
        self.assertFalse(
            rm.is_rule_effective(rule, date(2026, 12, 10))
        )

    def test_disabled_automation_is_rejected(self):
        rule = make_rule(automation="DISABLED")
        self.assertFalse(
            rm.is_rule_effective(rule, date(2026, 12, 10))
        )

    def test_pending_engine_support_is_rejected(self):
        rule = make_rule(automation="PENDING_ENGINE_SUPPORT")
        self.assertFalse(
            rm.is_rule_effective(rule, date(2026, 12, 10))
        )

    def test_future_rule_is_not_effective_early(self):
        rule = make_rule(
            legal_status="SCHEDULED",
            effective_from="2027-07-01"
        )
        self.assertFalse(
            rm.is_rule_effective(rule, date(2026, 12, 10))
        )

    def test_repealed_rule_is_rejected(self):
        rule = make_rule(legal_status="REPEALED")
        self.assertFalse(
            rm.is_rule_effective(rule, date(2026, 12, 10))
        )

    def test_superseded_rule_is_rejected(self):
        rule = make_rule(legal_status="SUPERSEDED")
        self.assertFalse(
            rm.is_rule_effective(rule, date(2026, 12, 10))
        )

    def test_rule_after_end_date_is_rejected(self):
        rule = make_rule(effective_until="2026-06-30")
        self.assertFalse(
            rm.is_rule_effective(rule, date(2026, 12, 10))
        )

    def test_rule_before_effective_date_is_rejected(self):
        rule = make_rule(effective_from="2027-01-01")
        self.assertFalse(
            rm.is_rule_effective(rule, date(2026, 12, 10))
        )

    def test_fssai_infant_exemption_is_blocked_before_effective_date(self):
        rule = make_rule(
            verification="PENDING_LEGAL_REVIEW",
            automation="DISABLED",
            legal_status="SCHEDULED",
            effective_from="2027-07-01"
        )
        rule["rule_id"] = "FSSAI_LD_5_3_B_IV_INFANT_NUTRITION"
        rule["framework"] = "FSSAI"

        self.assertFalse(
            rm.is_rule_effective(rule, date(2026, 12, 10))
        )

    def test_fssai_infant_exemption_remains_blocked_after_effective_date(self):
        rule = make_rule(
            verification="PENDING_LEGAL_REVIEW",
            automation="DISABLED",
            legal_status="SCHEDULED",
            effective_from="2027-07-01"
        )
        rule["rule_id"] = "FSSAI_LD_5_3_B_IV_INFANT_NUTRITION"
        rule["framework"] = "FSSAI"

        self.assertFalse(
            rm.is_rule_effective(rule, date(2027, 7, 1))
        )


if __name__ == "__main__":
    unittest.main()
