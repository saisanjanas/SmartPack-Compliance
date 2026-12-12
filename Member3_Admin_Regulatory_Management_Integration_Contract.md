# Member 3 ↔ Member 2/Member 1: Admin Regulatory Management Contract

## Existing system facts observed

The project brief identifies existing `legal_rules` and `audit_logs` tables and requires existing authentication/role permissions. Existing backend route code uses role values `shopkeeper`, `customs_officer`, and `admin`. This contract uses `admin` for rule-management mutations; it does not create a new role.

## Suggested service call flow

1. Route uses existing authentication dependency and receives `{id, role}`.
2. Route rejects non-admin users before any mutation.
3. Route loads current catalogue/rule data from the existing persistence adapter.
4. Route calls the corresponding function in `app.services.admin_regulatory_workflow`.
5. Route saves the returned data using a transaction or optimistic concurrency check.
6. Route inserts the returned `audit_event` into the existing audit mechanism after mapping to confirmed columns.
7. Route returns the rule/version and governance status to the admin UI.

## Service operations

- `list_rules(catalogue, framework=None, verification_status=None, automation_status=None, rule_id=None)`
- `add_rule(catalogue, rule, actor, reason, expected_catalogue_version=None)`
- `update_rule(catalogue, rule_id, version_id, changes, actor, reason, expected_catalogue_version=None)`
- `create_version(catalogue, rule_id, current_version_id, new_version_id, changes, actor, reason, expected_catalogue_version=None)`
- `record_legal_review(catalogue, rule_id, version_id, decision, actor, approval_reference, reason)`
- `activation_blockers(catalogue, rule_id, version_id, on_date=None)`
- `set_automation_status(catalogue, rule_id, version_id, enabled, actor, reason, approval_reference=None, on_date=None, expected_catalogue_version=None)`

Each mutation returns `{catalogue, rule, audit_event}`. Activation errors include explicit blockers. `AdminWorkflowError` should be mapped by the route to a suitable 4xx response; do not expose internal stack traces.

## Suggested HTTP surface (proposal only; not implemented here)

- `GET /admin/legal-rules` — list/filter
- `POST /admin/legal-rules` — create draft
- `PATCH /admin/legal-rules/{rule_id}/versions/{version_id}` — update metadata/content; legal changes reset approval
- `POST /admin/legal-rules/{rule_id}/versions` — append version
- `POST /admin/legal-rules/{rule_id}/versions/{version_id}/enable` — gated activation
- `POST /admin/legal-rules/{rule_id}/versions/{version_id}/disable` — deactivate

Member 2 must confirm route naming, schema fields, transactions, RLS, and audit column mapping before implementing these endpoints. These are not claimed to exist.

## Example request bodies

Create draft:

```json
{
  "rule": { "rule_id": "EXAMPLE", "version_id": "EXAMPLE_V1", "framework": "...", "requirement": "...", "legal_reference": {"sub_clause": "..."}, "effective_period": {"effective_from": "2026-01-01", "legal_status": "DRAFT"}, "source_evidence": {"official_source": "https://..."} },
  "reason": "New official notification submitted for review"
}
```

Legal-review decision (records decision but does not enable automation):

```json
{
  "decision": "APPROVE",
  "approval_reference": "<real internal legal-review record ID>",
  "reason": "Qualified reviewer findings"
}
```

Enable (only after legal review is complete):

```json
{
  "reason": "Activation after documented legal and validator review",
  "approval_reference": "<real internal legal-review record ID>"
}
```

The example source and approval references are placeholders, not legal facts. The API must never accept caller-supplied `verification_status=VERIFIED` or `automation_status=ENABLED` as authority.

## Member 1 display fields

Display rule/version ID, framework, requirement, legal reference, source link, applicability scope, effective period, verification status, automation status, validator coverage, and last audit action. Show activation blockers to admins. The UI must not decide whether a rule is legally verified or effective.

## Persistence caveat

The workflow currently returns a transformed in-memory catalogue. Durable persistence and audit-log insertion are intentionally left to the existing Member 2 repository/API. Do not report the admin workflow as fully integrated until those writes and role/RLS checks are tested against the actual database.
