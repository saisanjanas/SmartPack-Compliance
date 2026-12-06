
from supabase import create_client, Client

from app.auth.config import (
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY,
    SUPABASE_SECRET_KEY
)

if not SUPABASE_URL:
    raise ValueError("Supabase URL is missing")

if not SUPABASE_PUBLISHABLE_KEY:
    raise ValueError("Supabase publishable key is missing")

if not SUPABASE_SECRET_KEY:
    raise ValueError("Supabase secret key is missing")

# Used for user signup and login
auth_client: Client = create_client(
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY
)

# Used for trusted backend operations
supabase: Client = create_client(
    SUPABASE_URL,
    SUPABASE_SECRET_KEY
)
