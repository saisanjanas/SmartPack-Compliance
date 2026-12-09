

from datetime import date, datetime


def generate_expiry_notifications(products):
    """
    Generate notification candidates for products
    expiring within 30, 7 or 1 day.

    This prepares reminders; it does not send them.
    """

    notifications = []

    reminder_days = [30, 7, 1]

    for product in products:
        name = product.get("product_name", "Unknown product")
        expiry_date = product.get("expiry_date")

        if not expiry_date:
            continue

        try:
            expiry = datetime.strptime(
                expiry_date, "%Y-%m-%d"
            ).date()
        except (ValueError, TypeError):
            continue

        remaining_days = (expiry - date.today()).days

        if remaining_days in reminder_days:
            notifications.append({
                "product_name": name,
                "expiry_date": expiry_date,
                "days_remaining": remaining_days,
                "notification": (
                    f"{name} expires in {remaining_days} day(s)."
                ),
                "status": "pending"
            })

        elif remaining_days < 0:
            notifications.append({
                "product_name": name,
                "expiry_date": expiry_date,
                "days_remaining": remaining_days,
                "notification": f"{name} has expired.",
                "status": "urgent"
            })

    return notifications
