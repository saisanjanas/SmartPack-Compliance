# SmartPack Member 3 – Batch 11 Integration Contracts

## Scope
This batch adds a caller-owned expiry orchestration function, a provider-neutral notification delivery boundary, a read-only admin compliance projection, and bounded Gemini request timeouts/output. It does not change Member 2 routes, database tables, authentication, OCR infrastructure, or product storage.

## Expiry run
Call `prepare_expiry_run(products, existing_notifications, today)` from a Member 2-owned scheduled job or task runner. The result contains notification candidates, deduplication statistics, review records, and explicit `delivery_performed=False` / `persistence_performed=False`. Persist existing notification idempotency keys in Member 2's datastore before dispatch.

## Delivery adapter
`dispatch_notifications(notifications, sender)` expects `sender(notification_dict, idempotency_key)`. The adapter must enforce idempotency in durable storage/provider APIs. `accepted` means the adapter returned without error; it is not proof of end-user delivery. Failures are returned per item and marked retryable for caller policy. Do not blindly retry without durable idempotency.

## Admin projection
`build_admin_compliance_view(report)` is read-only. It preserves only a recognized engine status, otherwise returns `needs_review`. It does not infer compliance, activate rules, or use AI output as the decision source.

## Gemini
Set `GEMINI_API_KEY` outside source control. Optional `GEMINI_MODEL` selects the model; `GEMINI_TIMEOUT_MS` accepts 1,000–120,000 milliseconds and defaults to 15,000 when invalid. Live calls require a configured key, network access, and an available supported model. Without these, existing safe fallback remains. This batch's unit tests do not claim a live Gemini API call was performed.

## Ownership boundary
Member 2 owns scheduler registration, durable notification storage, provider credentials, email/SMS/push delivery, retries/dead-letter policy, and API/UI routes. Member 3 supplies deterministic candidates, idempotency keys, explanation data, and projection contracts.
