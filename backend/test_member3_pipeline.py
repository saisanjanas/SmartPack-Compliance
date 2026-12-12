
from app.services.field_extractor import extract_product_fields
from app.services.compliance_engine import (
    assess_field_completeness,
    check_compliance
)

# Simulated OCR text for testing only
sample_ocr_text = """
ABC FOODS PRIVATE LIMITED
Manufactured by: ABC Foods, Kolkata
Product: Mango Juice
Net Quantity: 1 L
MRP: Rs. 100.00
Best Before: 6 Months
Customer Care: 1800123456
"""

print("\nSMARTPACK MEMBER 3 PIPELINE")
print("=" * 45)

# Step 1: Extract fields
extraction = extract_product_fields(sample_ocr_text)
product_data = extraction["extracted_fields"]

print("\n1. EXTRACTED PRODUCT DATA")
print(product_data)

# Step 2: Preliminary field assessment
assessment = assess_field_completeness(product_data)

print("\n2. PRELIMINARY FIELD ASSESSMENT")
print("Fields detected:", assessment["fields_detected"])
print("Fields not detected:", assessment["fields_not_detected"])

for item in assessment["results"]:
    print(
        item["rule_id"],
        "-",
        item["field_checked"],
        "-",
        item["field_status"],
        "-",
        item["result"]
    )

# Step 3: Verified-rule compliance check
compliance = check_compliance(product_data)

print("\n3. LEGAL COMPLIANCE CHECK")
print(compliance)

print("\n4. PIPELINE SUMMARY")
print("Extraction: Completed")
print("Preliminary assessment: Completed")
print("Legal review: Required")
print("Simulated OCR input: Yes")
