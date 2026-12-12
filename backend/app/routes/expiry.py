"""Expiry monitoring routes integrating Member 2 DB products and Member 3 expiry logic."""
from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException

from app.auth.client import supabase
from app.routes.products import get_current_user
from app.services.expiry_checker import check_expiry
from app.services.expiry_automation import prepare_expiry_run


router = APIRouter(prefix="/expiry", tags=["Expiry Monitoring"])


def _expiry_bucket(days_remaining: int | None) -> str:
    if days_remaining is None:
        return "within_30_days"
    if days_remaining < 0:
        return "expired"
    if days_remaining <= 7:
        return "within_7_days"
    if days_remaining <= 30:
        return "within_30_days"
    return "safe"


@router.get("/products")
def get_expiry_inventory(user=Depends(get_current_user)):
    """Return expiry status for accessible products using Member 3 expiry evaluation."""
    try:
        if user["role"] not in {"shopkeeper", "customs_officer", "admin"}:
            raise HTTPException(status_code=403, detail="Access denied")

        query = supabase.table("products").select("*")
        if user["role"] == "shopkeeper":
            query = query.eq("created_by", user["id"])

        response = query.order("expiry_date", desc=False).execute()
        rows = response.data or []

        today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
        automation_run = prepare_expiry_run(rows, today=today, reminder_days=[30, 7, 1])

        items = []
        for product in rows:
            raw_expiry = product.get("expiry_date")
            expiry_str = str(raw_expiry)[:10] if raw_expiry else None
            check = check_expiry(expiry_str) if expiry_str else {"status": "needs_review"}
            days_remaining = check.get("days_remaining")

            if isinstance(days_remaining, int):
                bucket = _expiry_bucket(days_remaining)
            else:
                days_remaining = 9999
                bucket = "safe"

            items.append({
                "product_id": product["id"],
                "product_name": product.get("product_name") or "Unnamed Product",
                "brand": product.get("brand") or "",
                "category": product.get("category") or "Packaged Food",
                "batch_number": product.get("batch_number") or "",
                "quantity": 1,
                "manufacturing_date": str(product.get("manufacture_date") or ""),
                "expiry_date": expiry_str or "",
                "days_remaining": days_remaining,
                "bucket": bucket,
                "expiry_check_status": check.get("status"),
                "image_url": "",
                "compliance_status": "review_required",
            })

        return {
            "total": len(items),
            "as_of": today.isoformat(),
            "reminder_windows": [30, 7, 1],
            "automation_summary": {
                "status": automation_run.get("status"),
                "pending_reminders": len(automation_run.get("notifications") or []),
                "delivery_performed": False,
                "persistence_performed": False,
            },
            "items": items,
        }
    except HTTPException:
        raise
    except Exception as exc:
        print("EXPIRY INVENTORY ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve expiry inventory",
        )
