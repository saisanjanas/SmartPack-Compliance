
from app.services.gemini_explainer import explain_finding

sample_finding = {
    "rule_id": "R6_05",
    "field": "mrp",
    "extracted_value": "₹100",
    "expected_requirement": "MRP declaration to be checked",
    "result": "needs_review",
    "legal_reference": "Legal Metrology Rules, Rule 6"
}

result = explain_finding(sample_finding)

print("\nGEMINI EXPLANATION TEST")
print("=======================")
print(result)
