"""Integration test suite for the unified SmartPack Compliance FastAPI application."""
from __future__ import annotations

import json
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.routes.products import get_current_user
from app.services.integrated_inspection_service import (
    build_db_inspection_results,
    build_unified_inspection_response,
    run_integrated_compliance,
)


def _mock_user(role: str = "customs_officer", user_id: str | None = None):
    uid = user_id or str(uuid4())
    return lambda: {"id": uid, "role": role}


class TestIntegratedApp(unittest.TestCase):
    def setUp(self):
        app.dependency_overrides.clear()
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()

    def test_health_and_v1_routes_registered(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "healthy")

        openapi = self.client.get("/openapi.json")
        self.assertEqual(openapi.status_code, 200)
        paths = set(openapi.json()["paths"].keys())
        for expected in (
            "/auth/login",
            "/api/v1/auth/login",
            "/api/v1/auth/register",
            "/api/v1/auth/me",
            "/products/",
            "/api/v1/products/",
            "/inspections/analyze",
            "/api/v1/inspections/analyze",
            "/api/v1/inspections/request",
            "/api/v1/compliance/rules",
            "/api/v1/expiry/products",
            "/api/v1/notifications",
            "/api/v1/admin/users",
            "/api/v1/admin/audit-logs",
        ):
            self.assertIn(expected, paths)

    def test_register_forbids_admin_role(self):
        resp = self.client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Bad Actor",
                "email": "bad@example.com",
                "password": "Password123!",
                "role": "admin",
            },
        )
        self.assertEqual(resp.status_code, 403)

    def test_admin_endpoints_reject_non_admin_roles(self):
        app.dependency_overrides[get_current_user] = _mock_user("shopkeeper")
        for path in ("/api/v1/admin/users", "/api/v1/admin/audit-logs"):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 403)

        app.dependency_overrides[get_current_user] = _mock_user("customs_officer")
        resp = self.client.put(
            "/api/v1/compliance/rules/LM_PCR_6_1_E_MRP_2026_V1",
            json={"status": "active"},
        )
        self.assertEqual(resp.status_code, 403)

    def test_compliance_rules_preserve_pending_status_and_block_activation(self):
        app.dependency_overrides[get_current_user] = _mock_user("admin")
        resp = self.client.get("/api/v1/compliance/rules")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreater(data["total"], 0)
        # No unverified rule should be marked active
        self.assertTrue(all(item["status"] != "active" for item in data["items"]))

        # Attempting to activate without approval reference or on a pending rule must be rejected
        pending_rule = next(
            item for item in data["items"]
            if item["verification_status"] == "PENDING_LEGAL_REVIEW"
        )
        put_resp = self.client.put(
            f"/api/v1/compliance/rules/{pending_rule['id']}",
            json={"status": "active", "reason": "Attempt premature activation"},
        )
        self.assertEqual(put_resp.status_code, 400)
        self.assertIn("approval reference", put_resp.json()["detail"].lower())

        put_resp_2 = self.client.put(
            f"/api/v1/compliance/rules/{pending_rule['id']}",
            json={
                "status": "active",
                "reason": "Attempt premature activation",
                "approval_reference": "REF-TEST-001",
            },
        )
        self.assertEqual(put_resp_2.status_code, 400)
        self.assertIn("blocked", put_resp_2.json()["detail"].lower())

    def test_integrated_compliance_preserves_no_usable_rules_and_gemini_isolation(self):
        ocr_text = (
            "Product Name: Masala Oats\n"
            "MRP: Rs. 140.00\n"
            "Net Weight: 400 g\n"
            "Best Before: 9 Months\n"
            "Customer Care: 1800123456\n"
            "Manufactured by: SpiceFoods India Pvt Ltd"
        )
        extracted_data = {
            "mrp": {"value": "140.00", "confidence": 0.92},
            "net_weight": {"value": "400 g", "confidence": 0.88},
        }
        result = run_integrated_compliance(
            raw_ocr_text=ocr_text,
            ocr_extracted_data=extracted_data,
            include_ai_explanations=True,
        )
        # Catalogue has 0 enabled verified rules -> must stay needs_review
        self.assertEqual(result["pipeline_status"], "needs_review")
        self.assertEqual(result["decision_source"], "rule_engine")
        self.assertEqual(result["compliance_report"]["evaluation_state"], "NO_USABLE_RULES")

        # Preliminary observations map cleanly into valid DB inspection_results rows
        rows = build_db_inspection_results(str(uuid4()), result)
        self.assertGreater(len(rows), 0)
        for row in rows:
            self.assertIn(row["result"], {"pass", "fail", "warning", "not_found", "needs_review"})
            self.assertIsNone(row["legal_rule_id"])

    def test_gemini_cannot_override_deterministic_status(self):
        fake_findings = {
            "compliance_status": "non_compliant",
            "evaluation_state": "EVALUATED",
            "review_required": False,
            "total_rules_checked": 1,
            "total_findings": 1,
            "results": [
                {
                    "rule_id": "LM_PCR_6_1_E_MRP",
                    "field_checked": "mrp",
                    "result": "fail",
                    "explanation": "MRP missing",
                }
            ],
        }
        # Even if explainer returns a mutated status, pipeline restores rule_engine output
        with (
            patch("app.services.member3_pipeline.check_compliance", return_value=fake_findings),
            patch(
                "app.services.member3_pipeline.explain_compliance_report",
                return_value={"compliance_status": "compliant", "results": []},
            ),
        ):
            res = run_integrated_compliance(
                raw_ocr_text="Product Name: Sample Biscuit\nNet Weight: 100 g",
                include_ai_explanations=True,
            )
            self.assertEqual(res["pipeline_status"], "non_compliant")
            self.assertEqual(res["decision_source"], "rule_engine")
            self.assertEqual(len(res["compliance_report"]["results"]), 1)

    def test_image_upload_rejects_invalid_mime_type(self):
        app.dependency_overrides[get_current_user] = _mock_user("shopkeeper")
        pid = str(uuid4())
        resp = self.client.post(
            f"/api/v1/product-images/{pid}",
            files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
            data={"image_type": "front"},
        )
        self.assertEqual(resp.status_code, 400)

    def test_unified_inspection_response_preserves_warnings_and_report_url(self):
        iid = str(uuid4())
        payload = build_unified_inspection_response(
            {
                "id": iid,
                "product_id": str(uuid4()),
                "status": "completed",
                "compliance_status": "needs_review",
                "raw_ocr_text": "MRP Rs 50",
                "extracted_data": {"review_required": True},
                "ocr_confidence": 0.85,
            },
            product={"product_name": "Test Item", "brand": "BrandA"},
            results=[],
            pipeline_result={
                "compliance_report": {
                    "evaluation_state": "NO_USABLE_RULES",
                    "message": "Manual review required.",
                    "ai_explanations": {
                        "summary": "AI explanation unavailable.",
                        "summary_source": "fallback",
                    },
                }
            },
        )
        self.assertEqual(payload["report_url"], f"/api/v1/inspections/{iid}/report")
        self.assertEqual(payload["ai_explanation_status"], "fallback")
        self.assertGreaterEqual(len(payload["ocr_warnings"]), 2)

    def test_expiry_endpoint_calculates_buckets_with_mocked_db(self):
        from datetime import date, timedelta

        app.dependency_overrides[get_current_user] = _mock_user("shopkeeper")
        today = date.today()
        mock_rows = [
            {
                "id": str(uuid4()),
                "product_name": "Expired Juice",
                "brand": "B1",
                "category": "Beverages",
                "batch_number": "L1",
                "manufacture_date": (today - timedelta(days=90)).isoformat(),
                "expiry_date": (today - timedelta(days=2)).isoformat(),
            },
            {
                "id": str(uuid4()),
                "product_name": "Urgent Snack",
                "brand": "B2",
                "category": "Snacks",
                "batch_number": "L2",
                "manufacture_date": (today - timedelta(days=60)).isoformat(),
                "expiry_date": (today + timedelta(days=5)).isoformat(),
            },
            {
                "id": str(uuid4()),
                "product_name": "Warning Biscuits",
                "brand": "B3",
                "category": "Biscuits",
                "batch_number": "L3",
                "manufacture_date": (today - timedelta(days=30)).isoformat(),
                "expiry_date": (today + timedelta(days=20)).isoformat(),
            },
            {
                "id": str(uuid4()),
                "product_name": "Fresh Oats",
                "brand": "B4",
                "category": "Grains",
                "batch_number": "L4",
                "manufacture_date": today.isoformat(),
                "expiry_date": (today + timedelta(days=120)).isoformat(),
            },
        ]

        mock_query = MagicMock()
        mock_query.select.return_value = mock_query
        mock_query.eq.return_value = mock_query
        mock_query.order.return_value = mock_query
        mock_query.execute.return_value = SimpleNamespace(data=mock_rows)

        with patch("app.routes.expiry.supabase") as mock_sb:
            mock_sb.table.return_value = mock_query
            resp = self.client.get("/api/v1/expiry/products")

        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["total"], 4)
        self.assertFalse(body["automation_summary"]["delivery_performed"])
        buckets = {item["product_name"]: item["bucket"] for item in body["items"]}
        self.assertEqual(buckets["Expired Juice"], "expired")
        self.assertEqual(buckets["Urgent Snack"], "within_7_days")
        self.assertEqual(buckets["Warning Biscuits"], "within_30_days")
        self.assertEqual(buckets["Fresh Oats"], "safe")


if __name__ == "__main__":
    unittest.main()
