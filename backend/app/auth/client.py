from fastapi import HTTPException
from supabase import create_client, Client

from app.auth.config import (
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY,
    SUPABASE_SECRET_KEY,
)


class _UnconfiguredSupabaseProxy:
    """Lazy error proxy so the FastAPI app can boot and expose /health & /docs
    even before Supabase credentials are populated in backend/.env."""

    def __init__(self, reason: str):
        self._reason = reason

    def _fail(self):
        raise HTTPException(status_code=503, detail=self._reason)

    @property
    def auth(self):
        self._fail()

    @property
    def storage(self):
        self._fail()

    def table(self, *_args, **_kwargs):
        self._fail()

    def rpc(self, *_args, **_kwargs):
        self._fail()


def is_supabase_configured() -> bool:
    return bool(SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY and SUPABASE_SECRET_KEY)


if is_supabase_configured():
    # Used for user signup and login
    auth_client: Client = create_client(
        SUPABASE_URL,
        SUPABASE_PUBLISHABLE_KEY,
    )

    # Used for trusted backend operations
    supabase: Client = create_client(
        SUPABASE_URL,
        SUPABASE_SECRET_KEY,
    )
else:
    _missing = [
        name
        for name, val in (
            ("SUPABASE_URL", SUPABASE_URL),
            ("SUPABASE_PUBLISHABLE_KEY", SUPABASE_PUBLISHABLE_KEY),
            ("SUPABASE_SECRET_KEY", SUPABASE_SECRET_KEY),
        )
        if not val
    ]
    _msg = (
        "Supabase is not configured. Set "
        + ", ".join(_missing)
        + " in backend/.env."
    )
    auth_client = _UnconfiguredSupabaseProxy(_msg)  # type: ignore[assignment]
    supabase = _UnconfiguredSupabaseProxy(_msg)  # type: ignore[assignment]
