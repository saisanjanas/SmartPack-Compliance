"""Administrator routes for user governance and audit log inspection."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth.client import supabase
from app.routes.products import get_current_user


router = APIRouter(prefix="/admin", tags=["Admin"])


def _require_admin(user: dict):
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator role is required.",
        )


class UpdateRolePayload(BaseModel):
    role: str


class UpdateStatusPayload(BaseModel):
    status: str


def _normalize_db_role(raw_role: str) -> str:
    cleaned = raw_role.strip().lower()
    if cleaned == "officer":
        return "customs_officer"
    if cleaned in {"shopkeeper", "customs_officer", "admin"}:
        return cleaned
    raise HTTPException(
        status_code=400,
        detail="Role must be shopkeeper, customs_officer, or admin.",
    )


def _format_user_row(row: dict, status: str = "active") -> dict:
    return {
        "id": str(row.get("id")),
        "full_name": row.get("full_name") or row.get("email") or "User",
        "email": row.get("email") or "",
        "role": row.get("role") or "shopkeeper",
        "status": status,
        "registered_at": row.get("created_at"),
    }


@router.get("/users")
def list_users(user=Depends(get_current_user)):
    _require_admin(user)
    try:
        res = (
            supabase.table("profiles")
            .select("id, full_name, email, role, created_at, updated_at")
            .order("created_at", desc=True)
            .execute()
        )
        users = [_format_user_row(r) for r in (res.data or [])]
        return {"total": len(users), "items": users}
    except HTTPException:
        raise
    except Exception as exc:
        print("ADMIN LIST USERS ERROR:", repr(exc))
        raise HTTPException(status_code=500, detail="Could not retrieve users.")


@router.patch("/users/{user_id}/role")
def update_user_role(
    user_id: str,
    payload: UpdateRolePayload,
    user=Depends(get_current_user),
):
    _require_admin(user)
    db_role = _normalize_db_role(payload.role)
    try:
        res = (
            supabase.table("profiles")
            .update({"role": db_role})
            .eq("id", user_id)
            .execute()
        )
        if not res.data:
            raise HTTPException(status_code=404, detail="User not found.")

        try:
            supabase.table("audit_logs").insert({
                "user_id": user["id"],
                "action": "USER_ROLE_UPDATED",
                "entity_type": "profile",
                "entity_id": user_id,
                "details": {"new_role": db_role},
            }).execute()
        except Exception:
            pass

        return _format_user_row(res.data[0])
    except HTTPException:
        raise
    except Exception as exc:
        print("ADMIN UPDATE ROLE ERROR:", repr(exc))
        raise HTTPException(status_code=500, detail="Could not update user role.")


@router.patch("/users/{user_id}/status")
def update_user_status(
    user_id: str,
    payload: UpdateStatusPayload,
    user=Depends(get_current_user),
):
    _require_admin(user)
    status = payload.status.strip().lower()
    if status not in {"active", "suspended", "pending"}:
        raise HTTPException(
            status_code=400,
            detail="Status must be active, suspended, or pending.",
        )

    try:
        prof = (
            supabase.table("profiles")
            .select("id, full_name, email, role, created_at")
            .eq("id", user_id)
            .limit(1)
            .execute()
        )
        if not prof.data:
            raise HTTPException(status_code=404, detail="User not found.")

        # Enforce account suspension through Supabase Auth admin API without inventing DB columns
        if status == "suspended":
            supabase.auth.admin.update_user_by_id(user_id, {"ban_duration": "876000h"})
        elif status == "active":
            supabase.auth.admin.update_user_by_id(user_id, {"ban_duration": "none"})

        try:
            supabase.table("audit_logs").insert({
                "user_id": user["id"],
                "action": "USER_STATUS_UPDATED",
                "entity_type": "profile",
                "entity_id": user_id,
                "details": {"status": status},
            }).execute()
        except Exception:
            pass

        return _format_user_row(prof.data[0], status=status)
    except HTTPException:
        raise
    except Exception as exc:
        print("ADMIN UPDATE STATUS ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Could not update user status via Supabase Auth.",
        )


@router.get("/audit-logs")
def list_audit_logs(user=Depends(get_current_user)):
    _require_admin(user)
    try:
        logs_res = (
            supabase.table("audit_logs")
            .select("*")
            .order("created_at", desc=True)
            .limit(200)
            .execute()
        )
        rows = logs_res.data or []

        actor_ids = list({r["user_id"] for r in rows if r.get("user_id")})
        profiles_map: dict[str, dict] = {}
        if actor_ids:
            prof_res = (
                supabase.table("profiles")
                .select("id, full_name, email, role")
                .in_("id", actor_ids)
                .execute()
            )
            profiles_map = {p["id"]: p for p in (prof_res.data or [])}

        items = []
        for row in rows:
            actor = profiles_map.get(row.get("user_id"), {})
            items.append({
                "id": str(row.get("id")),
                "activity": row.get("action") or "EVENT",
                "user_name": actor.get("full_name") or actor.get("email") or "System",
                "user_role": actor.get("role") or "admin",
                "timestamp": row.get("created_at"),
                "related_entity": row.get("entity_type") or "record",
                "entity_id": str(row.get("entity_id") or ""),
                "action_details": (
                    str(row.get("details")) if row.get("details") is not None else ""
                ),
                "source": "live_api",
            })

        return {"total": len(items), "items": items}
    except HTTPException:
        raise
    except Exception as exc:
        print("ADMIN AUDIT LOGS ERROR:", repr(exc))
        raise HTTPException(status_code=500, detail="Could not retrieve audit logs.")
