# SmartPack Compliance

**Packaging Compliance Intelligence**  
*Every Label Tells a Story. Make Sure It Meets the Standard.*

SmartPack Compliance is a web-based system designed to inspect food and packaged commodity labels and support compliance checks under Indian Legal Metrology and FSSAI requirements, with three integrated user portals:

1. **Customs Officer Portal** — Label inspection workflow, OCR extraction review, 3D declaration mapping, violation breakdowns, inspection history, and formal PDF report downloads.
2. **Shopkeeper Portal** — Packaged SKU inventory management, batch & image uploads, interactive 3D package views, inspection requests, and shelf-life expiry monitoring.
3. **Admin Portal** — Platform-wide KPIs, user access & status management, regulatory rulebook governance, inspection oversight, and audit logs.

## Project Overview

The system allows users to upload product packaging images, extract label information using OCR and YOLO-based field detection, store product and inspection data, evaluate deterministic regulatory compliance rules with optional Gemini AI explanations, and generate PDF compliance reports.

## Main Modules

- **Frontend:** React, Vite, TypeScript, Tailwind CSS, React Router, Axios, Recharts.
- **Backend:** FastAPI and Python.
- **Database and Storage:** Supabase and PostgreSQL (private Storage bucket `product-images`).
- **OCR:** PaddleOCR.
- **Object Detection:** Ultralytics YOLO.
- **Compliance & AI:** Deterministic Legal Metrology / FSSAI rule engine + optional Gemini explanation service + expiry monitoring.
- **Reports:** ReportLab PDF inspection reports.

## User Roles

- **Shopkeeper:** Manage products, upload packaging images, monitor expiry alerts, and view relevant product inspections.
- **Customs Officer:** Create inspections, review extracted information, run compliance checks, and download PDF reports.
- **Admin:** Manage administrative operations, user access, audit logs, and legal-rule governance.

## Backend & Integration Documentation

Refer to [API_HANDOVER.md](API_HANDOVER.md) and the integration documents (`INTEGRATION_*.md`) for:

- Backend setup and configuration.
- Database schema and access policies (`database/schema.sql`).
- API endpoints and request/response contracts.
- Authentication and authorization.
- OCR and YOLO processing workflow.
- Deterministic compliance, Gemini explanation, and expiry automation.
- PDF report generation and deployment considerations.

## Important Notes

- Configure environment variables using `.env.example` (frontend) and `backend/.env.example` (backend).
- Never commit actual `.env` files, API keys, or service-role secrets.
- OCR and object-detection results require human verification before final compliance decisions.
- The YOLO detection model currently has experimental accuracy and should not be treated as production-grade.
- Unverified/pending regulatory rules remain blocked until verified by a qualified legal reviewer.

---

## Frontend Application Quick Start (Windows PowerShell)

From the repository root:

```powershell
npm install
npm run dev
```

Then open the local URL printed by Vite in your browser (typically `http://localhost:5173`).

### How to Access Demo Mode

SmartPack defaults to **Demo Mode** (`VITE_DEFAULT_MODE=demo`), allowing full interactive evaluation without needing a running backend:

1. On launch, the 10-second **Cinematic Studio Introduction** plays once per browser session (with a **Skip Intro** button and `prefers-reduced-motion` support).
2. On the Sign In screen, ensure **Demo Mode** is selected at the top.
3. Click any of the three **Quick Access — Demo Accounts** cards (`Customs Officer`, `Shopkeeper`, or `Admin`), or sign in manually using:
   - `officer@smartpack.demo` / `demo-officer`
   - `shopkeeper@smartpack.demo` / `demo-shopkeeper`
   - `admin@smartpack.demo` / `demo-admin`

> **Notice:** Demo Mode uses explicitly labelled local demonstration datasets and simulated workflows. Demo records are never mixed with Live Mode records.

### How to Configure & Switch to Live Mode

1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Set `VITE_API_BASE_URL` to your running FastAPI server:
   ```env
   VITE_API_BASE_URL=http://localhost:8000
   VITE_DEFAULT_MODE=live
   ```
3. Restart `npm run dev`, or toggle **Live Mode** directly on the Sign In screen or from your **Account & Profile** page.

### Frontend Production Build

Run TypeScript type-checking and build the production bundle:

```powershell
npm run typecheck
npm run build
```

Preview the production bundle locally:

```powershell
npm run preview
```
