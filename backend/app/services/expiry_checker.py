
from datetime import date, datetime


def check_expiry(expiry_date, warning_days=30):
    """
    Check whether a product is expired or nearing expiry.

    Accepted date format: YYYY-MM-DD
    """

    if not expiry_date:
        return {
            "status": "needs_review",
            "message": "Expiry date is missing."
        }

    try:
        expiry = datetime.strptime(
            expiry_date, "%Y-%m-%d"
        ).date()
    except (ValueError, TypeError):
        return {
            "status": "needs_review",
            "message": "Invalid expiry date. Use YYYY-MM-DD."
        }

    today = date.today()
    remaining_days = (expiry - today).days

    if remaining_days < 0:
        return {
            "status": "expired",
            "days_remaining": remaining_days,
            "message": "Product has passed its expiry date."
        }

    if remaining_days == 0:
        return {
            "status": "expires_today",
            "days_remaining": 0,
            "message": "Product expires today."
        }

    if remaining_days <= warning_days:
        return {
            "status": "expiring_soon",
            "days_remaining": remaining_days,
            "message": "Product is nearing its expiry date."
        }

    return {
        "status": "safe",
        "days_remaining": remaining_days,
        "message": "Product is within its expiry date."
    }
