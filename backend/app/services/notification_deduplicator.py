def build_idempotency_key(notification):
    """
    Build a stable key for one product's expiry reminder.
    """

    required_fields = (
        "product_id",
        "expiry_date",
        "reminder_days",
    )

    if not isinstance(notification, dict):
        return None

    if any(
        notification.get(field) in (None, "")
        for field in required_fields
    ):
        return None

    return (
        f"EXPIRY:{notification['product_id']}:"
        f"{notification['expiry_date']}:"
        f"{notification['reminder_days']}"
    )


def deduplicate_notifications(
    existing_notifications,
    candidate_notifications,
):
    """
    Remove candidates that already exist or repeat
    another candidate in the same scheduler run.

    Does not send notifications or modify a database.
    """

    existing_notifications = existing_notifications or []
    candidate_notifications = candidate_notifications or []

    known_keys = set()
    unique_notifications = []
    needs_review = []
    duplicates_skipped = 0

    for notification in existing_notifications:
        key = build_idempotency_key(notification)

        if key:
            known_keys.add(key)

    for notification in candidate_notifications:
        key = build_idempotency_key(notification)

        if not key:
            needs_review.append({
                "notification": notification,
                "reason": "Missing product_id, expiry_date or reminder_days.",
            })
            continue

        if key in known_keys:
            duplicates_skipped += 1
            continue

        notification = dict(notification)
        notification["idempotency_key"] = key

        unique_notifications.append(notification)
        known_keys.add(key)

    return {
        "notifications": unique_notifications,
        "duplicates_skipped": duplicates_skipped,
        "needs_review": needs_review,
    }