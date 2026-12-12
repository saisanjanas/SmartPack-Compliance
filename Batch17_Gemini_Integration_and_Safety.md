# Batch 17 — Gemini Integration and Safety

## Scope
This batch hardens the existing Gemini explanation adapter. It does not create a compliance decision, legal interpretation, persistence layer, or frontend/API route. The deterministic engine remains authoritative.

## Changes
- Lazy Google GenAI SDK import; no import-time dependency failure when the SDK is absent.
- Bounded HTTP timeout using `GEMINI_TIMEOUT_MS` (1,000–120,000 ms; default 15,000 ms).
- `GEMINI_API_KEY` remains backend-only; model can be configured with `GEMINI_MODEL`.
- Untrusted finding fields are converted to bounded text before prompt construction.
- Prompts explicitly treat supplied JSON as data and prohibit invented citations or status decisions.
- Model output is type-checked, control characters removed and capped at 4,000 characters.
- API/SDK errors and missing keys return a safe fallback; raw exception text is not exposed.
- Report output preserves the original compliance status and input object.
- At most 100 findings are individually explained per report; omission count is disclosed.

## Environment
Set these on the backend runtime only:
- `GEMINI_API_KEY` — required for live calls; never expose to browser/frontend.
- `GEMINI_MODEL` — optional; defaults to `gemini-3.5-flash-lite`.
- `GEMINI_TIMEOUT_MS` — optional bounded timeout in milliseconds.

Install the official SDK in the backend environment if it is not already installed: `python -m pip install google-genai`.

## Verification
Run from `backend`:
`python -m unittest discover -s . -p "test*.py" -v`

The Batch 17 tests mock the SDK boundary. They verify safety and error handling, not live Google account access, billing, model availability, or network connectivity. A separately authorised live smoke test is still required before deployment.

## Not included / dependencies
- No Gemini key is included or requested in source control.
- No live Gemini call is claimed by the automated tests.
- No change to Member 2 routes, database, auth, OCR or persistence.
- No legal rule is activated and no engine result is changed.
- Rate limiting, usage quotas, observability and deployment secret management must be configured in the host environment before production.
