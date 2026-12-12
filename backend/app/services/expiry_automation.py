"""Application-level expiry automation orchestration. No database or scheduler ownership."""
from datetime import date, datetime
from app.services.notification_scheduler import generate_expiry_notifications


def prepare_expiry_run(
    products, existing_notifications=None, today=None, reminder_days=None
):
    """Prepare a deterministic notification batch for a caller-owned scheduler.

    This function does not persist, schedule, email, SMS, or push notifications.
    """
    if today is None:
        today = date.today()
    if isinstance(today, datetime) or not isinstance(today, date):
        return {
            "status": "needs_review",
            "notifications": [],
            "duplicates_skipped": 0,
            "needs_review": [{"reason": "today must be a date, not a datetime."}],
        }
    if not isinstance(products, list):
        return {
            "status": "needs_review",
            "notifications": [],
            "duplicates_skipped": 0,
            "needs_review": [{"reason": "products must be a list."}],
        }
    try:
        result = generate_expiry_notifications(
            products, existing_notifications=existing_notifications,
            today=today, return_metadata=True, reminder_days=reminder_days,
        )
    except ValueError as exc:
        return {
            "status": "needs_review",
            "notifications": [],
            "duplicates_skipped": 0,
            "needs_review": [{"reason": str(exc)}],
            "generated_on": today.isoformat(),
            "delivery_performed": False,
            "persistence_performed": False,
        }
    return {
        "status": "ready" if not result["needs_review"] else "ready_with_review",
        **result,
        "generated_on": today.isoformat(),
        "delivery_performed": False,
        "persistence_performed": False,
        "reminder_days": list(reminder_days) if reminder_days is not None else [30, 7, 1],
    }
