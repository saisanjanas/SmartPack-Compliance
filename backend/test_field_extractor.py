
from app.services.field_extractor import extract_product_fields

sample_ocr_text = """
ABC FOODS PRIVATE LIMITED
Manufactured by: ABC Foods, Kolkata
Product: Mango Juice
Net Quantity: 1 L
MRP: Rs. 100.00
Best Before: 6 Months
Customer Care: 1800123456
"""

result = extract_product_fields(sample_ocr_text)

print("\nOCR FIELD EXTRACTION TEST")
print("=========================")
print(result)
