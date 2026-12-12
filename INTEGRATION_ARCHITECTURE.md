# SmartPack Compliance — Integrated Architecture

## End-to-End Architecture Diagram

```mermaid
flowchart TD
    UI["React + Vite + TypeScript UI (Member 1)"]
    Demo["Demo Store (Demo Mode Only)"]
    API["FastAPI Application (backend/app/main.py)"]

    subgraph Routes["API Routes (/api/v1/* and canonical root aliases)"]
        RAuth["/auth/* (Login, Register, Me, Logout, Forgot Password)"]
        RProd["/products/* (CRUD, Expiry Alerts)"]
        RImg["/product-images/* (Private Storage Upload/List + Signed URLs)"]
        RInsp["/inspections/* (Analyze, Create, Request, List, Detail, Run Compliance, PDF)"]
        RComp["/compliance/* (Rules, Admin Governance, Evaluate, Readiness)"]
        RExp["/expiry/* & /notifications/* (30/7/1-day Windows)"]
        RAdm["/admin/* (Users, Roles, Status, Audit Logs)"]
    end

    subgraph M2["Member 2 Services"]
        Pre["image_preprocessing.py"]
        YOLO["yolo_detection_service.py (best.pt)"]
        OCR["ocr_service.py (PaddleOCR)"]
        Ext["product_extraction.py"]
        PDF["pdf_report_service.py (ReportLab)"]
    end

    subgraph M3["Member 3 Services"]
        Pipe["member3_pipeline.py"]
        Field["field_extractor.py"]
        Engine["compliance_engine.py + rule_evaluator.py"]
        Gemini["gemini_explainer.py (Explanation-Only)"]
        Gov["admin_regulatory_workflow.py"]
        Exp["expiry_checker.py + expiry_automation.py"]
    end

    Bridge["integrated_inspection_service.py"]
    DB["Supabase Auth, PostgreSQL (7 tables) & Private Storage"]

    UI -->|Demo Mode| Demo
    UI -->|Live Mode HTTPS/JSON + Bearer JWT| API
    API --> RAuth & RProd & RImg & RInsp & RComp & RExp & RAdm
    RAuth & RProd & RImg & RAdm --> DB
    RInsp --> Pre --> YOLO --> OCR --> Ext
    Ext --> Bridge --> Pipe
    Pipe --> Field --> Engine --> Gemini
    Bridge -->|Persist findings + status| DB
    RInsp --> PDF
    RComp --> Gov & Pipe
    RExp --> Exp --> DB
```

## Key Architectural Principles Enforced

1. **Deterministic Authority:** `compliance_engine.py` and `member3_pipeline.py` are the sole authorities for `compliance_status` (`compliant`, `non_compliant`, `needs_review`). Gemini (`gemini_explainer.py`) only generates plain-language explanations and restores the deterministic status afterwards.
2. **Data Separation:** Saved `products` rows are never silently overwritten by OCR guesses. Raw OCR text (`raw_ocr_text`), structured OCR extractions (`extracted_data`), compliance findings (`inspection_results`), and optional AI summaries remain distinct.
3. **Fail-Closed Regulatory Governance:** When no verified, automation-enabled, in-force rules apply (`usable_rule_version_count: 0` in the current catalogue), `check_compliance()` returns `NO_USABLE_RULES` / `needs_review`, and preliminary completeness checks are shown strictly for human review.
4. **Private Storage Preservation:** `product-images` stays private; authorized reads generate short-lived signed URLs (`300s`) after verifying product ownership/role.
