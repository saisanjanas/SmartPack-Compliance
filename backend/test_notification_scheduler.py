
from datetime import date, timedelta

from app.services.notification_scheduler import (
    generate_expiry_notifications
)

today = date.today()

products = [
    {
        "product_name": "Mango Juice",
        "expiry_date": (today + timedelta(days=7)).isoformat()
    },
    {
        "product_name": "Milk",
        "expiry_date": (today + timedelta(days=1)).isoformat()
    },
    {
        "product_name": "Biscuits",
        "expiry_date": (today + timedelta(days=60)).isoformat()
    },
    {
        "product_name": "Expired Sauce",
        "expiry_date": (today - timedelta(days=2)).isoformat()
    }
]

results = generate_expiry_notifications(products)

print("\nEXPIRY NOTIFICATION TEST")
print("=======================")

for notification in results:
    print(notification)
