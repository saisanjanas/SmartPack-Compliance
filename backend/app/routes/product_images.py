
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    HTTPException,
    Depends,
    UploadFile,
    File,
    Form
)

from app.auth.client import supabase
from app.routes.products import get_current_user


router = APIRouter(
    prefix="/product-images",
    tags=["Product Images"]
)

BUCKET_NAME = "product-images"

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp"
}


def check_image_access(product_id: UUID, user: dict):
    """Verify that the user can access this product."""

    if user["role"] not in [
        "shopkeeper",
        "customs_officer",
        "admin"
    ]:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    query = (
        supabase.table("products")
        .select("id, created_by")
        .eq("id", str(product_id))
    )

    if user["role"] == "shopkeeper":
        query = query.eq("created_by", user["id"])

    result = query.execute()

    if not result.data:
        raise HTTPException(
            status_code=404,
            detail="Product not found or access denied"
        )


def validate_image_content(content: bytes, mime_type: str):
    """Check that the uploaded file matches its declared image type."""

    if mime_type == "image/jpeg":
        valid = content.startswith(b"\xff\xd8\xff")

    elif mime_type == "image/png":
        valid = content.startswith(
            b"\x89PNG\r\n\x1a\n"
        )

    elif mime_type == "image/webp":
        valid = (
            content.startswith(b"RIFF")
            and content[8:12] == b"WEBP"
        )

    else:
        valid = False

    if not valid:
        raise HTTPException(
            status_code=400,
            detail="Invalid image content"
        )


@router.post("/{product_id}")
async def upload_product_image(
    product_id: UUID,
    file: UploadFile = File(...),
    image_type: str = Form(...),
    source_dataset: str | None = Form(default=None),
    source_image_id: str | None = Form(default=None),
    user=Depends(get_current_user)
):
    storage_path = None

    try:
        # Validate image type
        if image_type not in ["front", "back", "other"]:
            raise HTTPException(
                status_code=400,
                detail="Image type must be front, back or other"
            )

        mime_type = file.content_type

        if mime_type not in ALLOWED_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Only JPEG, PNG and WEBP images are allowed"
            )

        # Verify product ownership/access
        check_image_access(product_id, user)

        # Read and validate image
        content = await file.read(MAX_FILE_SIZE + 1)

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty"
            )

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Image size cannot exceed 10 MB"
            )

        validate_image_content(content, mime_type)

        # Generate a safe unique storage path
        extension = ALLOWED_TYPES[mime_type]

        storage_path = (
            f"{user['id']}/{product_id}/{uuid4()}{extension}"
        )

        original_filename = (
            Path(file.filename or "uploaded_image").name
        )[:255]

        # Upload image to private Supabase Storage
        supabase.storage.from_(BUCKET_NAME).upload(
            storage_path,
            content,
            file_options={
                "content-type": mime_type,
                "upsert": "false"
            }
        )

        # Save image metadata in PostgreSQL
        image_data = {
            "product_id": str(product_id),
            "storage_path": storage_path,
            "original_filename": original_filename,
            "image_type": image_type,
            "mime_type": mime_type,
            "file_size": len(content),
            "source_dataset": source_dataset,
            "source_image_id": source_image_id,
            "uploaded_by": user["id"]
        }

        result = (
            supabase.table("product_images")
            .insert(image_data)
            .execute()
        )

        if not result.data:
            raise Exception("Image metadata was not saved")

        return {
            "message": "Product image uploaded successfully",
            "image": result.data[0]
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("IMAGE UPLOAD ERROR:", repr(exc))

        # Remove uploaded file if metadata saving failed
        if storage_path:
            try:
                supabase.storage.from_(BUCKET_NAME).remove(
                    [storage_path]
                )
            except Exception as cleanup_error:
                print(
                    "IMAGE CLEANUP ERROR:",
                    repr(cleanup_error)
                )

        raise HTTPException(
            status_code=500,
            detail="Image upload failed. Check backend terminal."
        )

    finally:
        await file.close()


@router.get("/{product_id}")
def get_product_images(
    product_id: UUID,
    user=Depends(get_current_user)
):
    try:
        # Verify product ownership/access
        check_image_access(product_id, user)

        result = (
            supabase.table("product_images")
            .select("*")
            .eq("product_id", str(product_id))
            .order("uploaded_at", desc=True)
            .execute()
        )

        return {
            "total": len(result.data),
            "images": result.data
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("GET PRODUCT IMAGES ERROR:", repr(exc))

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve product images"
        )
