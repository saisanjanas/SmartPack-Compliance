# SmartPack Member 3 — Batch 14: Regulatory Source and Chronology Audit

## Purpose
Add a read-only, deterministic audit for regulatory-source provenance and effective-date metadata. This is a software/documentation quality gate, not legal advice, legal verification, or production approval.

## What this batch adds
- `backend/app/services/regulatory_source_audit.py`
  - Checks catalogue structure, direct official HTTPS source links, source pages, date formats, effective-period ordering, amendment identifiers/dates/source links, and scheduled-date review flags.
  - Separates ERROR, WARNING and INFO findings.
  - Reports pending legal review and disabled automation without changing either status.
  - Does not interpret legal text, infer applicability, activate rules, edit the catalogue, or change Member 2 infrastructure.
- `backend/test_batch14_regulatory_source_audit.py`: 13 regression tests.
- `Regulatory_Knowledge/Batch14_Official_Source_Snapshot.md`: dated public-source references and their limited use.

## How to use the audit
From the project root, after installation:

```powershell
cd "C:\Users\rout1\OneDrive\Desktop\smart_comp\backend"
python -m unittest test_batch14_regulatory_source_audit -v
```

The module can also be called from Python:

```python
from app.services.regulatory_source_audit import build_regulatory_source_audit
report = build_regulatory_source_audit(as_of="2026-12-11")
print(report)
```

The audit intentionally reports gaps. A WARNING is not a legal violation; INFO entries document safeguards and pending states. An audit-clear result would still not constitute legal approval.

## Important limits
- An allowlisted government host is a provenance check, not proof that the URL contains the correct law or current consolidated text.
- The audit does not verify source contents, page accuracy, legal applicability, exemptions, transitions, or legal interpretation.
- It does not validate the correctness of any declaration validator.
- It does not change any catalogue record, effective date, verification status, or automation status.
- The existing 11 rule versions and 84 evidence records remain intact.
- No Member 2 route, database, auth, OCR or persistence file is changed.

## Installation safety
The installer backs up any target file before replacing it. It installs only the new service, test, and two documentation files.
