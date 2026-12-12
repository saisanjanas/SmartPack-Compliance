# Batch 21 Integration Contract

## Service entry points

- `app.services.regulatory_knowledge_governance.audit_regulatory_knowledge(catalogue, knowledge_root, as_of=None)` — strict read-only provenance audit.
- `app.services.regulatory_knowledge_governance.build_local_source_manifest(knowledge_root)` — SHA-256 inventory of local PDF/TXT evidence files.
- `app.services.regulatory_lifecycle_governance.audit_rule_lifecycle(catalogue, as_of=None)` — read-only chronology and lifecycle integrity audit.
- `app.services.regulatory_lifecycle_governance.audit_amendment_register(register, knowledge_root, as_of=None)` — structured FSSAI amendment register audit.
- `app.services.regulatory_lifecycle_governance.build_fssai_amendment_register_audit()` — persisted register audit wrapper.
- `app.services.regulatory_lifecycle_governance.validate_amendment_registration(amendment, existing_amendments=())` — pre-registration validation.
- `app.services.regulatory_lifecycle_governance.preview_rule_version_transition(...)` — non-mutating transition preview.
- `app.services.regulatory_version_manager.register_amendment_record(amendment, registered_by)` — persists a source-identified, legally pending amendment.
- `app.services.regulatory_version_manager.create_governed_rule_version(...)` — governed version persistence path.
- `app.services.regulatory_source_audit.build_full_regulatory_knowledge_audit()` — persisted-catalogue audit wrapper.

## Data and status semantics

Amendment review stages: `SOURCE_IDENTIFIED`, `SOURCE_REVIEWED`, `LEGAL_VERIFIED`, `AUTOMATION_VALIDATED`, `ENABLED`.

Registration only creates `SOURCE_IDENTIFIED` / `PENDING_LEGAL_REVIEW` records. It does not create `LEGAL_VERIFIED` or `ENABLED` records.

Version legal statuses: `IN_FORCE`, `SCHEDULED`, `REPEALED`, `SUPERSEDED`, `DRAFT`.

A scheduled date reaching today produces a review warning only. No background process in this batch changes statuses.

## Error behaviour

- Invalid catalogues/dates fail closed.
- Duplicate IDs, invalid official source URLs, missing evidence files, invalid page metadata and overlapping periods are reported.
- Failed registration/preview does not write to the catalogue.
- File persistence continues to use the existing atomic catalogue writer.

## External responsibilities

Member 2 must provide durable database/API persistence and concurrency controls if these service operations are exposed over APIs. Member 1 may display source/audit/lifecycle results but must not allow frontend-only approval. Legal reviewers must validate the three flagged primary-source mappings and all legal meanings, applicability, exemptions, transition provisions and effective dates.
