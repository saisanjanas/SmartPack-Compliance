
from uuid import UUID
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.auth.client import auth_client, supabase
from app.product_schemas import ProductCreate, ProductUpdate


router = APIRouter(prefix="/products", tags=["Products"])

security = HTTPBearer()


# -----------------------------------------
# VERIFY USER AND GET ROLE
# -----------------------------------------

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    try:
        token = credentials.credentials

        # Verify access token with Supabase Auth
        response = auth_client.auth.get_user(token)

        if not response.user:
            raise HTTPException(
                status_code=401,
                detail="Invalid token"
            )

        user_id = str(response.user.id)

        # Get user's role
        profile = (
            supabase.table("profiles")
            .select("role")
            .eq("id", user_id)
            .execute()
        )

        if not profile.data:
            raise HTTPException(
                status_code=403,
                detail="User profile not found"
            )

        return {
            "id": user_id,
            "role": profile.data[0]["role"]
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token"
        )


# -----------------------------------------
# CREATE PRODUCT
# -----------------------------------------

@router.post("/")
def create_product(
    data: ProductCreate,
    user=Depends(get_current_user)
):
    try:
        if user["role"] not in [
            "shopkeeper",
            "customs_officer",
            "admin"
        ]:
            raise HTTPException(
                status_code=403,
                detail="Access denied"
            )

        product_data = data.model_dump(mode="json")
        product_data["created_by"] = user["id"]

        result = (
            supabase.table("products")
            .insert(product_data)
            .execute()
        )

        if not result.data:
            raise HTTPException(
                status_code=400,
                detail="Product could not be saved"
            )

        return {
            "message": "Product created successfully",
            "product": result.data[0]
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("PRODUCT CREATION ERROR:", repr(exc))

        raise HTTPException(
            status_code=400,
            detail="Could not create product. Check backend terminal."
        )


# -----------------------------------------
# GET ALL PRODUCTS
# -----------------------------------------

@router.get("/")
def get_products(
    user=Depends(get_current_user)
):
    try:
        query = supabase.table("products").select("*")

        # Shopkeepers can see only their own products
        if user["role"] == "shopkeeper":
            query = query.eq("created_by", user["id"])

        elif user["role"] not in [
            "customs_officer",
            "admin"
        ]:
            raise HTTPException(
                status_code=403,
                detail="Access denied"
            )

        result = query.order(
            "created_at",
            desc=True
        ).execute()

        return {
            "total": len(result.data),
            "products": result.data
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("GET PRODUCTS ERROR:", repr(exc))

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve products"
        )


# -----------------------------------------
# GET PRODUCTS NEARING EXPIRY
# -----------------------------------------

@router.get("/expiry-alerts")
def get_expiry_alerts(
    days: int = Query(default=30, ge=1, le=365),
    user=Depends(get_current_user)
):
    try:
        if user["role"] not in [
            "shopkeeper",
            "customs_officer",
            "admin"
        ]:
            raise HTTPException(
                status_code=403,
                detail="Access denied"
            )

        today = datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).date()

        cutoff_date = today + timedelta(days=days)

        query = (
            supabase.table("products")
            .select("*")
            .gte("expiry_date", today.isoformat())
            .lte("expiry_date", cutoff_date.isoformat())
        )

        if user["role"] == "shopkeeper":
            query = query.eq("created_by", user["id"])

        result = query.order(
            "expiry_date",
            desc=False
        ).execute()

        products = []

        for product in result.data or []:
            expiry_date = datetime.strptime(
                str(product["expiry_date"])[:10],
                "%Y-%m-%d"
            ).date()

            product["days_remaining"] = (
                expiry_date - today
            ).days

            products.append(product)

        return {
            "total": len(products),
            "days_ahead": days,
            "as_of": today.isoformat(),
            "products": products
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("EXPIRY ALERTS ERROR:", repr(exc))

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve expiry alerts"
        )


# -----------------------------------------
# GET PRODUCT BY ID
# -----------------------------------------

@router.get("/{product_id}")
def get_product(
    product_id: UUID,
    user=Depends(get_current_user)
):
    try:
        query = (
            supabase.table("products")
            .select("*")
            .eq("id", str(product_id))
        )

        # Shopkeepers can access only their own products
        if user["role"] == "shopkeeper":
            query = query.eq("created_by", user["id"])

        elif user["role"] not in [
            "customs_officer",
            "admin"
        ]:
            raise HTTPException(
                status_code=403,
                detail="Access denied"
            )

        result = query.execute()

        if not result.data:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        return result.data[0]

    except HTTPException:
        raise

    except Exception as exc:
        print("GET PRODUCT ERROR:", repr(exc))

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve product"
        )


# -----------------------------------------
# UPDATE PRODUCT
# -----------------------------------------

@router.patch("/{product_id}")
def update_product(
    product_id: UUID,
    data: ProductUpdate,
    user=Depends(get_current_user)
):
    try:
        if user["role"] not in [
            "shopkeeper",
            "customs_officer",
            "admin"
        ]:
            raise HTTPException(
                status_code=403,
                detail="Access denied"
            )

        # Find product and verify ownership
        query = (
            supabase.table("products")
            .select("id, created_by")
            .eq("id", str(product_id))
        )

        if user["role"] == "shopkeeper":
            query = query.eq("created_by", user["id"])

        existing = query.execute()

        if not existing.data:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        update_data = data.model_dump(
            mode="json",
            exclude_unset=True
        )

        if not update_data:
            raise HTTPException(
                status_code=400,
                detail="No fields provided for update"
            )

        result = (
            supabase.table("products")
            .update(update_data)
            .eq("id", str(product_id))
            .execute()
        )

        if not result.data:
            raise HTTPException(
                status_code=404,
                detail="Product not found or update failed"
            )

        return {
            "message": "Product updated successfully",
            "product": result.data[0]
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("UPDATE PRODUCT ERROR:", repr(exc))

        raise HTTPException(
            status_code=400,
            detail="Could not update product. Check backend terminal."
        )
