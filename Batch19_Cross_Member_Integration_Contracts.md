# Batch 19 — Cross-member integration contracts (contract-first)

## Purpose

This batch creates a safe boundary between Member 2's OCR/inspection backend, Member 3's deterministic compliance pipeline, the existing `inspections` / `inspection_results` storage concepts, and Member 1's results UI.

## What is implemented

`app/services/member3_integration_contracts.py` provides pure helpers:

- `normalize_ocr_payload(payload)`: accepts an `extracted_data` envelope, a `data` envelope, or a direct mapping. Only known product fields are promoted. Unknown OCR fields are listed as metadata and are not treated as legal facts.
- `derive_overall_status(findings)`: `needs_review` wins when any finding is uncertain or unrecognized; otherwise `fail` means `non_compliant`; warnings map to `needs_review`; only all-pass findings map to `compliant`.
- `serialize_inspection_result(...)`: shapes findings using the logical fields described in the project brief (`legal_rule_id`, `field`, extracted/expected values, result, explanation, evidence, confidence).
- `serialize_frontend_response(result)`: creates a compact stable response for Member 1 without exposing internal adapter state.

## What is NOT implemented

- No FastAPI route is added or modified.
- No Supabase/PostgreSQL client is imported or called.
- No database insert/update is performed.
- No auth or role checks are changed.
- No frontend source is modified.
- No live OCR, API, database, or browser integration is claimed.

The project brief describes logical table fields, not a verified live schema. These serializer keys must be reconciled with Member 2's actual Pydantic models and database columns before wiring persistence. Route names, request bodies, response wrappers, authentication headers, and enum constraints must come from the actual OpenAPI spec or source code.

## Member 2 handoff required

Please confirm/provide:

1. Actual FastAPI OpenAPI JSON (`/openapi.json`) or route definitions for inspection creation, OCR completion, result creation/read.
2. Pydantic request/response models for `inspections` and `inspection_results`.
3. Actual database columns, nullability, enum/check constraints, foreign keys, and whether results are inserted one-at-a-time or in bulk.
4. How OCR output is represented, including confidence and missing/unreadable fields.
5. Auth dependency and permitted roles for creating results and admin rule operations.

## Member 1 handoff required

Please confirm/provide the current frontend result TypeScript type/interface or component props, expected overall/finding status labels, and whether the UI expects `findings`, `results`, or another response key. Do not silently rename statuses at the UI boundary.

## Status mapping contract

| Finding | Overall aggregation |
|---|---|
| `pass` only | `compliant` |
| Any `fail`, no uncertainty | `non_compliant` |
| Any `needs_review`, unknown result, or warning | `needs_review` |
| No findings | `needs_review` |

This conservative mapping prevents missing OCR data from being called a legal failure or a compliant result. A warning is not silently converted to a pass.

## Integration sequence after contracts arrive

1. Compare live OpenAPI/Pydantic/database schema against these logical fields.
2. Add an adapter that calls only the existing Member 2 service/repository boundary; do not create duplicate tables or endpoints.
3. Add route-level tests with the project's existing auth dependencies and test database.
4. Connect Member 1's actual response type and add a frontend contract test.
5. Run an end-to-end test with a real OCR-produced inspection record, while keeping legal automation disabled for unverified rules.

## Running tests

From the backend folder:

```powershell
python -m unittest test_batch19_integration_contracts -v
python -m unittest discover -s . -p "test*.py" -v
```

The first command tests this batch's pure contract helpers. The full suite should include the newly installed test module. Tests use synthetic fixtures and do not prove live team integration.
