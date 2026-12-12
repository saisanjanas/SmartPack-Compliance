
from app.services.compliance_engine import check_compliance

sample_product = {
    "product_name": "Apple Juice",
    "mrp": 100,
    "net_quantity": "1 L",
    "manufacturer": "ABC Foods"
}

result = check_compliance(sample_product)

print("\nCOMPLIANCE ENGINE OUTPUT")
print("=======================")
print(result)
