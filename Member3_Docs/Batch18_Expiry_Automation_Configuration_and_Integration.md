# SmartPack Compliance — Batch 18
## Configurable expiry reminders and deployment handover

### What this batch implements
- Makes reminder days configurable per expiry-run call.
- Preserves the existing default schedule: 30, 7 and 1 days.
- Validates schedules: non-empty list/tuple, unique positive integers, range 1–365. Booleans and numeric strings are rejected.
- Invalid configuration is converted by `prepare_expiry_run` into `needs_review`; no notifications are generated for that invalid run.
- Existing expired-product alerts and idempotency-key deduplication remain in place.
- Adds automated tests for the above behavior.

### What it does not implement
This is not a live notification deployment. It does not add database persistence, a FastAPI endpoint, a Google Cloud Scheduler job, Resend credentials, email delivery, recipient lookup, retry queues, or durable idempotency. Those belong at the Member 2 integration boundary and require the team's actual API/schema/auth contracts and deployment configuration. Do not store API keys in source code or frontend environment variables.

### Service usage
```python
from datetime import date
from app.services.expiry_automation import prepare_expiry_run

run = prepare_expiry_run(
    products=[
        {
            "product_id": "stable-product-id",
            "product_name": "Example product",
            "expiry_date": "2027-01-01",
        }
    ],
    existing_notifications=[],  # load from durable storage in the integrated backend
    today=date.today(),
    reminder_days=[30, 14, 7, 1],
)
```

`run["notifications"]` contains candidates only. Persist the candidate and its idempotency key before attempting delivery, using a database uniqueness constraint on that key. Do not treat this in-memory function as a durable duplicate guard.

### Required Member 2 integration contract
1. Add an authenticated/authorized internal job handler in the existing backend; do not expose an unauthenticated public trigger.
2. Resolve eligible products and recipient/contact preferences from the existing database. Do not accept arbitrary recipient addresses from a public request body.
3. Load already-persisted notification idempotency keys and pass them as `existing_notifications`.
4. Call `prepare_expiry_run` with a server-controlled reminder schedule.
5. In one database transaction, insert each candidate into the existing notification/outbox storage (or the team's approved equivalent), with a UNIQUE constraint on `idempotency_key` and state `pending`.
6. A worker claims pending rows, sends through the configured provider, and records provider message ID, attempts, last error category, and timestamps. Use bounded retries with backoff; do not retry permanent recipient/configuration errors indefinitely.
7. Mark delivered only after provider acceptance. Provider acceptance is not proof of inbox delivery.
8. Retain audit events and prevent duplicate sends across process restarts using durable state, not only this batch's in-memory deduplicator.
9. Restrict the job handler to a service identity and verify its authentication token. Never put provider secrets in source control or client code.

### Google Cloud Scheduler deployment handover
- Configure the schedule in the deployment environment, not in this Python service.
- Prefer an authenticated HTTP target using an OIDC service account identity and least-privilege invocation permission.
- Keep the endpoint private/internal where the deployment supports it.
- Configure retry policy, timeout, timezone, and schedule explicitly with the deployment owner.
- Make the handler safe for overlapping/repeated invocations through the database uniqueness constraint and worker claim/lease mechanism.
- Record the job name, schedule, timezone, target, service account, and last successful run in deployment documentation.

### Resend handover
- Use a backend-only secret for the Resend API key and a verified sender domain/address.
- Resolve recipient addresses from authorized account/product ownership data.
- Send only the minimum necessary product/expiry information.
- Persist the provider response identifier and status; redact authorization headers and secrets from logs.
- Test with a provider sandbox/test recipient before enabling real recipients.

### Status semantics
- `ready`: candidate generation completed without review records.
- `ready_with_review`: candidates exist, but one or more product records need review.
- `needs_review`: invalid input or invalid reminder configuration; no candidate delivery should proceed.
- `delivery_performed=False` and `persistence_performed=False` are intentionally returned by this service. They must not be rewritten as true by an integration unless the corresponding action actually succeeded.

### Tests
`test_batch18_expiry_configuration.py` covers default compatibility, custom schedules, invalid schedule rejection, review behavior, expired alerts, and deduplication. These are unit tests; they do not validate Google Cloud Scheduler, Resend, database persistence, or live delivery.
