"""In-app notification routes powered by Member 3 expiry automation & inspection events."""
from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException

from app.auth.client import supabase
from app.routes.products import get_current_user
from app.services.expiry_automation import prepare_expiry_run


router = APIRouter(prefix="/notifications", tags=["Notifications"])

# Per-user read notification IDs within the running backend process
_READ_NOTIFICATIONS: dict[str, set[str]] = {}


def _build_user_notifications(user: dict) -> list[dict]:
    items: list[dict] = []
    read_set = _READ_NOTIFICATIONS.get(user["id"], set())

    # 1. Expiry notifications from Member 3 prepare_expiry_run (30, 7, 1 day windows)
    prod_query = supabase.table("products").select("*")
    if user["role"] == "shopkeeper":
        prod_query = prod_query.eq("created_by", user["id"])
    products = (prod_query.execute().data) or []

    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    expiry_run = prepare_expiry_run(products, today=today, reminder_days=[30, 7, 1])

    for note in expiry_run.get("notifications") or []:
        nid = str(note.get("notification_key") or f"exp-{note.get('product_id')}-{note.get('reminder_day')}")
        days = note.get("days_until_expiry")
        severity = "critical" if (days is not None and days <= 7) else "warning"
        items.append({
            "id": nid,
            "title": f"Expiry Alert: {note.get('product_name', 'Product')}",
            "message": note.get("message") or "Product is approaching expiry.",
            "category": "expiry",
            "severity": severity,
            "read": nid in read_set,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "link": "/shopkeeper/expiry" if user["role"] == "shopkeeper" else "/officer/dashboard",
            "delivery_performed": False,
        })

    # 2. Recent inspection review alerts
    insp_query = (
        supabase.table("inspections")
        .select("id, status, compliance_status, created_at, product_id")
        .order("created_at", desc=True)
        .limit(10)
    )
    inspections = (insp_query.execute().data) or []
    for insp in inspections:
        comp_status = insp.get("compliance_status")
        if comp_status in {"non_compliant", "needs_review"} or insp.get("status") == "pending":
            nid = f"insp-{insp['id']}"
            sev = "critical" if comp_status == "non_compliant" else "info"
            items.append({
                "id": nid,
                "title": f"Inspection {str(insp['id'])[:8]} — {comp_status or insp.get('status')}",
                "message": "Requires inspection review or follow-up.",
                "category": "inspection",
                "severity": sev,
                "read": nid in read_set,
                "created_at": insp.get("created_at") or datetime.now(timezone.utc).isoformat(),
                "link": f"/officer/inspections/{insp['id']}" if user["role"] in {"customs_officer", "admin"} else "/shopkeeper/inspections",
                "delivery_performed": False,
            })

    return items


@router.get("")
@router.get("/")
def list_notifications(user=Depends(get_current_user)):
    try:
        items = _build_user_notifications(user)
        return {
            "total": len(items),
            "email_delivery_configured": False,
            "items": items,
        }
    except HTTPException:
        raise
    except Exception as exc:
        print("LIST NOTIFICATIONS ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Could not load notifications",
        )


@router.patch("/{notification_id}/read")
def mark_notification_read(notification_id: str, user=Depends(get_current_user)):
    _READ_NOTIFICATIONS.setdefault(user["id"], set()).add(notification_id)
    return {"message": "Notification marked as read", "id": notification_id}


@router.patch("/read-all")
def mark_all_notifications_read(user=Depends(get_current_user)):
    try:
        items = _build_user_notifications(user)
        bucket = _READ_NOTIFICATIONS.setdefault(user["id"], set())
        for item in items:
            bucket.add(item["id"])
        return {"message": "All notifications marked as read", "count": len(items)}
    except HTTPException:
        raise
    except Exception as exc:
        print("MARK ALL READ ERROR:", repr(exc))
        raise HTTPException(status_code=500, detail="Could not update notifications")
