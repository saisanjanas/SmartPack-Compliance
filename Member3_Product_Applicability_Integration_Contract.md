# Member 3 Product Applicability Integration Contract — Batch 8

## Purpose
This contract defines the Member 3 applicability-assessment helper. It is not a compliance decision and does not enable regulatory automation.

## Module
`app.services.product_applicability.assess_product_applicability`

## Function
```python
assess_product_applicability(
    product_data: dict,
    infant_nutrition_rule: dict | None = None,
    on_date: date | None = None
) -> dict
```

## Input ownership
Member 2 / upstream product and OCR services provide product facts. Do not infer missing values.

### Legal Metrology scope inputs
- `package_quantity`: positive numeric quantity. Boolean values are invalid.
- `package_unit`: supported unit string (`kg`, `g`, `litre`/`liter`, `l`, `ml` and supported aliases).
- `commodity_category`: optional category string used only for the configured special-bag condition.
- `package_type`: optional package type string.
- `buyer_type`: explicit category such as `RETAIL`, `INDUSTRIAL`, or `INSTITUTIONAL`.
- `purchased_directly_from_manufacturer`: explicit boolean when industrial/institutional exclusion is considered.
- `intended_for_buyer_use`: explicit boolean when industrial/institutional exclusion is considered.

Missing or uncertain facts produce `NEEDS_REVIEW`. This scope assessment covers only configured Chapter II Rule 3 exclusions. `NOT_APPLICABLE` here is not a total Legal Metrology exemption and does not remove FSSAI obligations.

### FSSAI infant-nutrition exemption inputs
- `food_category`: non-empty text.
- `is_infant_nutrition`: explicit boolean. It must come from a verified upstream classification or human review; this helper does not classify the product.
- `infant_nutrition_rule`: exact rule object with rule ID `FSSAI_LD_5_3_B_IV_INFANT_NUTRITION`, verification status, automation status and effective period.

The current project catalogue marks this FSSAI rule `PENDING_LEGAL_REVIEW` and `DISABLED`. Therefore it is not authorized for production use. The evaluator's enabled-rule test fixture is isolated test data only; do not change the real catalogue to match it.

## Output
- `legal_metrology_chapter_ii_scope`: independent scope result.
- `fssai_infant_nutrition_exemption`: independent exemption result or `not_evaluated`.
- `overall_compliance_status`: always `not_evaluated`.
- `review_required`: true when an assessment is uncertain.
- `safeguards`: explicit non-overriding guarantees.

## Integration rules
1. Do not map this output to `compliant` or `non_compliant`.
2. Do not treat a Chapter II scope exclusion as a complete legal exemption.
3. Do not let an FSSAI exemption override Legal Metrology findings, or vice versa.
4. Do not infer booleans from strings such as `"true"`, `"false"`, `1`, or `0`.
5. Keep missing or unverified facts in manual review.
6. Member 2 routes, database schemas and OCR infrastructure are unchanged by Batch 8.

## Legal status
This is a software integration contract, not legal advice or a legal verification record. The existing policy itself remains `PENDING_ENGINE_IMPLEMENTATION` / `DISABLED`; verify current primary law and subsequent amendments before any production activation.
