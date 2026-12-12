import unittest

from app.services.notification_deduplicator import (
    build_idempotency_key,
    deduplicate_notifications,
)


class TestNotificationDeduplicator(unittest.TestCase):

    def setUp(self):
        self.notification = {
            "product_id": "PROD001",
            "expiry_date": "2026-12-30",
            "reminder_days": 7,
            "status": "pending",
        }

    def test_builds_stable_idempotency_key(self):
        key = build_idempotency_key(self.notification)
        self.assertEqual(
            key, "EXPIRY:PROD001:2026-12-30:7"
        )

    def test_repeated_candidate_is_removed(self):
        result = deduplicate_notifications(
            [],
            [self.notification, self.notification],
        )
        self.assertEqual(len(result["notifications"]), 1)
        self.assertEqual(result["duplicates_skipped"], 1)

    def test_existing_notification_is_not_recreated(self):
        result = deduplicate_notifications(
            [self.notification],
            [self.notification],
        )
        self.assertEqual(len(result["notifications"]), 0)
        self.assertEqual(result["duplicates_skipped"], 1)

    def test_different_reminder_days_are_distinct(self):
        second = dict(self.notification)
        second["reminder_days"] = 30

        result = deduplicate_notifications(
            [],
            [self.notification, second],
        )
        self.assertEqual(len(result["notifications"]), 2)

    def test_different_products_are_distinct(self):
        second = dict(self.notification)
        second["product_id"] = "PROD002"

        result = deduplicate_notifications(
            [],
            [self.notification, second],
        )
        self.assertEqual(len(result["notifications"]), 2)

    def test_missing_fields_require_review(self):
        incomplete = {"product_id": "PROD001"}

        result = deduplicate_notifications([], [incomplete])

        self.assertEqual(len(result["notifications"]), 0)
        self.assertEqual(len(result["needs_review"]), 1)

    def test_empty_candidates_return_empty_result(self):
        result = deduplicate_notifications([], [])

        self.assertEqual(result["notifications"], [])
        self.assertEqual(result["duplicates_skipped"], 0)


if __name__ == "__main__":
    unittest.main()