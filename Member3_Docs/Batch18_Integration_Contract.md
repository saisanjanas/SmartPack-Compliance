# Batch 18 integration checklist (handover to Members 1 and 2)

## Member 2 — backend / infrastructure
- [ ] Confirm the existing notification/outbox table or approved persistence location; do not create a duplicate without team agreement.
- [ ] Add a unique database constraint for the stable idempotency key.
- [ ] Implement authenticated internal job trigger and service-account authorization.
- [ ] Implement transactional candidate persistence and worker claim/lease behavior.
- [ ] Configure Resend from backend secrets and verified sender identity.
- [ ] Configure Google Cloud Scheduler OIDC invocation, timezone, retry policy and timeout.
- [ ] Add audit logging, provider message ID, attempt count and terminal failure state.
- [ ] Test duplicate invocation, overlapping jobs, worker restart, provider timeout and retry behavior.

## Member 1 — frontend
- [ ] Display expiry state and reminder status from the existing API response.
- [ ] Distinguish `pending`, `accepted`, `delivered` (only if provider/webhook confirms it), `failed`, and `needs_review`.
- [ ] Do not label a provider-accepted email as delivered to the inbox.
- [ ] Show expiry date and days remaining from backend-calculated values; avoid client-side legal or date-status decisions.

## Member 3 — regulatory / automation
- [ ] Confirm approved reminder schedule with project owner.
- [ ] Keep missing/invalid expiry dates in review; do not infer dates from OCR text here.
- [ ] Keep the current 30/7/1 schedule unless the owner approves a change.
- [ ] Re-run unit tests after integration and review status transitions.

## Required integration evidence before calling this live
- API route and auth test output
- Database migration/schema and unique constraint evidence
- Scheduler job configuration and successful authenticated invocation
- Resend test message/provider response, with secrets redacted
- Duplicate/overlap/restart tests showing durable idempotency
