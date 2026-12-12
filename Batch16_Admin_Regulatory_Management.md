# SmartPack Member 3 — Batch 16: Admin Regulatory Management

## Scope

This batch adds a persistence-neutral service workflow over the existing regulatory catalogue. It covers rule listing/filtering, draft creation, controlled updates, immutable version append, activation preflight, enable/disable operations, audit-event construction, and optimistic catalogue-version checks.

## Files

- `backend/app/services/admin_regulatory_workflow.py`
- `backend/test_batch16_admin_regulatory_workflow.py`
- `Member3_Admin_Regulatory_Management_Integration_Contract.md`

## Important ownership boundary

This module deliberately does **not** add FastAPI routes, Supabase writes, authentication/token verification, database tables, or a second persistence store. The existing Member 2 backend owns those concerns. The caller must:

1. Authenticate using the existing `get_current_user` dependency.
2. Pass the authenticated user object to the workflow service.
3. Persist the returned `catalogue`/rule changes through the agreed existing repository or `legal_rules` table adapter.
4. Persist `audit_event` through the existing audit mechanism (`audit_logs`), after confirming its schema with Member 2.
5. Use a transaction or optimistic concurrency check when saving, and reject stale writes.

## Governance safeguards

- Only the existing `admin` role may mutate rules. This matches the role literal used by the current backend routes.
- New rules are always `PENDING_LEGAL_REVIEW` and `DISABLED`, regardless of submitted status fields.
- Direct editing of `rule_id`, `version_id`, `verification_status`, and `automation_status` is rejected.
- Changes to legal meaning, applicability, effective period, validation, or source evidence reset legal verification to pending and disable automation.
- New versions append a separate record and preserve the prior version unchanged.
- Legal-review decisions are recorded separately with reviewer identity and reference; approval leaves automation disabled. The caller must ensure the referenced review was genuinely performed by a qualified legal reviewer.
- Activation requires a separate legal approval reference, verified legal status, currently in-force effective period, verified scope, official HTTPS source, machine-readable applicability, and a supported validator according to the existing coverage audit and rule manager.
- Deactivation is always permitted to an authenticated admin and does not require legal approval.
- Audit events are returned to the caller; this module does not claim they have been durably stored.
- No action changes the original catalogue object in place.

## Activation caveat

The service gate is a software safeguard, not a substitute for qualified legal review. `approval_reference` must point to a real review record managed by the team. The service cannot independently authenticate that external approval reference.

## Run tests

From `backend`:

```powershell
python -m unittest discover -s . -p "test*.py" -v
```

## Not completed by this batch

Live admin API routes, Supabase persistence, database transactions, actual `audit_logs` insertion, and frontend admin screens remain integration tasks requiring Member 2/Member 1 coordination. No database schema or Member 2 route was changed.
