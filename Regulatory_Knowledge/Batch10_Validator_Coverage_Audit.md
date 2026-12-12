# SmartPack Member 3 — Batch 10 Validator and Applicability Coverage Audit

**Baseline:** post-Batch-9 project ZIP supplied for Batch 10  
**Audit date:** 11 December 2026  
**Purpose:** software-readiness and catalogue-coverage audit; not legal advice or legal verification.

## 1. Baseline test result

The complete backend unittest discovery suite passed before Batch 10 changes: **193 tests**.

## 2. Catalogue snapshot

The supplied catalogue contains 11 versioned entries and 84 evidence records.

| Measure | Count |
|---|---:|
| Catalogue entries | 11 |
| Entries marked VERIFIED | 2 |
| Entries pending legal review | 9 |
| Automation not enabled | 11 |
| Currently usable rules | 0 |
| Scheduled versions | 2 |
| Evidence records | 84 |

The two Rule 6(10A) entries are versions of the same requirement. The catalogue contains zero currently usable automated rules, and Batch 10 does not change that.

## 3. Applicability coverage before Batch 10

| Applicability configuration | Count |
|---|---:|
| Machine-readable conditions | 0 |
| Descriptive or unstructured conditions | 3 |
| Empty/missing conditions | 8 |

The audit found that the generic evaluator could proceed to validation when a rule's conditions list was empty. The rule manager also accepted non-empty descriptive prose as if applicability had been sufficiently configured. Current catalogue automation settings prevented these entries from becoming active, but the validation path was not sufficiently defensive.

## 4. Batch 10 changes

1. Rule activation validation now requires `applicability.scope_status == VERIFIED`.
2. Activation validation requires a non-empty list of structured machine-readable conditions.
3. Supported operators are explicitly constrained to `equals`, `not_equals`, `in`, `exists`, `is_true`, and `is_false`.
4. Required comparison values and non-empty `in` lists are validated.
5. The production rule evaluator stops with `needs_review` when a catalogue-governed rule has an unverified scope or descriptive/missing applicability conditions.
6. Both Rule 6(10A) versions now encode the already-defined Member 2 facts as machine-readable conditions: `is_ecommerce_listing is_true` and `is_imported is_true`. Their automation states remain unchanged.
7. A read-only coverage auditor reports verification, automation, scope, applicability, validation-method and check-type coverage. It never enables rules.

## 5. Remaining catalogue gaps after Batch 10

- The infant-nutrition entry still has descriptive-only applicability and remains pending legal review and disabled.
- Eight other entries still lack machine-readable applicability conditions and/or verified scope.
- Some rule entries have no direct `official_source` URL in their evidence object and need source-register remediation.
- The catalogue includes `CHECKS`, `REQUIRED_FIELDS`, `CONDITIONAL_METADATA_CHECK`, and `CATEGORY_AND_EFFECTIVE_DATE_CHECK` methods. The last two require their dedicated integration handlers and are not generic validator checks.
- The presence, MRP, net-quantity, licence-format and nutrition-panel validators are structural checks. A positive structural result is not proof that a declaration is legally correct, accurate or applicable.

## 6. Legal and automation safeguards

- No legal rule was newly verified by this batch.
- No automation status was enabled or changed.
- No Member 2 API route, database schema, storage or OCR infrastructure was changed.
- A rule with missing applicability data remains under review; absence of data is not treated as proof that a requirement applies or does not apply.
- Gemini remains outside the legal decision path.

## 7. Validation after Batch 10

The complete backend unittest discovery suite passed: **213 tests**.

The readiness check still reports:

- `currently_usable_rules: 0`
- `automation_not_enabled: 11`
- Compliance engine state: `NO_USABLE_RULES`

These are expected safety outcomes, not failed tests.

## 8. Next work

The next regulatory work should be source-by-source legal verification and explicit applicability modelling for each candidate requirement. Do not activate a rule solely because its software validator exists.
