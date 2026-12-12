"""Delivery boundary for Member 2 or a configured notification provider.

The caller supplies a sender callable. This module never claims exactly-once delivery:
providers and persistent idempotency storage must enforce that across process restarts.
"""
from app.services.notification_deduplicator import build_idempotency_key


def dispatch_notifications(notifications, sender):
    if not isinstance(notifications, list):
        return {"status": "needs_review", "sent": 0, "failed": 0, "results": [{"status": "needs_review", "reason": "notifications must be a list."}]}
    if not callable(sender):
        return {"status": "not_configured", "sent": 0, "failed": 0, "results": [{"status": "not_configured", "reason": "A delivery adapter is required."}]}

    results = []
    sent = failed = 0
    for item in notifications:
        if not isinstance(item, dict):
            results.append({"status": "needs_review", "reason": "Notification must be an object."})
            continue
        key = build_idempotency_key(item)
        if not key:
            results.append({"status": "needs_review", "reason": "Stable idempotency key fields are missing."})
            continue
        try:
            response = sender(dict(item), key)
            if response is False:
                raise RuntimeError("Delivery adapter rejected notification.")
            sent += 1
            results.append({"status": "accepted", "idempotency_key": key, "provider_result": response})
        except Exception as exc:
            failed += 1
            results.append({"status": "failed", "idempotency_key": key, "retryable": True, "error_type": type(exc).__name__})
    overall = "completed" if failed == 0 else ("partial_failure" if sent else "failed")
    return {"status": overall, "sent": sent, "failed": failed, "results": results, "exactly_once_guaranteed": False}
