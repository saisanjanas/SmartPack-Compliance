# Batch 20 — Compliance Engine and Product Applicability

## Scope

Batch 20 completes two Member 3 feature areas:

1. **Regulatory rule evaluation** — strict rule eligibility, deterministic validator dispatch, structured findings, aggregation and safe handling of uncertain inputs.
2. **Product applicability and exemptions** — category scope, machine-readable applicability conditions, effective periods, structured exemptions, Legal Metrology scope and the configured FSSAI infant-nutrition exemption.

This batch does not research or approve new legal requirements. It does not change the regulatory catalogue, legal verification status, automation status, source evidence or effective dates.

## Audit findings from the supplied project archive

The supplied archive contained 365 passing tests before Batch 20 changes. The code review identified the following gaps:

- `rule_evaluator.check_conditions` treated an absent value for the `exists` operator as a failed applicability condition, which could incorrectly turn missing data into `not_applicable`.
- Applicability evaluation did not enforce the catalogue's `product_categories`.
- Descriptive exemption strings were not consistently prevented from being used as executable conditions.
- Rule activation validation did not verify that the configured validator method and check definitions were supported.
- The engine had a dedicated Rule 6(10A) path but did not route the configured FSSAI infant-nutrition exemption through its exemption evaluator.
- The general numeric parser could extract a number from arbitrary text instead of requiring a complete numeric value.
- Invalid product payloads and invalid evaluation dates needed a consistent review response.
- Applicability decisions needed a reusable, explicit, non-mutating service so the engine and admin workflow could share the same rules.

## Implemented changes

### 1. Shared applicability engine

New file: `backend/app/services/applicability_engine.py`

Public functions:

- `evaluate_conditions(conditions, product_data)`
- `evaluate_rule_applicability(rule, product_data, on_date=None, require_verified_scope=True)`

Supported statuses:

- `APPLICABLE`
- `NOT_APPLICABLE`
- `NEEDS_REVIEW`
- `NOT_AUTHORIZED`
- `NOT_YET_EFFECTIVE`
- `EXPIRED`

Supported condition operators remain the catalogue's existing operators:

- `equals`
- `not_equals`
- `in`
- `exists`
- `is_true`
- `is_false`

Rules:
- AND conditions require explicit product facts.
- A missing or unreadable fact produces `NEEDS_REVIEW`, not an exclusion.
- An explicit condition mismatch can establish `NOT_APPLICABLE`.
- For AND conditions, an explicit mismatch is decisive even if another condition is unknown.
- Boolean conditions require actual booleans; truthy strings and integers are not coerced.
- Product categories are exact normalized category matches, not fuzzy guesses.
- Conflicting category fields require review.
- An empty configured category list requires review.
- A descriptive exemption string cannot authorize an exclusion.
- Exemptions must be structured objects with a stable `exemption_id`, reason and machine-readable conditions.
- If any configured exemption is explicitly satisfied, the rule is not applicable under that exemption.
- Unknown exemption facts require review unless another structured exemption is explicitly satisfied.
- Evaluation does not mutate the rule or product payload.
- Effective dates and legal status are checked when present; governed rules must have effective-period metadata, legal verification, automation enablement and verified scope.

### 2. Deterministic rule evaluator hardening

Updated: `backend/app/services/rule_evaluator.py`

- Uses the shared applicability service for governed rules.
- Preserves legacy unit-test fixture compatibility for records without catalogue governance metadata.
- Rejects malformed field paths and malformed check definitions safely.
- Numeric parsing now requires a complete numeric string and rejects embedded values, malformed comma grouping, booleans and non-finite numbers.
- Allowed-value checks use strict type-aware equality.
- Regex patterns and values have bounded lengths.
- OCR confidence can be retained in the structured finding when a confidence field is configured.
- Malformed finding collections aggregate to `needs_review`.
- Warnings and all-not-applicable result sets cannot become an overall compliant result.

### 3. Rule activation validation

Updated: `backend/app/services/regulatory_rule_manager.py`

Before a rule can be considered usable, validation now checks:

- Effective-from and effective-until dates and their ordering.
- Product-category configuration.
- Structured exemption definitions and their conditions.
- Supported validation methods.
- Supported validator types and required configuration.
- Regex validity and size bounds.
- Numeric boundaries, finite values and minimum/maximum ordering.
- Date-order comparison fields and operators.
- Nutrition-panel required nutrient configuration.
- OCR confidence field and threshold configuration.

The existing legal verification, automation enablement, source evidence, legal reference and applicability gates remain in force.

### 4. Compliance engine integration

Updated: `backend/app/services/compliance_engine.py`

- Supports an optional explicit `on_date` for deterministic evaluations.
- Invalid evaluation dates return `needs_review`.
- Malformed product input cannot produce a compliant result.
- Result reports consistently include evaluation state, review flag and rule counts.
- Rule 6(10A) specialised e-commerce metadata evaluation remains in place.
- An explicit false e-commerce or imported-product fact is enough to establish that the AND-scope does not apply; missing companion data is not treated as a violation.
- The configured FSSAI infant-nutrition exemption is routed through `evaluate_infant_nutrition_exemption`.
- The exemption result is recorded as `not_applicable` for that exemption rule, never as a product-wide pass. Other applicable rules remain independently evaluated.

### 5. Product applicability orchestration

Updated: `backend/app/services/product_applicability.py`

- Refactors the Legal Metrology Chapter II Rule 3 scope assessment to consume the existing JSON policy rather than duplicate its thresholds in code.
- Reports provisional scope status separately from `decision_authorized`.
- Requires explicit policy implementation, legal verification and automation enablement before the compliance engine may use a scope exclusion to skip a rule.
- Retains the dedicated FSSAI infant-nutrition exemption assessment.
- Adds optional generic rule assessments through `rules=[...]`.
- Reports each rule's ID, version and applicability result.
- Does not produce an overall compliance decision.
- Marks review required for unresolved or unauthorized assessments.

## Public integration contract

### `evaluate_rule_applicability`

```python
from datetime import date
from app.services.applicability_engine import evaluate_rule_applicability

assessment = evaluate_rule_applicability(
    rule,
    product_data,
    on_date=date(2026, 12, 12),
)
```

Returns a dictionary containing `status` and `reason`, and where relevant `exemption_id` or effective-period details.

### `assess_product_applicability`

```python
assessment = assess_product_applicability(
    product_data,
    infant_nutrition_rule=optional_rule,
    on_date=date(2026, 12, 12),
    rules=optional_rule_list,
)
```

The response includes:
- `assessment_type = PRODUCT_APPLICABILITY_ONLY`
- `overall_compliance_status = not_evaluated`
- `legal_metrology_chapter_ii_scope`
- `fssai_infant_nutrition_exemption`
- `rule_applicability_assessments`
- `review_required`
- safeguards

### `check_compliance`

```python
report = check_compliance(product_data, on_date=date(2026, 12, 12))
```

The optional `on_date` is for deterministic tests and controlled evaluation. Normal callers may omit it. The report's authoritative overall statuses remain:

- `compliant`
- `non_compliant`
- `needs_review`

Finding-level statuses include `pass`, `fail`, `warning`, `needs_review` and `not_applicable`.

## Regression and acceptance tests

New tests:
- `backend/test_batch20_applicability_engine.py`
- `backend/test_batch20_compliance_engine.py`

Updated regression fixture:
- `backend/test_regulatory_rule_safeguards.py` now supplies a valid validator configuration when asserting that a rule is usable, and explicitly tests that missing validation configuration is rejected.
- `backend/test_compliance_engine_integration.py` adds a regression for an explicit non-listing fact with a missing imported flag.

Verification against the supplied archive:
- Original archive baseline: 365 tests.
- Batch 20 final suite: **406 tests passed**.
- Python compile check: `python -m compileall -q app` passed.

Run from the backend directory:

```powershell
python -m compileall -q app
python -m unittest discover -s . -p "test*.py" -v
```

## Regulatory safety and current catalogue state

The rule catalogue was not modified by Batch 20. The existing Rule 3 scope policy was versioned to 1.1.0 to record completed engine implementation while retaining `PENDING_LEGAL_REVIEW` and `DISABLED` automation. Its results remain provisional and cannot authorize rule skipping. The catalogue audit still reports:

- Catalogue version: `2.0.0`
- Rule versions: `11`
- Legally verified versions: `2`
- Pending legal review: `9`
- Currently usable/automation-enabled/effective rules: `0`
- Scheduled rule versions: `2`
- Automation not enabled: `11`

Therefore the engine correctly continues to return `needs_review` with `NO_USABLE_RULES` for a normal compliance request against this catalogue. Batch 20 does not activate a rule or manufacture a positive legal decision.

## Explicitly not claimed as complete

- Legal approval or legal correctness of catalogue entries.
- Live production use of legal rules; the catalogue currently has zero usable rules.
- Member 2 API/database persistence or OCR infrastructure integration.
- Member 1 frontend integration.
- Live staging, production or external-system acceptance.
- End-to-end product compliance certification.

These are not silently excluded from the overall project. They are separate ownership and acceptance dependencies to be completed in the later agreed batches or by the responsible external owner.
