
from datetime import date, datetime

from app.services.notification_deduplicator import (
    deduplicate_notifications,
)


REMINDER_DAYS = [30, 7, 1]


def _validate_reminder_days(reminder_days):
    """Return a normalized reminder schedule or raise ValueError."""
    if not isinstance(reminder_days, (list, tuple)) or not reminder_days:
        raise ValueError("reminder_days must be a non-empty list or tuple.")
    normalized = []
    for value in reminder_days:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("Each reminder day must be a positive integer.")
        if value < 1 or value > 365:
            raise ValueError("Reminder days must be between 1 and 365.")
        if value in normalized:
            raise ValueError("Reminder days must not contain duplicates.")
        normalized.append(value)
    return sorted(normalized, reverse=True)


def generate_expiry_notifications(
    products,
    existing_notifications=None,
    today=None,
    return_metadata=False,
    reminder_days=None,
):
    """
    Generate expiry notification candidates.

    Supports:
    - 30, 7 and 1-day reminders
    - Expired-product alerts
    - Duplicate prevention
    - Review of products without stable IDs

    Does not send emails or write to a database.

    Default return value remains a list for compatibility
    with existing callers.

    Set return_metadata=True to receive deduplication
    statistics and review records. Reminder days are configurable
    per call; the default remains 30, 7 and 1.
    """

    today = today or date.today()
    configured_reminder_days = _validate_reminder_days(
        REMINDER_DAYS if reminder_days is None else reminder_days
    )

    candidates = []
    needs_review = []

    for product in products:
        if not isinstance(product, dict):
            needs_review.append({
                "product": product,
                "reason": "Product record must be a structured object.",
            })
            continue

        product_id = product.get("product_id")
        name = product.get("product_name", "Unknown product")
        expiry_date = product.get("expiry_date")

        if not product_id:
            needs_review.append({
                "product": product,
                "reason": "Stable product_id is required for deduplication.",
            })
            continue

        if not expiry_date:
            continue

        try:
            expiry = datetime.strptime(
                expiry_date, "%Y-%m-%d"
            ).date()
        except (ValueError, TypeError):
            needs_review.append({
                "product_id": product_id,
                "reason": "Expiry date is missing or invalid.",
            })
            continue

        remaining_days = (expiry - today).days

        if remaining_days in configured_reminder_days:
            reminder_days = remaining_days
            status = "pending"
            message = (
                f"{name} expires in {remaining_days} day(s)."
            )

        elif remaining_days < 0:
            reminder_days = "expired"
            status = "urgent"
            message = f"{name} has expired."

        else:
            continue

        candidates.append({
            "product_id": product_id,
            "product_name": name,
            "expiry_date": expiry_date,
            "days_remaining": remaining_days,
            "reminder_days": reminder_days,
            "notification": message,
            "status": status,
        })

    result = deduplicate_notifications(
        existing_notifications or [],
        candidates,
    )

    result["needs_review"] = (
        needs_review + result["needs_review"]
    )

    if return_metadata:
        return result

    return result["notifications"]
