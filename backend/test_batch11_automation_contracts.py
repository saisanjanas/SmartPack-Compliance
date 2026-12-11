import unittest
from datetime import date, datetime, timedelta
from unittest.mock import patch

from app.services.expiry_automation import prepare_expiry_run
from app.services.notification_delivery import dispatch_notifications
from app.services.admin_compliance_projection import build_admin_compliance_view
from app.services.gemini_explainer import _timeout_ms, _generate_gemini_text


class TestExpiryAutomation(unittest.TestCase):
    def test_prepare_is_non_persistent_and_deterministic(self):
        today = date(2026, 12, 11)
        product = {"product_id": "P1", "product_name": "Juice", "expiry_date": (today + timedelta(days=7)).isoformat()}
        result = prepare_expiry_run([product], today=today)
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["notifications"][0]["reminder_days"], 7)
        self.assertFalse(result["delivery_performed"])
        self.assertFalse(result["persistence_performed"])

    def test_invalid_date_argument_requires_review(self):
        result = prepare_expiry_run([], today=datetime(2026, 12, 11))
        self.assertEqual(result["status"], "needs_review")

    def test_non_list_products_requires_review(self):
        self.assertEqual(prepare_expiry_run(None)["status"], "needs_review")


class TestNotificationDelivery(unittest.TestCase):
    def setUp(self):
        self.item = {"product_id": "P1", "expiry_date": "2026-12-18", "reminder_days": 7}

    def test_missing_adapter_does_not_claim_delivery(self):
        result = dispatch_notifications([self.item], None)
        self.assertEqual(result["status"], "not_configured")
        self.assertEqual(result["sent"], 0)

    def test_success_passes_idempotency_key(self):
        calls = []
        result = dispatch_notifications([self.item], lambda item, key: calls.append(key) or {"accepted": True})
        self.assertEqual(result["sent"], 1)
        self.assertEqual(calls, ["EXPIRY:P1:2026-12-18:7"])
        self.assertFalse(result["exactly_once_guaranteed"])

    def test_provider_exception_is_reported_without_crash(self):
        result = dispatch_notifications([self.item], lambda *_: (_ for _ in ()).throw(TimeoutError()))
        self.assertEqual(result["failed"], 1)
        self.assertTrue(result["results"][0]["retryable"])

    def test_invalid_item_is_reviewed(self):
        result = dispatch_notifications([{}], lambda *_: True)
        self.assertEqual(result["sent"], 0)
        self.assertEqual(result["results"][0]["status"], "needs_review")


class TestAdminProjection(unittest.TestCase):
    def test_projection_preserves_engine_decision(self):
        report = {"compliance_status": "needs_review", "evaluation_state": "NO_USABLE_RULES", "results": []}
        view = build_admin_compliance_view(report)
        self.assertEqual(view["compliance_status"], "needs_review")
        self.assertEqual(view["decision_source"], "rule_engine")

    def test_invalid_status_is_downgraded_to_review(self):
        self.assertEqual(build_admin_compliance_view({"status": "approved"})["compliance_status"], "needs_review")

    def test_original_report_is_not_modified(self):
        report = {"compliance_status": "non_compliant", "results": [{"field": "mrp", "result": "fail"}]}
        before = repr(report)
        build_admin_compliance_view(report)
        self.assertEqual(repr(report), before)


class TestGeminiRuntimeHardening(unittest.TestCase):
    def test_invalid_timeout_uses_default(self):
        with patch.dict("os.environ", {"GEMINI_TIMEOUT_MS": "not-a-number"}):
            self.assertEqual(_timeout_ms(), 15000)

    def test_out_of_range_timeout_uses_default(self):
        with patch.dict("os.environ", {"GEMINI_TIMEOUT_MS": "999999"}):
            self.assertEqual(_timeout_ms(), 15000)

    def test_timeout_override_is_bounded(self):
        with patch.dict("os.environ", {"GEMINI_TIMEOUT_MS": "30000"}):
            self.assertEqual(_timeout_ms(), 30000)


if __name__ == "__main__":
    unittest.main()
