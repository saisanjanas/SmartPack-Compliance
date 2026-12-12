# SmartPack Compliance — Integration Test Report

**Branch:** `integrated-branch`  
**Environment:** Windows 11, Python `3.15.2`, Node.js `v26.12.1`, npm `11.20.0`

---

## Executed Tests & Verification Results

| Test Name | Command / Action | Environment | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- |
| Git Merge & Branch Preservation | `git show-ref`, `git log --oneline --graph --all` | Local Git | All 3 source branches unchanged; merge commits on `integrated-branch` | `feature/frontend-smartpack` (`05945b4`), `feature/backend-ocr` (`620a95c`), `feature/ai-compliance` (`39a9dbf`) untouched; merged via `7dc96a6`, `291f6b4`, `dfb9cd0` | **PASS** |
| Backend Python Compile Check | `python -m compileall app` | Python `3.15.2` | All backend modules compile without syntax errors | Compiled `app/auth`, `app/routes`, `app/services`, `app/main.py` cleanly | **PASS** |
| Member 3 + Integrated Backend Unit Suite | `python -m unittest discover -v` (in `backend/`) | Python `3.15.2` (FastAPI `0.115.14`, Pydantic `2.14.4`) | All unit and integration tests pass | `Ran 455 tests in 0.440s — OK` (446 Member 3 tests + 9 `test_integrated_app` tests) | **PASS** |
| Integrated App Route, Auth Guard & Governance Tests | `python -m unittest test_integrated_app -v` | Python `3.15.2` + `TestClient` | `/health`, `/openapi.json`, role 403s, `NO_USABLE_RULES`, Gemini isolation, pending rule activation block, MIME validation, expiry buckets | `Ran 9 tests in 0.221s — OK` | **PASS** |
| Product Extraction & YOLO Checkpoint Check | Python check on `product_extraction.py` and `best.pt` | Python `3.15.2` | `best.pt` present; `extract_product_information` retains placeholders and `review_required=True` | `best.pt` present (`5,509,722` bytes); `mrp` and `country_of_origin` extracted with `review_required=True`, unextracted fields remain `None` | **PASS** |
| Frontend Dependency Install | `npm ci` | Node `v26.12.1`, npm `11.20.0` | Deterministic install from `package-lock.json` | `added 291 packages in 15s` | **PASS** |
| Frontend TypeScript Typecheck & Production Build | `npm run typecheck` && `npm run build` | TypeScript `5.7.2`, Vite `6.4.6` | Zero TS errors; Vite production bundle builds | `tsc --noEmit` exit 0; `vite build` transformed 3567 modules, built in `13.14s` | **PASS** |
| Live HTTP Server Smoke Probe | `uvicorn app.main:app` (`8000`) + `vite preview` (`4173`) | Localhost HTTP | `/health` 200, `/openapi.json` 200, unauthenticated `/api/v1/compliance/rules` 403, frontend `/` 200 | `/health` `200`, `/openapi.json` `200` (62 paths), `/api/v1/compliance/rules` `403`, `/` `200` (`id="root"`) | **PASS** |

---

## Blocked Tests (Environment / External Credentials Required)

| Test Name | Reason / Blocker | Status | Next Action |
| --- | --- | --- | --- |
| Live Supabase Auth / DB / Storage E2E | `backend/.env` is not populated with `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY` | **BLOCKED** | Populate `backend/.env`, apply `database/schema.sql`, create private `product-images` bucket, and run authenticated E2E |
| Live PaddleOCR + YOLO Inference & ReportLab PDF Bytes | Local Python `3.15.2` environment lacks `opencv-contrib-python`, `paddlepaddle`, `paddleocr`, `ultralytics`, `torch`, `reportlab` wheels, and repo contains no raster `.jpg`/`.png` test packet images | **BLOCKED** | Create Python `3.10–3.12` venv, install `backend/requirements.txt`, upload a real `.jpg`/`.png` packet image |
| Live Gemini API Explanation Call | `GEMINI_API_KEY` not configured in `backend/.env` (deterministic fallback explanation verified in unit tests) | **BLOCKED** | Set `GEMINI_API_KEY` in `backend/.env` and verify live explanation call |
| Live Email Expiry Delivery | No SMTP / Resend credentials or durable scheduler configured (`delivery_performed: false`) | **BLOCKED** | Configure `RESEND_API_KEY` + durable scheduler/cron and test with controlled recipient |
