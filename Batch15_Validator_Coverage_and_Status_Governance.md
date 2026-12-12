# SmartPack Compliance — Member 3 Batch 15

## Purpose

Batch 15 hardens deterministic validator governance and the overall compliance-status contract. It builds on the existing evaluator and validator implementations; it does not claim that all legal requirements are verified or supported.

## Changes

1. `backend/app/services/rule_evaluator.py`
   - Keeps individual `warning` findings available for review.
   - Maps any aggregate containing a warning to `needs_review`, so the overall result stays within the brief's three states: `compliant`, `non_compliant`, and `needs_review`.
   - Fails closed when `CHECKS` is not a non-empty list.
   - Fails closed when `REQUIRED_FIELDS` is malformed or contains blank/non-string entries.

2. `backend/app/services/regulatory_validator_coverage.py`
   - Recognises `DATE_ORDER` as a directly dispatched evaluator check.
   - Validates check and required-field configuration shapes.
   - Reports unsupported/malformed check configurations explicitly.
   - Reports rule-level production blockers without changing catalogue statuses.
   - Recognises the existing dedicated Rule 6(10A) handler explicitly; other specialised methods remain blocked until a rule-specific handler is implemented and reviewed.

3. `backend/test_batch15_validator_governance.py`
   - Adds 26 regression tests for status aggregation, malformed configuration, coverage reporting, read-only behaviour, and preservation of legal/automation gates.

## Safety boundaries

- No regulatory rule status or automation status is changed.
- No new legal requirements are asserted.
- `warning` is not a final compliance status; it means the finding needs human review.
- A structurally valid MRP, quantity, licence number, or nutrition panel is not proof of legal correctness.
- Missing/unreadable OCR remains `needs_review`, not an automatic legal violation.
- `production_automation_eligible` is a diagnostic gate only, not legal approval or production certification.
- No Member 2 routes, database schema, auth, OCR infrastructure, or persistence code is modified.

## Installation

Run `install_batch15.ps1` from the extracted package folder. The installer backs up the two replaced service modules and adds the test and documentation file.

## Verification

From the backend folder:

```powershell
python -m unittest discover -s . -p "test*.py" -v
```

Expected count on the Batch 14 baseline: 278 tests (252 existing + 26 Batch 15 tests).

## Known limitations

- The current catalogue intentionally has zero production-usable rules. This batch does not change that.
- Legal verification, full substantive rule-to-law mapping, and the infant-nutrition category/effective-date handler remain separate work.
- The tests validate deterministic software behaviour, not the legal correctness of regulatory interpretations.
