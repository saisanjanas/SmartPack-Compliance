# SmartPack Compliance — Setup & Run Instructions

## 1. Prerequisites

- **Node.js & npm:** Verified with Node `v26.12.1` and npm `11.20.0`.
- **Python:** Python `3.10–3.12` recommended for full PaddleOCR/PyTorch/Ultralytics ML wheels (note: core FastAPI/Supabase/Member 3 compliance tests also run on Python `3.15.2`, where `paddlepaddle`/`torch`/`cv2`/`reportlab` wheels are unavailable and OCR/PDF routes return `503` cleanly if missing).
- **Supabase Project:** Required for Live Mode authentication, PostgreSQL tables (`database/schema.sql`), and private Storage bucket `product-images`.

---

## 2. Database & Storage Setup (Supabase)

1. Execute `database/schema.sql` in your Supabase SQL Editor (note: verify the trailing typo `s` on line 536 is excluded if running the whole file verbatim).
2. Create a **private** Storage bucket named `product-images` (never set to public).
3. Configure storage policies allowing authenticated uploads/reads scoped to authorized users.
4. Confirm `on_auth_user_created` trigger creates rows in `public.profiles`.

---

## 3. Backend Setup (Windows PowerShell)

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Populate `backend/.env` (never commit real secrets):

```env
SUPABASE_URL=https://<your-project>.supabase.co
SUPABASE_PUBLISHABLE_KEY=<your-anon-publishable-key>
SUPABASE_SECRET_KEY=<your-service-role-secret-key>
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_TIMEOUT_MS=15000
RESEND_API_KEY=
NOTIFICATION_FROM_EMAIL=
EXPIRY_REMINDER_DAYS=30,7,1
```

Verify the YOLO checkpoint exists at:
`runs/detect/runs/smartpack/legal_metrology_baseline_v1-2/weights/best.pt` (CPU inference configured by default in `yolo_detection_service.py`).

Start FastAPI:

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

---

## 4. Frontend Setup (Windows PowerShell)

From the repository root:

```powershell
npm ci
Copy-Item .env.example .env
```

Configure `.env` for Live Mode:

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_DEFAULT_MODE=live
VITE_ENABLE_DEMO=false
VITE_API_TIMEOUT_MS=60000
```

*(Set `VITE_DEFAULT_MODE=demo` and `VITE_ENABLE_DEMO=true` if Demo Mode toggle is desired.)*

Run locally or build:

```powershell
npm run dev
npm run typecheck
npm run build
```

---

## 5. Verification Commands

Backend tests & compile check:

```powershell
cd backend
python -m compileall app
python -m unittest discover -v
```

Frontend typecheck & production build:

```powershell
npm run typecheck
npm run build
```
