# SmartPack Compliance — Backend API Handover

**Owner:** Member 2 — Backend, Database and OCR
**Branch:** `feature/backend-ocr`
**Purpose:** Integration reference for Member 1 (frontend), Member 3 (AI/compliance/automation), and Antigravity.

---

## 1. Project overview

SmartPack Compliance is a web application for inspecting food-package labels against applicable Indian labelling and Legal Metrology requirements.

Core flow:

1. A shopkeeper or customs officer works with a product record.
2. A package image is uploaded to the private Supabase Storage bucket.
3. An authorised customs officer creates an inspection.
4. The backend downloads the selected image, preprocesses it, runs YOLO field detection and PaddleOCR, and extracts available product information.
5. Compliance checks can be recorded as inspection results.
6. The inspection and its results can be downloaded as a PDF report.
7. Shopkeepers can retrieve their products and upcoming expiry alerts.

The OCR and YOLO outputs are assistive. The current implementation requires human verification and must not be represented as guaranteed legal-compliance accuracy.

## 2. Technology stack

- Python; FastAPI; Pydantic
- Supabase Auth, PostgreSQL and private Supabase Storage
- PaddleOCR 3.8.0 / PaddlePaddle 3.2.0
- Ultralytics 8.4.230; PyTorch 2.15.0; torchvision 0.29.2
- OpenCV; NumPy
- ReportLab for PDF reports
- CPU inference is explicitly configured for YOLO. The developer environment is an AMD Ryzen AI 7 350 / Radeon 860M laptop without CUDA.

See `backend/requirements.txt` for pinned dependencies. These are the versions recorded in the working environment; verify compatibility before changing them.

## 3. Repository structure and responsibilities

Relevant backend structure:

```text
backend/
  .env.example
  requirements.txt
  app/
    main.py
    product_schemas.py
    auth/
      client.py
      config.py
      schemas.py
    routes/
      auth.py
      products.py
      product_images.py
      inspections.py
    services/
      image_preprocessing.py
      ocr_service.py
      yolo_detection_service.py
      product_extraction.py
      pdf_report_service.py
database/
  schema.sql
  database-design.md
runs/
  detect/runs/smartpack/legal_metrology_baseline_v1-2/weights/best.pt
```

Do not use `.backup*`, `__pycache__`, or `.pyc` files as active application modules. Keep local virtual environments, `.env`, debug images, and temporary test files out of Git unless explicitly required.

`backend/app/main.py` registers the auth, products, product-images and inspections routers. It also exposes `/` and `/health`.

## 4. Local setup and run

From the repository root in PowerShell:

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Fill `backend/.env` with your own Supabase project credentials. Never commit or share the real `.env` file.

```env
SUPABASE_URL=
SUPABASE_PUBLISHABLE_KEY=
SUPABASE_SECRET_KEY=
```

Start the API from the `backend` directory:

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Local URLs:

- API base: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`
- Health: `http://127.0.0.1:8000/health`

The verified health response was:

```json
{"status":"healthy","application":"SmartPack Compliance"}
```

For cloud deployment, configure environment variables in the hosting provider and use the deployed HTTPS API URL. Do not use localhost in the deployed frontend.

## 5. Environment and Supabase configuration

`backend/app/auth/config.py` loads `backend/.env` and reads:

- `SUPABASE_URL`
- `SUPABASE_PUBLISHABLE_KEY`
- `SUPABASE_SECRET_KEY`

The actual `.env` is ignored by Git. `backend/.env.example` contains empty placeholders.

The private Storage bucket is named `product-images`. It must exist in the target Supabase project and have suitable policies. Uploaded object paths follow:

```text
<user_id>/<product_id>/<uuid>.<extension>
```

The upload endpoint stores metadata in `product_images`; it does not return a public image URL.

## 6. Database overview

The supplied `database/schema.sql` defines these seven public tables:

1. `profiles`
2. `products`
3. `product_images`
4. `legal_rules`
5. `inspections`
6. `inspection_results`
7. `audit_logs`

Important relationships:

- `profiles.id` references `auth.users.id`.
- `products.created_by` references `profiles.id`.
- `product_images.product_id` references `products.id`; `uploaded_by` references `profiles.id`.
- `inspections.product_id` references `products.id`; `inspected_by` references `profiles.id`.
- `inspection_results.inspection_id` references `inspections.id`; `legal_rule_id` references `legal_rules.id`.
- `audit_logs.user_id` references `profiles.id`.

The schema enables RLS on all seven tables and defines role-aware policies. The supplied SQL contains 16 policies; the design document reportedly states 17, so reconcile that discrepancy against the actual Supabase project. The schema defines `public.get_user_role()` and a trigger function `public.handle_new_user()` to create a default shopkeeper profile after signup. Verify trigger behaviour in the target Supabase project.

Roles used by the backend:

- `shopkeeper`
- `customs_officer`
- `admin`

Do not allow ordinary users to promote themselves to officer or admin. Role assignment must be trusted/admin-controlled. RLS and API checks are both important; test them together.

## 7. Authentication contract

All protected endpoints expect:

```http
Authorization: Bearer <access_token>
```

### `POST /auth/signup`

Request:

```json
{
  "full_name": "Example User",
  "email": "user@example.com",
  "password": "password-at-least-8"
}
```

`full_name` is 2–100 characters; password is 8–128 characters. Response includes a message, `user_id`, `email`, and `email_confirmation_required`. If confirmation is required, the user must confirm their email before login.

### `POST /auth/login`

Request:

```json
{
  "email": "user@example.com",
  "password": "password-at-least-8"
}
```

Response includes `access_token`, `refresh_token`, `token_type: "bearer"`, `user_id`, and `email`. Store tokens securely in the frontend and attach the access token to protected API requests.

### `POST /auth/logout`

Requires bearer token. Calls Supabase logout and returns a message. There is no backend refresh-token endpoint in the current route set; handle refresh according to the Supabase client/auth strategy agreed during integration.

Invalid credentials/token generally return 401. Missing or insufficient role/profile can return 403.

## 8. API reference

There are 18 application endpoints across four routers, plus `/` and `/health`.

### Authentication

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | `/auth/signup` | Public | Register user |
| POST | `/auth/login` | Public | Login and obtain tokens |
| POST | `/auth/logout` | Bearer token | Logout |

### Products

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | `/products/` | Authenticated | Create product |
| GET | `/products/` | Authenticated | List products; shopkeeper sees own, officer/admin see all |
| GET | `/products/expiry-alerts?days=30` | Authenticated | Products expiring within requested number of days |
| GET | `/products/{product_id}` | Authenticated | Get product, subject to ownership/role |
| PATCH | `/products/{product_id}` | Authenticated | Update product, subject to ownership/role |

`days` defaults to 30 and is constrained to 1–365. Date calculations use `Asia/Kolkata`; results are ordered by earliest expiry and include `days_remaining`. Shopkeepers are scoped to their own products.

`ProductCreate` requires `product_name` (1–255 characters). Optional fields include `brand`, `category`, `manufacturer`, `packer`, `marketer`, `batch_number`, `manufacture_date`, `packing_date`, `expiry_date`, `best_before`, `mrp`, `net_quantity`, `ingredients`, `nutrition_info`, `allergens`, `fssai_license_no`, `country_of_origin`, `source_dataset`, and `source_record_id`. Dates use date values; MRP is non-negative Decimal; `nutrition_info` is a dictionary. Extra fields are forbidden. `ProductUpdate` accepts optional updates to the same product attributes and rejects an empty update.

### Product images

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | `/product-images/{product_id}` | Authenticated; product ownership/role checked | Upload package image |
| GET | `/product-images/{product_id}` | Authenticated; product ownership/role checked | List image metadata |

Upload is `multipart/form-data` with:

- `file` (required)
- `image_type` (required: `front`, `back`, or `other`)
- `source_dataset` (optional)
- `source_image_id` (optional)

Maximum file size is 10 MB. JPEG, PNG and WEBP are accepted; MIME and file signature are checked. The backend uploads to the private `product-images` bucket and inserts metadata. If metadata insertion fails, it attempts to remove the uploaded object. The response includes metadata/storage path, not a public URL.

Frontend: use `FormData`; do not manually set the multipart `Content-Type` header because the browser/Axios must add the boundary.

### Inspections and compliance results

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | `/inspections/` | Customs officer/admin | Create inspection and optionally run OCR |
| GET | `/inspections/` | Authenticated; role-scoped | List inspections |
| GET | `/inspections/{inspection_id}` | Authenticated; role-scoped | Get inspection |
| PATCH | `/inspections/{inspection_id}` | Officer/admin; officer limited to own inspection | Update inspection |
| POST | `/inspections/{inspection_id}/results` | Officer/admin; officer limited to own inspection | Add compliance result |
| GET | `/inspections/{inspection_id}/results` | Authenticated; inspection access checked | List compliance results |
| GET | `/inspections/{inspection_id}/report` | Authenticated; inspection access checked | Download PDF report |

Create inspection request:

```json
{
  "product_id": "UUID",
  "image_id": "optional-image-UUID"
}
```

`image_id` may be omitted; the backend selects the latest product image. If no image is available, it can create a pending inspection without OCR. If an image is available, the endpoint marks processing, downloads the private image, runs OCR/extraction synchronously, then saves the completed inspection. The response message is `Inspection created and OCR processing completed`.

Inspection update accepts optional fields:

- `status`: `pending`, `processing`, `completed`, `failed`
- `compliance_status`: `compliant`, `non_compliant`, `needs_review`
- `raw_ocr_text`
- `extracted_data` (object)
- `ocr_confidence` (0–1)

Compliance result request:

```json
{
  "field_checked": "MRP",
  "legal_rule_id": "optional-rule-UUID",
  "extracted_value": "₹70",
  "expected_value": "Declared MRP on package",
  "result": "pass",
  "explanation": "Explanation of the check",
  "evidence": "Evidence/source text",
  "confidence": 0.95
}
```

`field_checked` is required (1–255 characters). `result` must be one of `pass`, `fail`, `warning`, `not_found`, `needs_review`. `confidence` is optional and constrained to 0–1. `legal_rule_id`, extracted/expected values, explanation and evidence are optional.

The backend's `get_inspection_record` allows officers/admins and allows shopkeepers to access inspections of their own products or inspections they created, subject to the route's checks. Officers can update/add results only for their own inspections; admins can manage any.

### Report download

`GET /inspections/{inspection_id}/report` returns `application/pdf` with an attachment filename like `inspection-<inspection_id>.pdf`. Frontend must read the response as a Blob and trigger a file download, not parse JSON.

The PDF includes inspection metadata, product fields, compliance result rows, raw OCR text and extracted data when present, generation time in IST, and a manual-verification disclaimer. It is generated in memory using ReportLab; it is not stored as a permanent server-side report file.

## 9. OCR and YOLO pipeline

`POST /inspections/` invokes `extract_text(image_bytes)` when an image is selected.

Pipeline:

1. `preprocess_image` processes the uploaded bytes and returns enhanced image bytes and dimensions.
2. OpenCV decodes the enhanced image.
3. PaddleOCR runs on the full image. This is the primary OCR output.
4. YOLO detects likely label-field regions.
5. Each detected crop is expanded with surrounding context, padded, enlarged 2x and passed separately to PaddleOCR.
6. Full-image OCR and YOLO-crop OCR are passed to `extract_product_information`.

### PaddleOCR output

`extract_text` returns:

- `image_width`, `image_height`
- `total_text_lines`
- `extracted_text`: entries with `text`, `confidence`, `bounding_box`
- `total_detections`
- `detected_fields`: YOLO class/field, YOLO confidence, box, crop text lines and `review_required`
- `total_crop_text_lines`
- `review_required: true`

The OCR engine is lazily loaded once per process and reused.

### YOLO configuration

The service loads this checkpoint relative to the repository root:

```text
runs/detect/runs/smartpack/legal_metrology_baseline_v1-2/weights/best.pt
```

Inference uses confidence threshold `0.25`, image size `640`, and `device="cpu"`. The model is loaded once per process. If the checkpoint is missing, the service raises `FileNotFoundError`. The checkpoint must be included in deployment or the model path must be made configurable and supplied through the deployment process.

Nine classes:

1. `CONSUMER_CARE`
2. `COUNTRY_OF_ORIGIN`
3. `EXPIRY_DATE`
4. `GENERIC_NAME`
5. `MANUFACTURER_DETAILS`
6. `MANUFACTURING_DATE`
7. `MRP_BLOCK`
8. `NET_QUANTITY`
9. `UNIT_SALE_PRICE`

Each detection contains `class_id`, `field_name`, `confidence`, and `bounding_box: [x1, y1, x2, y2]`.

### Confidence semantics and limitations

- PaddleOCR line confidence is text-recognition confidence.
- YOLO confidence is a detection score.
- `inspections.ocr_confidence` is the mean confidence of full-image OCR lines, rounded to four decimal places. It is not extraction accuracy, field correctness, or compliance accuracy.
- YOLO is experimental and crop detections are supplemental evidence; full-image OCR remains primary.
- OCR execution is synchronous inside the inspection-create HTTP request. The frontend should show a loading state; there is no background worker or polling contract in the current implementation.
- Inspection creation sets `review_required: true`.
- Do not advertise the model as production-grade or claim guaranteed legal verification.

## 10. Product extraction contract

`extract_product_information` returns these keys:

| Output key | Current status |
|---|---|
| `mrp` | Implemented; regex, prefers `MRP_BLOCK` crop |
| `net_weight` | Implemented; quantity/unit regex, prefers `NET_QUANTITY` crop |
| `packing_date` | Implemented; label/nearby date |
| `manufacturing_date` | Implemented; crop or labelled OCR |
| `expiry_or_use_by_date` | Implemented; crop or labelled OCR |
| `batch_or_lot_number` | Implemented; label followed by alphanumeric value |
| `generic_product_name` | Implemented; crop or labelled OCR |
| `manufacturer_or_marketer` | Implemented; crop or labelled OCR |
| `consumer_care_details` | Implemented; heading/contact-line heuristic |
| `country_of_origin` | Implemented; explicit origin-label heuristic |
| `ingredients` | Implemented; heading and bounding-box/spatial heuristic |
| `brand_name` | Placeholder; returns unavailable/None |
| `product_name` | Placeholder; returns unavailable/None |
| `nutrition_information` | Placeholder; returns unavailable/None |
| `unit_sale_price` | Placeholder; returns unavailable/None |

The result also includes `raw_ocr_lines` and `review_required: true`. Field objects can include `value`, `confidence`, `source_text`, `status`, `recognized_lines` and `review_required`, depending on the field. Missing fields are represented as unavailable rather than guessed.

Extraction uses regular expressions and nearby OCR lines. Ingredients collection uses the location of an `INGREDIENTS` heading and nearby OCR boxes, with stop headings. These heuristics can produce incomplete or incorrect values; verify all extracted values manually before compliance decisions or writing them as authoritative product data.

Note the naming difference between extraction output (`net_weight`, `manufacturing_date`, `expiry_or_use_by_date`, etc.) and product database/API fields (`net_quantity`, `manufacture_date`, `expiry_date`). Integration code must explicitly map these names; do not assume they are identical.

## 11. Member 3 compliance integration

The backend provides persistence endpoints; the compliance engine must calculate and submit the results.

Suggested workflow:

1. Read the inspection and its `extracted_data`.
2. Read applicable records from `legal_rules` using the agreed Supabase/backend access pattern.
3. Evaluate each required field against the rule and product category/context.
4. Submit one or more result records using `POST /inspections/{inspection_id}/results`.
5. Update inspection `compliance_status` and any required status using `PATCH /inspections/{inspection_id}`.
6. The frontend reads `GET /inspections/{inspection_id}/results` and the inspection record.
7. The report endpoint includes saved results.

Use only the accepted result values: `pass`, `fail`, `warning`, `not_found`, `needs_review`. Define and document how individual results roll up to `compliant`, `non_compliant`, or `needs_review`; the current API accepts those overall statuses but does not itself define a complete legal decision engine.

## 12. Member 1 frontend integration

Frontend stack recorded for Member 1: React + Vite + TypeScript, Tailwind, React Router, Axios, Recharts and Vercel.

Recommended integration:

- Configure a single API base URL using a Vite environment variable, e.g. `VITE_API_BASE_URL`.
- Use Axios request configuration/interceptor to attach `Authorization: Bearer <access_token>`.
- Handle 401 (session invalid) and 403 (role/permission denied) distinctly.
- Keep role-specific routes and UI aligned with backend permissions; the backend remains authoritative.
- Use `FormData` for product image uploads.
- Show a loading state while creating an OCR inspection because OCR is synchronous.
- Treat missing extracted fields as unavailable; do not display placeholders as verified values.
- Download inspection report as Blob.
- Use `/products/expiry-alerts?days=30` for the shopkeeper expiry view/automation input.
- Do not expose `SUPABASE_SECRET_KEY` in frontend environment variables. Only public client configuration may be used in browser code.

Example Axios setup:

```typescript
import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
});

api.interceptors.request.use((config) => {
  const token = /* retrieve current Supabase access token */;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
```

Example multipart upload:

```typescript
const form = new FormData();
form.append("file", file);
form.append("image_type", "back");
await api.post(`/product-images/${productId}`, form);
```

Example PDF download:

```typescript
const response = await api.get(
  `/inspections/${inspectionId}/report`,
  { responseType: "blob" }
);
const url = URL.createObjectURL(response.data);
const link = document.createElement("a");
link.href = url;
link.download = `inspection-${inspectionId}.pdf`;
link.click();
URL.revokeObjectURL(url);
```

These are integration examples; adapt token retrieval and cleanup to the actual frontend implementation.

## 13. Known limitations and integration risks

1. The YOLO checkpoint path is local/repository-relative and must be present in cloud deployment.
2. CPU inference and synchronous OCR may make inspection requests slow; hosting request timeouts and memory limits must be tested.
3. OCR and extraction require manual verification.
4. Four extraction fields are placeholders.
5. `ocr_confidence` is not compliance accuracy.
6. The API currently has no refresh-token endpoint, background OCR job, pagination contract, or public image URL response.
7. The private Storage bucket and its policies must be configured in the target Supabase project.
8. RLS policy count differs between supplied SQL and design documentation (16 vs 17); reconcile.
9. The database trigger for profile creation exists in supplied SQL but must be runtime-tested.
10. Confirm CORS settings for the deployed frontend origin before cloud integration.
11. Confirm that API response shapes and role handling match the actual frontend and compliance modules before final deployment.

## 14. Integration and deployment checklist for Antigravity

- [ ] Inspect all three member branches and preserve their work; do not assume branch contracts match.
- [ ] Keep backend secrets server-side; never commit `.env`.
- [ ] Confirm Supabase project URL, auth settings, schema, RLS, trigger and private Storage bucket.
- [ ] Ensure the YOLO `best.pt` checkpoint is packaged or configure a reliable model artifact location.
- [ ] Configure backend environment variables and frontend `VITE_API_BASE_URL`.
- [ ] Configure CORS for the deployed frontend origin.
- [ ] Verify signup, email confirmation (if enabled), login and logout.
- [ ] Test shopkeeper, customs officer and admin access, including expected 401/403 responses.
- [ ] Test product create/list/get/update and expiry alerts.
- [ ] Test image upload, metadata listing, private storage access and invalid file rejection.
- [ ] Test inspection creation with an image and without an image.
- [ ] Test OCR output, extraction placeholders and manual-review presentation.
- [ ] Test compliance result creation/listing and overall inspection status updates.
- [ ] Test PDF download in the browser.
- [ ] Test end-to-end workflows with real package images and human verification.
- [ ] Check deployment timeouts, CPU/memory requirements and logs.
- [ ] Confirm no secrets, virtual environments, debug images or accidental backup files are included in the release.
- [ ] Update this document if routes, schemas, model paths or response contracts change.

## 15. API verification

The backend was started locally with Uvicorn. `/health` returned a healthy response and Swagger UI at `/docs` displayed the registered route groups. This is a startup/docs check, not a substitute for full authenticated end-to-end testing.

**Local API base URL:** `http://127.0.0.1:8000`
**Swagger:** `http://127.0.0.1:8000/docs`
