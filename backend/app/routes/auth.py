import httpx

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.auth.client import auth_client, supabase
from app.auth.config import SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY
from app.auth.schemas import (
    SignupRequest,
    RegisterRequest,
    LoginRequest,
    ForgotPasswordRequest,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])

security = HTTPBearer()


def _build_user_profile(user_id: str, fallback_email: str | None = None) -> dict:
    """Fetch the user's profile row from public.profiles without exposing secrets."""
    profile_res = (
        supabase.table("profiles")
        .select("id, full_name, email, role, created_at, updated_at")
        .eq("id", user_id)
        .limit(1)
        .execute()
    )
    if not profile_res.data:
        raise HTTPException(
            status_code=403,
            detail="User profile not found",
        )
    row = profile_res.data[0]
    return {
        "id": str(row.get("id") or user_id),
        "full_name": row.get("full_name") or (fallback_email or "SmartPack User"),
        "email": row.get("email") or fallback_email or "",
        "role": row.get("role") or "shopkeeper",
        "status": "active",
        "registered_at": row.get("created_at"),
    }


@router.post("/signup")
def signup(data: SignupRequest):
    try:
        response = auth_client.auth.sign_up({
            "email": data.email,
            "password": data.password,
            "options": {
                "data": {"full_name": data.full_name}
            }
        })

        if not response.user:
            raise HTTPException(
                status_code=400,
                detail="Signup failed"
            )

        return {
            "message": "Registration successful",
            "user_id": str(response.user.id),
            "email": response.user.email,
            "email_confirmation_required": response.session is None
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Registration failed"
        )


@router.post("/register")
def register(data: RegisterRequest):
    requested_role = (data.role or "shopkeeper").strip().lower()
    if requested_role == "admin":
        raise HTTPException(
            status_code=403,
            detail="Self-assignment of Administrator role is not permitted."
        )

    try:
        metadata: dict = {"full_name": data.full_name}
        if data.store_name:
            metadata["store_name"] = data.store_name
        if data.department:
            metadata["department"] = data.department
        if requested_role in ("officer", "customs_officer"):
            metadata["requested_role"] = "customs_officer"

        response = auth_client.auth.sign_up({
            "email": data.email,
            "password": data.password,
            "options": {"data": metadata},
        })

        if not response.user:
            raise HTTPException(status_code=400, detail="Registration failed")

        note = "Registration successful."
        if requested_role in ("officer", "customs_officer"):
            note = (
                "Account created with default shopkeeper access; "
                "Customs Officer role elevation requires administrator approval."
            )
        if response.session is None:
            note += " Please confirm your email address before signing in."

        return {
            "message": note,
            "user_id": str(response.user.id),
            "email": response.user.email,
            "email_confirmation_required": response.session is None,
        }
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Registration failed"
        )


@router.post("/login")
def login(data: LoginRequest):
    try:
        response = auth_client.auth.sign_in_with_password({
            "email": data.email,
            "password": data.password
        })

        if not response.user or not response.session:
            raise HTTPException(
                status_code=401,
                detail="Login failed"
            )

        user_id = str(response.user.id)
        profile = _build_user_profile(user_id, response.user.email)

        return {
            "message": "Login successful",
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "token_type": "bearer",
            "user_id": user_id,
            "email": response.user.email,
            "user": profile,
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password, or email not confirmed"
        )


@router.get("/me")
def get_me(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        response = auth_client.auth.get_user(token)
        if not response.user:
            raise HTTPException(status_code=401, detail="Invalid token")
        return _build_user_profile(str(response.user.id), response.user.email)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token"
        )


@router.post("/forgot-password")
def forgot_password(data: ForgotPasswordRequest):
    try:
        auth_client.auth.reset_password_for_email(data.email)
    except HTTPException:
        raise
    except Exception as exc:
        print("FORGOT PASSWORD NOTICE:", repr(exc))
    return {
        "message": (
            "If an account exists for that email, password reset instructions "
            "have been sent."
        )
    }


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    try:
        token = credentials.credentials

        response = httpx.post(
            f"{SUPABASE_URL}/auth/v1/logout",
            headers={
                "apikey": SUPABASE_PUBLISHABLE_KEY,
                "Authorization": f"Bearer {token}"
            },
            timeout=10.0
        )

        if response.status_code != 204:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired session"
            )

        return {
            "message": "Logout successful"
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Logout failed"
        )
