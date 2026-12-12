# Member 3 Integration Contract — Rule 6(10A) Listing Metadata

**Owner:** Member 3 (deterministic compliance evaluation contract)  
**Integration partner:** Member 2 (API, database, listing/OCR infrastructure)  
**Status:** Proposed handover contract; coordinate field mapping before API integration.

## 1. Purpose and boundary

Rule 6(10A) is evaluated from **online listing metadata**, not package-image OCR. The compliance engine does not scrape a marketplace, infer product origin from a label, or decide whether a product is imported from its name.

Member 2 remains responsible for obtaining and persisting the source metadata. Member 3's evaluator consumes a normalized Python dictionary and returns a deterministic finding. This batch does not modify API routes, database schemas, authentication, or OCR infrastructure.

## 2. Required normalized input

| Field | Required type | Meaning |
|---|---|---|
| `is_ecommerce_listing` | Boolean | `true` only when the inspected record is an e-commerce product listing |
| `is_imported` | Boolean | `true` only when source data confirms the product is imported |
| `country_of_origin` | String | Country-of-origin value shown in the listing |
| `country_of_origin_filter_searchable` | Boolean | Whether the listing's country-of-origin filter is searchable |
| `country_of_origin_filter_sortable` | Boolean | Whether the listing's country-of-origin filter is sortable |

Example of a complete normalized input:

```python
listing_data = {
    "is_ecommerce_listing": True,
    "is_imported": True,
    "country_of_origin": "Thailand",
    "country_of_origin_filter_searchable": True,
    "country_of_origin_filter_sortable": True,
}
```

## 3. Critical data semantics

- Use actual booleans, not strings such as `"true"`, `"false"`, `"yes"`, `"no"` or numeric values `1` and `0`.
- Use `False` only when the source inspection explicitly establishes a negative fact.
- Use `None` or omit the field when the value is unknown or unavailable. The engine returns `needs_review`; it does not convert missing data into `False`.
- Do not send package OCR confidence as a substitute for listing capability evidence.
- Do not infer country of origin from manufacturer address, brand name, barcode, or OCR text.
- Preserve source provenance, retrieval time, and listing identifier in Member 2's own storage/logging layer. These are recommended integration metadata and are not required evaluator fields in this batch.

## 4. Evaluator outcome contract

| Situation | Finding |
|---|---|
| Listing and imported status are explicit `true`; country is non-empty text; both capabilities are explicit `true` | `pass` |
| Either applicability flag is explicit `false` | `not_applicable` |
| Applicability is missing or not a real boolean | `needs_review` |
| Country or capability metadata is missing, blank, or wrong-typed | `needs_review` |
| Either capability is explicit `false` for an applicable listing | `fail` |

`not_applicable` is not a compliance pass. The overall report can remain `needs_review` when no other applicable rule has been evaluated.

## 5. Legal version and activation guard

The catalogue currently records:
- `LM_PCR_6_10A_2026_V1`: in force through 30 June 2027; automation remains `PENDING_ENGINE_SUPPORT`.
- `LM_PCR_6_10A_2027_V2`: scheduled from 1 July 2027; automation remains `DISABLED`.

Neither version is enabled for production automation by this integration contract. The evaluator's code existing and passing unit tests does **not** activate the rule. Activation requires the project's legal verification and engine-support approval process.

## 6. Ownership / handover

**Member 2**
- Obtain listing facts from a reliable source.
- Preserve missing/unknown values rather than defaulting them to false.
- Normalize capability flags to actual booleans only when supported by source evidence.
- Map its API/database model to the five input fields above.

**Member 3**
- Maintain the deterministic evaluator and tests.
- Keep uncertain or malformed inputs at `needs_review`.
- Keep AI explanations separate from the legal decision.
- Provide rule/version metadata and finding explanations.

Before wiring the contract into an API route, both members should agree on the upstream source and meaning of each boolean field.
