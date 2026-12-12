
import unittest
from datetime import date, timedelta

from app.services.notification_scheduler import generate_expiry_notifications


class TestNotificationSchedulerIntegration(unittest.TestCase):

    def setUp(self):
        self.today = date(2026, 12, 10)

    def make_product(self, product_id, days_remaining):
        return {
            "product_id": product_id,
            "product_name": f"Product {product_id}",
            "expiry_date": (
                self.today + timedelta(days=days_remaining)
            ).isoformat(),
        }

    def test_due_reminder_is_generated(self):
        products = [self.make_product("P001", 30)]

        result = generate_expiry_notifications(
            products, today=self.today
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["reminder_days"], 30)

    def test_existing_reminder_is_not_generated_again(self):
        product = self.make_product("P001", 30)

        existing = [{
            "product_id": "P001",
            "expiry_date": product["expiry_date"],
            "reminder_days": 30,
        }]

        result = generate_expiry_notifications(
            [product],
            existing_notifications=existing,
            today=self.today,
        )

        self.assertEqual(result, [])

    def test_duplicate_products_in_same_batch_are_deduplicated(self):
        product = self.make_product("P001", 7)

        result = generate_expiry_notifications(
            [product, product],
            today=self.today,
        )

        self.assertEqual(len(result), 1)

    def test_expired_alert_is_generated(self):
        product = self.make_product("P002", -1)

        result = generate_expiry_notifications(
            [product], today=self.today
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["status"], "urgent")
        self.assertEqual(result[0]["reminder_days"], "expired")

    def test_existing_expired_alert_is_not_repeated(self):
        product = self.make_product("P002", -1)

        existing = [{
            "product_id": "P002",
            "expiry_date": product["expiry_date"],
            "reminder_days": "expired",
        }]

        result = generate_expiry_notifications(
            [product],
            existing_notifications=existing,
            today=self.today,
        )

        self.assertEqual(result, [])

    def test_missing_product_id_requires_review(self):
        product = {
            "product_name": "Product without ID",
            "expiry_date": (
                self.today + timedelta(days=30)
            ).isoformat(),
        }

        result = generate_expiry_notifications(
            [product],
            today=self.today,
            return_metadata=True,
        )

        self.assertEqual(len(result["notifications"]), 0)
        self.assertEqual(len(result["needs_review"]), 1)


if __name__ == "__main__":
    unittest.main()

