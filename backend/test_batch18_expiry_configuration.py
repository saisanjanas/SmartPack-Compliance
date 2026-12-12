import unittest
from datetime import date, timedelta

from app.services.notification_scheduler import generate_expiry_notifications
from app.services.expiry_automation import prepare_expiry_run


class Batch18ExpiryConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 12, 11)

    def product(self, days):
        return [{
            "product_id": "P-100",
            "product_name": "Mango Juice",
            "expiry_date": (self.today + timedelta(days=days)).isoformat(),
        }]

    def test_default_reminder_schedule_is_unchanged(self):
        for days in (30, 7, 1):
            result = generate_expiry_notifications(self.product(days), today=self.today)
            self.assertEqual(len(result), 1)

    def test_custom_reminder_schedule(self):
        result = generate_expiry_notifications(
            self.product(14), today=self.today, reminder_days=[14, 3]
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["reminder_days"], 14)

    def test_non_configured_day_does_not_generate_reminder(self):
        result = generate_expiry_notifications(
            self.product(14), today=self.today, reminder_days=[7, 1]
        )
        self.assertEqual(result, [])

    def test_invalid_empty_schedule_is_rejected(self):
        with self.assertRaises(ValueError):
            generate_expiry_notifications(self.product(14), today=self.today, reminder_days=[])

    def test_invalid_non_integer_schedule_is_rejected(self):
        with self.assertRaises(ValueError):
            generate_expiry_notifications(self.product(14), today=self.today, reminder_days=[7, "1"])

    def test_boolean_is_not_accepted_as_integer(self):
        with self.assertRaises(ValueError):
            generate_expiry_notifications(self.product(14), today=self.today, reminder_days=[True])

    def test_schedule_bounds_are_enforced(self):
        for value in (0, 366):
            with self.subTest(value=value), self.assertRaises(ValueError):
                generate_expiry_notifications(self.product(14), today=self.today, reminder_days=[value])

    def test_duplicate_schedule_values_are_rejected(self):
        with self.assertRaises(ValueError):
            generate_expiry_notifications(self.product(14), today=self.today, reminder_days=[7, 7])

    def test_invalid_configuration_becomes_needs_review_in_orchestrator(self):
        result = prepare_expiry_run(self.product(14), today=self.today, reminder_days=[])
        self.assertEqual(result["status"], "needs_review")
        self.assertEqual(result["notifications"], [])
        self.assertFalse(result["delivery_performed"])

    def test_custom_schedule_is_reported_in_run_metadata(self):
        result = prepare_expiry_run(self.product(14), today=self.today, reminder_days=[14, 3])
        self.assertEqual(result["reminder_days"], [14, 3])
        self.assertEqual(len(result["notifications"]), 1)

    def test_expired_alert_still_generated_with_custom_schedule(self):
        result = generate_expiry_notifications(self.product(-1), today=self.today, reminder_days=[14])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["reminder_days"], "expired")

    def test_deduplication_respects_custom_reminder_key(self):
        first = generate_expiry_notifications(self.product(14), today=self.today, reminder_days=[14])
        second = generate_expiry_notifications(
            self.product(14), existing_notifications=first, today=self.today,
            reminder_days=[14], return_metadata=True,
        )
        self.assertEqual(second["notifications"], [])
        self.assertEqual(second["duplicates_skipped"], 1)


if __name__ == "__main__":
    unittest.main()
