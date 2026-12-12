# SmartPack Compliance — Frontend Application

**Packaging Compliance Intelligence**  
*Every Label Tells a Story. Make Sure It Meets the Standard.*

SmartPack Compliance is a packaged food inspection, label declaration extraction, expiry monitoring, and Indian regulatory compliance platform with three integrated user portals:

1. **Customs Officer Portal** — Label inspection workflow, OCR extraction review, 3D declaration mapping, violation breakdowns, inspection history, and formal PDF report downloads.
2. **Shopkeeper Portal** — Packaged SKU inventory management, batch & image uploads, interactive 3D package views, inspection requests, and shelf-life expiry monitoring.
3. **Admin Portal** — Platform-wide KPIs, user access & status management, regulatory rulebook governance, inspection oversight, and audit logs.

---

## Quick Start (Windows PowerShell)

Open Windows PowerShell inside the project folder and run:

```powershell
cd SmartPack-Compliance-Frontend
npm install
npm run dev
```

Then open the local URL printed by Vite in your browser (typically `http://localhost:5173`).

---

## How to Access Demo Mode

SmartPack defaults to **Demo Mode** (`VITE_DEFAULT_MODE=demo`), allowing full interactive evaluation without needing a running backend:

1. On launch, the 10-second **Cinematic Studio Introduction** plays once per browser session (with a **Skip Intro** button and `prefers-reduced-motion` support).
2. On the Sign In screen, ensure **Demo Mode** is selected at the top.
3. Click any of the three **Quick Access — Demo Accounts** cards (`Customs Officer`, `Shopkeeper`, or `Admin`), or sign in manually using:
   - `officer@smartpack.demo` / `demo-officer`
   - `shopkeeper@smartpack.demo` / `demo-shopkeeper`
   - `admin@smartpack.demo` / `demo-admin`

> **Notice:** Demo Mode uses explicitly labelled local demonstration datasets and simulated workflows. Demo records are never mixed with Live Mode records.

---

## How to Configure & Switch to Live Mode

1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Set `VITE_API_BASE_URL` to your running FastAPI server (repository branch `feature/backend-ocr`):
   ```env
   VITE_API_BASE_URL=http://localhost:8000
   VITE_DEFAULT_MODE=live
   ```
3. Restart `npm run dev`, or toggle **Live Mode** directly on the Sign In screen or from your **Account & Profile** page.

---

## Pending Backend Integrations & Contract Alignment

Because the shared FastAPI backend (`feature/backend-ocr`) and Member 3 regulatory/expiry services were not present locally during frontend packaging, Live Mode service modules (`src/services/*.ts`) target standard REST endpoint paths (`/api/v1/auth/*`, `/api/v1/products`, `/api/v1/product-images/upload`, `/api/v1/inspections/*`, `/api/v1/compliance/*`, `/api/v1/expiry/products`, `/api/v1/notifications`, `/api/v1/admin/*`). Verify exact endpoint paths and Pydantic field names against your Swagger `/docs` before enabling Live Mode in production:

- **Authentication & User Roles:** `/api/v1/auth/login`, `/api/v1/auth/register`, `/api/v1/auth/me`
- **Products & Product Images:** `/api/v1/products`, `/api/v1/product-images/upload`
- **OCR & Inspection Pipeline:** `/api/v1/inspections/analyze`, `/api/v1/inspections`
- **Member 3 Compliance & Expiry Services:** `/api/v1/compliance/rules`, `/api/v1/compliance/evaluate`, `/api/v1/expiry/products`
- **Notifications & Admin Audit Logs:** `/api/v1/notifications`, `/api/v1/admin/users`, `/api/v1/admin/audit-logs`

---

## Production Build

Run TypeScript type-checking and build the production bundle:

```powershell
npm run typecheck
npm run build
```

Preview the production bundle locally:

```powershell
npm run preview
```
