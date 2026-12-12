# Batch 20 — Integration Contract

## Ownership

Member 3 provides deterministic rule evaluation and product-applicability assessment services. Member 2 remains owner of API routes, database persistence, authentication, OCR infrastructure and inspection storage. Member 1 remains owner of frontend presentation.

## Rule applicability contract

`evaluate_rule_applicability(rule, product_data, on_date=None, require_verified_scope=True)`

The service is pure with respect to supplied rule and product dictionaries: it does not mutate them and does not enable rules.

Status mapping:

| Service status | Meaning | Engine treatment |
|---|---|---|
| `APPLICABLE` | Explicit category/scope and conditions match, with no configured exemption applying | Run deterministic validators |
| `NOT_APPLICABLE` | Explicit category/condition mismatch or structured exemption applies | Do not run that rule's validators |
| `NEEDS_REVIEW` | Required facts/configuration are missing, malformed, conflicting or not machine-readable | Do not run validators |
| `NOT_AUTHORIZED` | Legal verification or automation gate is not satisfied | Do not run validators |
| `NOT_YET_EFFECTIVE` | Effective date is in the future | Do not run validators |
| `EXPIRED` | Rule effective period has ended | Do not run validators |

Missing values are never interpreted as false. The Rule 3 scope policy is currently `PENDING_LEGAL_REVIEW` with automation `DISABLED`; its computed scope status is provisional and cannot authorize the engine to skip a Chapter II rule. A missing `exists` fact is `NEEDS_REVIEW`, not `NOT_APPLICABLE`.

## Condition schema

Each condition is an object:

```json
{
  "field": "is_imported",
  "operator": "is_true"
}
```

Allowed operators: `equals`, `not_equals`, `in`, `exists`, `is_true`, `is_false`.

For `equals`, `not_equals` and `in`, a `value` is required. `in` requires a non-empty list. Boolean operators require actual JSON booleans in product data.

Conditions in a list are ANDed. A definite mismatch is sufficient to establish that the conjunction does not apply. If no mismatch is established but at least one required fact is unknown, the result is `NEEDS_REVIEW`.

## Category schema

`applicability.product_categories` is optional. If supplied, it must be a non-empty list of non-empty strings. Product data must contain one of these explicit fields:

1. `regulatory_product_category`
2. `product_category`
3. `commodity_category`
4. `food_category`

Values are normalized for case, spaces and hyphens, then compared exactly. There is no fuzzy matching or automatic product classification. If multiple supplied category fields conflict, the result is `NEEDS_REVIEW`.

## Exemption schema

An exemption is not executable if it is only descriptive text. A structured exemption must have:

```json
{
  "exemption_id": "EXAMPLE_EXEMPTION_ID",
  "reason": "Legally reviewed reason text",
  "conditions": [
    {
      "field": "buyer_type",
      "operator": "equals",
      "value": "INDUSTRIAL"
    }
  ]
}
```

This is a schema example only, not a statement that this exemption exists in law. Actual exemptions require legal review, a source citation and approved rule configuration before automation.

Multiple exemption entries are treated as alternatives (OR). Conditions within each exemption are ANDed. A satisfied structured exemption means the rule requirement is not applicable to that product. Unknown facts require review unless another configured exemption is explicitly satisfied.

## Compliance engine contract

`check_compliance(product_data, on_date=None)` accepts a structured product dictionary. The optional date supports deterministic tests and controlled evaluation.

The engine remains the only authority for overall compliance status. Gemini is not called by this service and cannot modify its result.

Overall status values:
- `compliant`
- `non_compliant`
- `needs_review`

Finding-level values:
- `pass`
- `fail`
- `warning`
- `needs_review`
- `not_applicable`

A warning is not a legal pass. An all-`not_applicable` result set is not compliant. No usable rules produces `needs_review` and `evaluation_state=NO_USABLE_RULES`.

## Product applicability contract

`assess_product_applicability(product_data, infant_nutrition_rule=None, on_date=None, rules=None)` returns assessments only. It always returns `overall_compliance_status=not_evaluated`.

`rules` is an optional list of rule dictionaries to assess individually. The response adds `rule_applicability_assessments`, each containing `rule_id`, `version_id`, `status` and `reason`.

The existing `legal_metrology_chapter_ii_scope` and `fssai_infant_nutrition_exemption` outputs are preserved. The Legal Metrology scope object includes `decision_authorized`; Member 2 and Member 1 must not interpret a provisional `NOT_APPLICABLE` as a legal exclusion unless this flag is true.

## Member 2 integration requirements

- Map persisted product/OCR data to explicit category and condition fields.
- Preserve the difference between missing, null, false and empty-string values.
- Preserve field-level OCR confidence separately from extracted values.
- Supply explicit evaluation date/time policy at the API boundary; Member 3 accepts a date, not a timestamp, for legal effective-date comparisons.
- Persist finding result, rule ID, version ID, field, evidence, legal reference, explanation and confidence according to the existing inspection-result schema.
- Do not persist `NOT_APPLICABLE` as a product-wide pass.
- Do not create duplicate legal-rule or inspection tables.

## Member 1 integration requirements

Display:
- overall compliance status,
- finding-level result,
- rule ID and version ID,
- field checked and extracted value,
- expected requirement,
- explanation,
- legal reference and source evidence,
- confidence where supplied,
- review-required state.

Do not translate a finding-level `not_applicable` into an overall compliant badge. Do not present the separate applicability assessment as a compliance result.

## Current integration state

This contract is ready for handoff. It does not claim that Member 1 or Member 2 integrations have been performed. Live API/database/frontend/staging acceptance remains a cross-member task.
