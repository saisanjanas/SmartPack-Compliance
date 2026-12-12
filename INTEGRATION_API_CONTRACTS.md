# SmartPack Compliance — Verified API Contracts

All backend routes are registered at their canonical Member 2 paths (`/auth`, `/products`, `/product-images`, `/inspections`, `/compliance`, `/expiry`, `/notifications`, `/admin`) **and** mounted under `/api/v1` for the React frontend (`src/services/*.ts`).

## Contract Matrix

| Feature | Frontend Service Call | Backend Route(s) | Roles Allowed | Notes |
| --- | --- | --- | --- | --- |
| Health | `checkBackendHealth()` | `GET /health`, `GET /` | Public | Returns `{"status":"healthy"}` |
| Login | `authService.login()` | `POST /api/v1/auth/login`, `POST /auth/login` | Public | Returns JWT + `user` profile (`profiles`) |
| Register / Signup | `authService.register()` | `POST /api/v1/auth/register`, `POST /auth/signup` | Public | Admin self-registration blocked (`403`) |
| Current User | `authService.getCurrentUser()` | `GET /api/v1/auth/me`, `GET /auth/me` | Authenticated | Frontend normalizes `customs_officer` -> `officer` |
| Forgot Password | `authService.requestPasswordReset()` | `POST /api/v1/auth/forgot-password` | Public | Calls Supabase password reset email |
| Logout | `authService.logout()` | `POST /api/v1/auth/logout` | Authenticated | Calls Supabase logout + clears browser token |
| List Products | `productService.listProducts()` | `GET /api/v1/products/`, `GET /products/` | Shopkeeper (own), Officer, Admin | Maps `product_name` <-> `name`, `manufacture_date` <-> `manufacturing_date`, `net_quantity` <-> `net_quantity_declared`, `fssai_license_no` <-> `fssai_license` |
| Get Product | `productService.getProductById()` | `GET /api/v1/products/{id}` | Shopkeeper (own), Officer, Admin | Enriched with signed image URLs |
| Create Product | `productService.createProduct()` | `POST /api/v1/products/` | Shopkeeper, Officer, Admin | Created before uploading images |
| Update Product | `productService.updateProduct()` | `PATCH /api/v1/products/{id}` | Shopkeeper (own), Officer, Admin | Uses `PATCH` (aligned with Member 2) |
| Delete Product | `productService.deleteProduct()` | Not implemented in Member 2/RLS | — | Frontend surfaces clear backend error if called |
| Upload Image | `productImageService.uploadProductImage()` | `POST /api/v1/product-images/{product_id}` | Shopkeeper (own), Officer, Admin | Accepts `file` + `image_type` (`front`/`back`/`other`), max 10 MB JPEG/PNG/WEBP |
| List Images | `productImageService.listProductImages()` | `GET /api/v1/product-images/{product_id}` | Shopkeeper (own), Officer, Admin | Returns metadata + 300s private `signed_url` |
| Analyze Label (OCR + Compliance) | `inspectionService.analyzeProductLabel()` | `POST /api/v1/inspections/analyze` | Customs Officer, Admin | Multipart `front_image`, optional `back_image`, `product_id`, `product_name`; runs YOLO + PaddleOCR + Member 3 pipeline + persists findings |
| Create Inspection | — | `POST /api/v1/inspections/`, `POST /inspections/` | Customs Officer, Admin | JSON `{product_id, image_id?}`; runs OCR + compliance if image exists |
| Request Inspection | `inspectionService.requestShopkeeperInspection()` | `POST /api/v1/inspections/request` | Shopkeeper (own), Officer, Admin | Creates `pending` inspection request |
| Run Compliance | `inspectionService.runComplianceCheck()` | `POST /api/v1/inspections/{id}/run-compliance` | Customs Officer (own), Admin | Re-runs `run_integrated_compliance` and persists findings |
| List / Get Inspections | `inspectionService.listInspections()`, `getInspectionById()` | `GET /api/v1/inspections/`, `GET /api/v1/inspections/{id}` | Shopkeeper (own products), Officer, Admin | Unified response with `product`, `extracted_data`, `results`, `compliance_report`, `ai_summary`, `ocr_warnings`, `report_url` |
| PDF Report | `downloadInspectionPdfReport()` | `GET /api/v1/inspections/{id}/report` | Shopkeeper (own products), Officer, Admin | Streams ReportLab `application/pdf` bytes |
| Expiry Alerts & Inventory | `expiryService.getExpiryInventory()` | `GET /api/v1/expiry/products`, `GET /products/expiry-alerts` | Shopkeeper (own), Officer, Admin | Uses Member 3 `check_expiry` + `[30, 7, 1]` windows |
| Notifications | `notificationService.*` | `GET /api/v1/notifications`, `PATCH /.../read`, `PATCH /.../read-all` | Authenticated | In-app reminders (`delivery_performed: false` until email provider configured) |
| Regulatory Rules | `complianceService.listRules()`, `updateRule()` | `GET /api/v1/compliance/rules`, `PUT /api/v1/compliance/rules/{id}` | Read: Authenticated; Write: Admin | Preserves `PENDING_LEGAL_REVIEW` / `DISABLED`; blocks premature activation (`400`) |
| Evaluate Compliance | `complianceService.evaluateDeclarations()` | `POST /api/v1/compliance/evaluate` | Authenticated | Deterministic Member 3 evaluation + optional Gemini explanation |
| Admin Users & Logs | `adminService.*` | `GET /api/v1/admin/users`, `PATCH /.../role`, `PATCH /.../status`, `GET /api/v1/admin/audit-logs` | Admin only (`403` otherwise) | Role updates persisted to `profiles`; status updates use Supabase Auth admin ban/unban |
