# Batch 21 — Regulatory Knowledge and Legal Governance

## Scope: exactly two complete features

### Feature 1 — Regulatory knowledge and official source evidence

Implemented:
- Strict, read-only audit of rule versions, evidence records and amendment provenance.
- Unique identity checks for rule versions, evidence IDs and amendment IDs.
- Approved HTTPS authority-host validation; URL user-info and lookalike-host cases are rejected.
- Rule and amendment effective-date format/range validation.
- Evidence excerpt, positive page-number and local source-document checks.
- Path traversal protection for local evidence file references.
- Rule/evidence cross-reference checks.
- SHA-256 manifest generation for local PDF/TXT source files.
- Structured FSSAI amendment register created from the existing six-notification source register and extracted Gazette documents, preserving unknown dates as null.
- Each structured amendment links its local PDF, extracted page, official amendment index, notification date, commencement basis and review status. Direct Gazette URLs and missing Gazette serials remain explicit audit warnings rather than fabricated values.
- Existing source-audit service exposes the strict audit and source manifest.
- Numeric page strings in the existing catalogue were normalized to integer metadata without changing the referenced page values.

Important limits:
- Hashes identify the local files observed; they do not prove a document is the latest official version.
- The audit does not make outbound requests and does not claim that URLs are live/reachable.
- A government-hosted supporting copy is not silently relabelled as a primary authority source.
- Three rules retain an explicit primary-source gap: manufacture date, best-before and dimensions. Each has a supporting copy, but the direct primary-authority URL/page mapping still needs confirmation.
- The 84 evidence records have local document references, page metadata and excerpts in the inspected catalogue; this is provenance, not a legal interpretation certificate. The FSSAI amendment register preserves file numbers separately from Gazette publication numbers and does not infer missing publication dates.

### Feature 2 — Amendments and rule lifecycle management

Implemented:
- Strict amendment registration validation, including official HTTPS host, notification/publication/effective dates, affected rule, clause, source page and transition policy.
- Amendment registration starts at `SOURCE_IDENTIFIED` and `PENDING_LEGAL_REVIEW`; it never approves or enables automation.
- Duplicate amendment IDs are rejected.
- Rule timeline audit detects duplicate version IDs, invalid dates/statuses, overlaps, gaps, scheduled dates reached, unverified-but-enabled rules and missing amendment references.
- Non-mutating version-transition preview validates the registered source-reviewed amendment, logical rule/framework continuity, unique version identity and chronology.
- Transition preview closes the prior open-ended version on the day before replacement and always sets replacement automation to `DISABLED`.
- Governed version creation uses the persisted registered amendment record rather than caller-supplied date/source values.
- Existing Rule 6(10A) transition now calls the governed version API.
- Existing compatibility APIs remain for prior tests/scripts; new lifecycle code should use governed APIs.

## Current archive audit observations (as of 12 December 2026)

- 11 rule versions across 10 logical rules.
- 84 evidence records.
- 1 Legal Metrology amendment in the original catalogue plus 6 separately structured FSSAI amendments in `regulatory_amendment_register.json` (6 source PDFs are linked locally).
- Lifecycle timeline: 0 errors and 0 warnings in the inspected catalogue.
- Strict source-evidence audit: 0 errors and 3 warnings. The warnings are the three primary-source gaps listed above.
- Structured FSSAI amendment register audit: 6 records, all local PDFs present, 0 structural errors and 18 warnings. Warnings retain unverified Gazette publication dates, unknown commencement dates dependent on publication, missing direct Gazette PDF URLs and five unrecorded Gazette serial numbers.
- 9 rule versions remain pending legal review; 11 versions are not automation-enabled (including the verified-but-engine-support-pending/scheduled versions).
- No rule status or automation status was promoted by this batch.

## Safety and governance

- Official URL shape/host validation is not proof of legal validity or currentness.
- Source identification/review is not the same as legal verification.
- An amendment effective date arriving does not automatically transition a rule or activate automation.
- Legal approval must be performed by an authorised legal reviewer with evidence.
- Automation activation remains subject to legal verification, applicability/effective-date review, deterministic implementation tests and governance authorisation.
- No Member 2 database schema, Member 2 API routes, Member 1 frontend or secrets were changed.

## Runtime verification

From the backend directory:

```powershell
python -m compileall -q app
python run_batch21_regulatory_audit.py
python -m unittest discover -s . -p "test*.py" -v
```

The runtime audit writes `Member3_Docs/Batch21_Runtime_Audit_Report.json` in the project root. It is read-only with respect to the regulatory catalogue and structured amendment register.
