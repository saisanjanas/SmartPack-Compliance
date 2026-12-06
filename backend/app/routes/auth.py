
import httpx

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.auth.client import auth_client
from app.auth.config import SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY
from app.auth.schemas import SignupRequest, LoginRequest


router = APIRouter(prefix="/auth", tags=["Authentication"])

security = HTTPBearer()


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

        return {
            "message": "Login successful",
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "token_type": "bearer",
            "user_id": str(response.user.id),
            "email": response.user.email
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password, or email not confirmed"
        )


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
