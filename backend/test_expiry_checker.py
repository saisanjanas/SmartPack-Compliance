
from datetime import date, timedelta
from app.services.expiry_checker import check_expiry


today = date.today()

test_cases = {
    "Expired product": (today - timedelta(days=5)).isoformat(),
    "Expires today": today.isoformat(),
    "Expires in 10 days": (today + timedelta(days=10)).isoformat(),
    "Expires in 60 days": (today + timedelta(days=60)).isoformat(),
    "Missing expiry date": None,
    "Invalid expiry date": "invalid-date"
}

print("\nEXPIRY CHECKER TEST RESULTS")
print("=" * 45)

for name, expiry_date in test_cases.items():
    result = check_expiry(expiry_date)

    print(f"\nTest: {name}")
    print(f"Result: {result['status']}")
    print(f"Message: {result['message']}")
