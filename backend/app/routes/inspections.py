from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from fastapi.responses import Response
from pydantic import BaseModel, Field, ConfigDict

from app.auth.client import supabase
from app.routes.products import get_current_user
from app.routes.product_images import (
    BUCKET_NAME,
    MAX_FILE_SIZE,
    ALLOWED_TYPES,
    validate_image_content,
    _attach_signed_url,
)
from app.services.integrated_inspection_service import (
    build_unified_inspection_response,
    persist_compliance_findings,
    run_integrated_compliance,
)


router = APIRouter(prefix="/inspections", tags=["Inspections"])


# -----------------------------------------
# LAZY ML / PDF IMPORTS
# -----------------------------------------

def _get_ocr_extractor():
    try:
        from app.services.ocr_service import extract_text
        return extract_text
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                "OCR pipeline dependencies (OpenCV / PaddleOCR / Ultralytics) "
                f"are not installed in this Python environment: {exc}"
            ),
        )


def _get_product_extractor():
    from app.services.product_extraction import extract_product_information
    return extract_product_information


def _get_pdf_generator():
    try:
        from app.services.pdf_report_service import generate_inspection_pdf
        return generate_inspection_pdf
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"PDF generator dependency (reportlab) is not installed: {exc}",
        )


# -----------------------------------------
# REQUEST SCHEMAS
# -----------------------------------------

class InspectionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: UUID
    image_id: Optional[UUID] = None


class InspectionRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: UUID


class InspectionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Optional[
        Literal["pending", "processing", "completed", "failed"]
    ] = None

    compliance_status: Optional[
        Literal["compliant", "non_compliant", "needs_review"]
    ] = None

    raw_ocr_text: Optional[str] = None
    extracted_data: Optional[dict] = None
    ocr_confidence: Optional[float] = Field(default=None, ge=0, le=1)


class InspectionResultCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field_checked: str = Field(min_length=1, max_length=255)
    legal_rule_id: Optional[UUID] = None
    extracted_value: Optional[str] = None
    expected_value: Optional[str] = None

    result: Literal[
        "pass", "fail", "warning", "not_found", "needs_review"
    ]

    explanation: Optional[str] = None
    evidence: Optional[str] = None
    confidence: Optional[float] = Field(default=None, ge=0, le=1)


# -----------------------------------------
# ACCESS HELPERS
# -----------------------------------------

def require_officer_or_admin(user):
    if user["role"] not in ["customs_officer", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Only Customs Officers and Admins can perform this action"
        )


def get_inspection_record(inspection_id, user):
    response = (
        supabase.table("inspections")
        .select("*")
        .eq("id", str(inspection_id))
        .execute()
    )

    if not response.data:
        raise HTTPException(
            status_code=404,
            detail="Inspection not found"
        )

    inspection = response.data[0]

    if user["role"] in ["customs_officer", "admin"]:
        return inspection

    if user["role"] != "shopkeeper":
        raise HTTPException(status_code=403, detail="Access denied")

    # Shopkeepers can access inspections related to their own products
    if inspection.get("product_id"):
        product = (
            supabase.table("products")
            .select("id")
            .eq("id", inspection["product_id"])
            .eq("created_by", user["id"])
            .execute()
        )

        if product.data:
            return inspection

    # Also allow access to inspections created by this user
    if inspection.get("inspected_by") == user["id"]:
        return inspection

    raise HTTPException(
        status_code=403,
        detail="You cannot access this inspection"
    )


def _run_ocr_and_compliance_for_images(
    *,
    inspection_id: str,
    primary_image_record: dict,
    primary_bytes: bytes,
    secondary_bytes: Optional[bytes] = None,
    product_data: Optional[dict] = None,
) -> tuple[dict, list[dict], dict]:
    """Execute Member 2 OCR/extraction + Member 3 compliance pipeline + persistence."""
    extract_text = _get_ocr_extractor()
    extract_product_information = _get_product_extractor()

    ocr_result = extract_text(primary_bytes)
    extracted_data = extract_product_information(ocr_result)

    text_lines = list(ocr_result.get("extracted_text", []))

    if secondary_bytes:
        try:
            back_ocr = extract_text(secondary_bytes)
            text_lines.extend(back_ocr.get("extracted_text", []))
            extracted_data["back_image_ocr_lines"] = back_ocr.get("total_text_lines", 0)
        except Exception as exc:
            print("BACK IMAGE OCR NOTICE:", repr(exc))

    raw_ocr_text = "\n".join(
        str(line.get("text", "")).strip()
        for line in text_lines
        if line.get("text")
    )

    confidence_scores = [
        float(line["confidence"])
        for line in text_lines
        if line.get("confidence") is not None
    ]
    ocr_confidence = (
        round(sum(confidence_scores) / len(confidence_scores), 4)
        if confidence_scores else 0.0
    )

    extracted_data["ocr_metadata"] = {
        "image_id": primary_image_record["id"],
        "original_filename": primary_image_record.get("original_filename"),
        "image_type": primary_image_record.get("image_type"),
        "image_width": ocr_result.get("image_width"),
        "image_height": ocr_result.get("image_height"),
        "total_text_lines": len(text_lines),
        "total_detections": ocr_result.get("total_detections", 0),
        "total_crop_text_lines": ocr_result.get("total_crop_text_lines", 0),
    }
    extracted_data["review_required"] = True

    pipeline_result = run_integrated_compliance(
        raw_ocr_text=raw_ocr_text,
        ocr_extracted_data=extracted_data,
        product_data=product_data,
        include_ai_explanations=True,
    )

    compliance_status = pipeline_result.get("pipeline_status", "needs_review")
    extracted_data["compliance_report"] = pipeline_result.get("compliance_report")
    extracted_data["preliminary_assessment"] = pipeline_result.get("preliminary_assessment")

    completed_at = datetime.now(timezone.utc).isoformat()
    updated = (
        supabase.table("inspections")
        .update({
            "status": "completed",
            "compliance_status": compliance_status,
            "raw_ocr_text": raw_ocr_text,
            "extracted_data": extracted_data,
            "ocr_confidence": ocr_confidence,
            "completed_at": completed_at,
        })
        .eq("id", inspection_id)
        .execute()
    )

    if not updated.data:
        raise RuntimeError("Inspection OCR results could not be saved")

    persisted_results = persist_compliance_findings(
        supabase,
        inspection_id,
        pipeline_result,
    )
    return updated.data[0], persisted_results, pipeline_result


# -----------------------------------------
# CREATE INSPECTION (JSON: product_id + optional image_id)
# -----------------------------------------

@router.post("/")
def create_inspection(
    data: InspectionCreate,
    user=Depends(get_current_user)
):
    try:
        require_officer_or_admin(user)

        product_resp = (
            supabase.table("products")
            .select("*")
            .eq("id", str(data.product_id))
            .execute()
        )

        if not product_resp.data:
            raise HTTPException(status_code=404, detail="Product not found")

        product_data = product_resp.data[0]

        image_query = (
            supabase.table("product_images")
            .select("*")
            .eq("product_id", str(data.product_id))
        )

        if data.image_id:
            image_query = image_query.eq("id", str(data.image_id))

        image_response = (
            image_query
            .order("uploaded_at", desc=True)
            .limit(1)
            .execute()
        )

        if not image_response.data:
            if data.image_id:
                raise HTTPException(
                    status_code=404,
                    detail="The specified image was not found for this product"
                )

            pending_response = (
                supabase.table("inspections")
                .insert({
                    "product_id": str(data.product_id),
                    "inspected_by": user["id"],
                    "status": "pending",
                    "compliance_status": "needs_review",
                })
                .execute()
            )

            if not pending_response.data:
                raise HTTPException(
                    status_code=400,
                    detail="Inspection could not be created"
                )

            unified = build_unified_inspection_response(
                pending_response.data[0],
                product=product_data,
                results=[],
            )
            return {
                "message": "Inspection created successfully",
                "inspection": unified,
            }

        image_record = image_response.data[0]
        started_at = datetime.now(timezone.utc).isoformat()

        created = (
            supabase.table("inspections")
            .insert({
                "product_id": str(data.product_id),
                "inspected_by": user["id"],
                "status": "processing",
                "started_at": started_at,
            })
            .execute()
        )

        if not created.data:
            raise HTTPException(
                status_code=400,
                detail="Inspection could not be created"
            )

        inspection = created.data[0]
        inspection_id = inspection["id"]

        try:
            image_bytes = supabase.storage.from_(BUCKET_NAME).download(
                image_record["storage_path"]
            )
            if not image_bytes:
                raise ValueError("The stored product image is empty")

            updated_row, persisted_results, pipeline_result = _run_ocr_and_compliance_for_images(
                inspection_id=inspection_id,
                primary_image_record=image_record,
                primary_bytes=image_bytes,
                product_data=product_data,
            )

            unified = build_unified_inspection_response(
                updated_row,
                product=product_data,
                results=persisted_results,
                pipeline_result=pipeline_result,
            )
            return {
                "message": "Inspection created, OCR and compliance evaluation completed",
                "inspection": unified,
            }

        except HTTPException:
            try:
                supabase.table("inspections").update({
                    "status": "failed",
                    "extracted_data": {
                        "review_required": True,
                        "error": "OCR service unavailable",
                    },
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                }).eq("id", inspection_id).execute()
            except Exception:
                pass
            raise

        except Exception as exc:
            print("INSPECTION OCR ERROR:", repr(exc))
            try:
                supabase.table("inspections").update({
                    "status": "failed",
                    "extracted_data": {
                        "review_required": True,
                        "error": "OCR processing failed",
                    },
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                }).eq("id", inspection_id).execute()
            except Exception as update_exc:
                print("FAILED TO UPDATE INSPECTION STATUS:", repr(update_exc))

            raise HTTPException(
                status_code=500,
                detail="Inspection OCR processing failed. Check the backend terminal."
            )

    except HTTPException:
        raise

    except Exception as exc:
        print("CREATE INSPECTION ERROR:", repr(exc))
        raise HTTPException(
            status_code=400,
            detail="Could not create inspection. Check backend terminal."
        )


# -----------------------------------------
# ANALYZE UPLOADED LABEL IMAGES (Multipart E2E Inspection)
# -----------------------------------------

@router.post("/analyze")
async def analyze_product_label(
    front_image: UploadFile = File(...),
    back_image: Optional[UploadFile] = File(default=None),
    product_id: Optional[UUID] = Form(default=None),
    product_name: Optional[str] = Form(default=None),
    user=Depends(get_current_user),
):
    """Upload label image(s) directly, link or create product, run OCR + Member 3 compliance."""
    require_officer_or_admin(user)
    uploaded_paths: list[str] = []

    try:
        # Validate primary image
        front_mime = front_image.content_type or ""
        if front_mime not in ALLOWED_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Only JPEG, PNG and WEBP images are allowed for front_image",
            )
        front_bytes = await front_image.read(MAX_FILE_SIZE + 1)
        if not front_bytes:
            raise HTTPException(status_code=400, detail="Uploaded front_image is empty")
        if len(front_bytes) > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail="Image size cannot exceed 10 MB")
        validate_image_content(front_bytes, front_mime)

        # Validate optional back image
        back_bytes: Optional[bytes] = None
        back_mime: Optional[str] = None
        if back_image is not None and back_image.filename:
            back_mime = back_image.content_type or ""
            if back_mime not in ALLOWED_TYPES:
                raise HTTPException(
                    status_code=400,
                    detail="Only JPEG, PNG and WEBP images are allowed for back_image",
                )
            back_bytes = await back_image.read(MAX_FILE_SIZE + 1)
            if back_bytes:
                if len(back_bytes) > MAX_FILE_SIZE:
                    raise HTTPException(status_code=413, detail="Back image size cannot exceed 10 MB")
                validate_image_content(back_bytes, back_mime)
            else:
                back_bytes = None

        # Resolve or create product record (never fabricate compliance fields)
        if product_id:
            prod_resp = (
                supabase.table("products")
                .select("*")
                .eq("id", str(product_id))
                .execute()
            )
            if not prod_resp.data:
                raise HTTPException(status_code=404, detail="Product not found")
            product_data = prod_resp.data[0]
        else:
            fallback_name = (
                (product_name or "").strip()
                or Path(front_image.filename or "Submitted Package").stem[:120]
            )
            created_prod = (
                supabase.table("products")
                .insert({
                    "product_name": fallback_name,
                    "created_by": user["id"],
                })
                .execute()
            )
            if not created_prod.data:
                raise HTTPException(status_code=400, detail="Could not create product record for inspection")
            product_data = created_prod.data[0]

        resolved_product_id = product_data["id"]

        # Upload front image to private storage
        front_ext = ALLOWED_TYPES[front_mime]
        front_path = f"{user['id']}/{resolved_product_id}/{uuid4()}{front_ext}"
        supabase.storage.from_(BUCKET_NAME).upload(
            front_path,
            front_bytes,
            file_options={"content-type": front_mime, "upsert": "false"},
        )
        uploaded_paths.append(front_path)

        front_meta_res = (
            supabase.table("product_images")
            .insert({
                "product_id": resolved_product_id,
                "storage_path": front_path,
                "original_filename": Path(front_image.filename or "front.jpg").name[:255],
                "image_type": "front",
                "mime_type": front_mime,
                "file_size": len(front_bytes),
                "uploaded_by": user["id"],
            })
            .execute()
        )
        if not front_meta_res.data:
            raise RuntimeError("Could not persist front image metadata")
        front_image_record = front_meta_res.data[0]

        if back_bytes and back_mime:
            back_ext = ALLOWED_TYPES[back_mime]
            back_path = f"{user['id']}/{resolved_product_id}/{uuid4()}{back_ext}"
            supabase.storage.from_(BUCKET_NAME).upload(
                back_path,
                back_bytes,
                file_options={"content-type": back_mime, "upsert": "false"},
            )
            uploaded_paths.append(back_path)
            supabase.table("product_images").insert({
                "product_id": resolved_product_id,
                "storage_path": back_path,
                "original_filename": Path(back_image.filename or "back.jpg").name[:255],
                "image_type": "back",
                "mime_type": back_mime,
                "file_size": len(back_bytes),
                "uploaded_by": user["id"],
            }).execute()

        # Create processing inspection
        started_at = datetime.now(timezone.utc).isoformat()
        created_insp = (
            supabase.table("inspections")
            .insert({
                "product_id": resolved_product_id,
                "inspected_by": user["id"],
                "status": "processing",
                "started_at": started_at,
            })
            .execute()
        )
        if not created_insp.data:
            raise RuntimeError("Could not create inspection record")
        inspection_id = created_insp.data[0]["id"]

        try:
            updated_row, persisted_results, pipeline_result = _run_ocr_and_compliance_for_images(
                inspection_id=inspection_id,
                primary_image_record=front_image_record,
                primary_bytes=front_bytes,
                secondary_bytes=back_bytes,
                product_data=product_data,
            )
        except Exception:
            try:
                supabase.table("inspections").update({
                    "status": "failed",
                    "extracted_data": {
                        "review_required": True,
                        "error": "OCR processing failed",
                    },
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                }).eq("id", inspection_id).execute()
            except Exception:
                pass
            raise

        # Best-effort private signed URLs for UI preview
        signed_front = _attach_signed_url(front_image_record).get("signed_url")
        unified = build_unified_inspection_response(
            updated_row,
            product=product_data,
            results=persisted_results,
            pipeline_result=pipeline_result,
        )
        if signed_front:
            unified["front_image_url"] = signed_front
        return unified

    except HTTPException:
        raise
    except Exception as exc:
        print("ANALYZE INSPECTION ERROR:", repr(exc))
        if uploaded_paths:
            try:
                supabase.storage.from_(BUCKET_NAME).remove(uploaded_paths)
            except Exception:
                pass
        raise HTTPException(
            status_code=500,
            detail="Inspection analysis failed. Check backend terminal.",
        )
    finally:
        await front_image.close()
        if back_image is not None:
            await back_image.close()


# -----------------------------------------
# SHOPKEEPER INSPECTION REQUEST
# -----------------------------------------

@router.post("/request")
def request_inspection(
    data: InspectionRequestCreate,
    user=Depends(get_current_user),
):
    """Allow shopkeepers (or officers/admins) to queue a product for Customs inspection."""
    try:
        if user["role"] not in ["shopkeeper", "customs_officer", "admin"]:
            raise HTTPException(status_code=403, detail="Access denied")

        query = (
            supabase.table("products")
            .select("*")
            .eq("id", str(data.product_id))
        )
        if user["role"] == "shopkeeper":
            query = query.eq("created_by", user["id"])

        prod_res = query.execute()
        if not prod_res.data:
            raise HTTPException(status_code=404, detail="Product not found or access denied")

        product_data = prod_res.data[0]
        created = (
            supabase.table("inspections")
            .insert({
                "product_id": str(data.product_id),
                "inspected_by": None,
                "status": "pending",
                "compliance_status": "needs_review",
                "extracted_data": {
                    "requested_by": user["id"],
                    "review_required": True,
                },
            })
            .execute()
        )

        if not created.data:
            raise HTTPException(status_code=400, detail="Could not create inspection request")

        try:
            supabase.table("audit_logs").insert({
                "user_id": user["id"],
                "action": "INSPECTION_REQUESTED",
                "entity_type": "inspection",
                "entity_id": created.data[0]["id"],
                "details": {"product_id": str(data.product_id)},
            }).execute()
        except Exception:
            pass

        return build_unified_inspection_response(
            created.data[0],
            product=product_data,
            results=[],
        )

    except HTTPException:
        raise
    except Exception as exc:
        print("REQUEST INSPECTION ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Could not submit inspection request",
        )


# -----------------------------------------
# GET ALL INSPECTIONS
# -----------------------------------------

@router.get("/")
def get_inspections(user=Depends(get_current_user)):
    try:
        if user["role"] in ["customs_officer", "admin"]:
            response = (
                supabase.table("inspections")
                .select("*")
                .order("created_at", desc=True)
                .execute()
            )
            inspections = response.data or []

        elif user["role"] == "shopkeeper":
            products = (
                supabase.table("products")
                .select("id")
                .eq("created_by", user["id"])
                .execute()
            )
            product_ids = [item["id"] for item in (products.data or [])]

            inspections = []
            if product_ids:
                product_inspections = (
                    supabase.table("inspections")
                    .select("*")
                    .in_("product_id", product_ids)
                    .execute()
                )
                inspections.extend(product_inspections.data or [])

            own_inspections = (
                supabase.table("inspections")
                .select("*")
                .eq("inspected_by", user["id"])
                .execute()
            )
            inspections.extend(own_inspections.data or [])

            inspections = list({
                item["id"]: item for item in inspections
            }.values())
            inspections.sort(
                key=lambda item: item["created_at"],
                reverse=True,
            )
        else:
            raise HTTPException(status_code=403, detail="Access denied")

        # Enrich with linked products & inspection_results in two batched queries
        product_map: dict[str, dict] = {}
        results_map: dict[str, list[dict]] = {}
        pids = list({row["product_id"] for row in inspections if row.get("product_id")})
        iids = [row["id"] for row in inspections if row.get("id")]

        if pids:
            try:
                prods = supabase.table("products").select("*").in_("id", pids).execute()
                product_map = {p["id"]: p for p in (prods.data or [])}
            except Exception:
                pass
        if iids:
            try:
                res_rows = (
                    supabase.table("inspection_results")
                    .select("*")
                    .in_("inspection_id", iids)
                    .order("created_at", desc=False)
                    .execute()
                )
                for r in (res_rows.data or []):
                    results_map.setdefault(r["inspection_id"], []).append(r)
            except Exception:
                pass

        enriched = [
            build_unified_inspection_response(
                row,
                product=product_map.get(row.get("product_id")),
                results=results_map.get(row.get("id"), []),
            )
            for row in inspections
        ]

        return {
            "total": len(enriched),
            "inspections": enriched,
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("GET INSPECTIONS ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve inspections"
        )


# -----------------------------------------
# GET INSPECTION BY ID
# -----------------------------------------

@router.get("/{inspection_id}")
def get_inspection(
    inspection_id: UUID,
    user=Depends(get_current_user)
):
    try:
        inspection = get_inspection_record(inspection_id, user)

        product = None
        if inspection.get("product_id"):
            prod_res = (
                supabase.table("products")
                .select("*")
                .eq("id", inspection["product_id"])
                .limit(1)
                .execute()
            )
            if prod_res.data:
                product = prod_res.data[0]

        results_res = (
            supabase.table("inspection_results")
            .select("*")
            .eq("inspection_id", str(inspection_id))
            .order("created_at", desc=False)
            .execute()
        )

        unified = build_unified_inspection_response(
            inspection,
            product=product,
            results=results_res.data or [],
        )

        if inspection.get("product_id"):
            try:
                imgs = (
                    supabase.table("product_images")
                    .select("*")
                    .eq("product_id", inspection["product_id"])
                    .order("uploaded_at", desc=True)
                    .execute()
                )
                for img in (imgs.data or []):
                    signed = _attach_signed_url(img).get("signed_url")
                    if img.get("image_type") == "front" and "front_image_url" not in unified and signed:
                        unified["front_image_url"] = signed
                    elif img.get("image_type") == "back" and "back_image_url" not in unified and signed:
                        unified["back_image_url"] = signed
            except Exception:
                pass

        return unified

    except HTTPException:
        raise

    except Exception as exc:
        print("GET INSPECTION ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve inspection"
        )


# -----------------------------------------
# UPDATE INSPECTION
# -----------------------------------------

@router.patch("/{inspection_id}")
def update_inspection(
    inspection_id: UUID,
    data: InspectionUpdate,
    user=Depends(get_current_user)
):
    try:
        require_officer_or_admin(user)

        existing = get_inspection_record(inspection_id, user)

        if (
            user["role"] == "customs_officer"
            and existing.get("inspected_by") not in (None, user["id"])
        ):
            raise HTTPException(
                status_code=403,
                detail="You can update only your own inspections"
            )

        update_data = data.model_dump(exclude_unset=True)

        if not update_data:
            raise HTTPException(
                status_code=400,
                detail="No fields provided for update"
            )

        if (
            "status" in update_data
            and update_data["status"] is None
        ):
            raise HTTPException(
                status_code=400,
                detail="Status cannot be null"
            )

        if update_data.get("status") in ["completed", "failed"]:
            update_data["completed_at"] = datetime.now(
                timezone.utc
            ).isoformat()

        if update_data.get("status") == "processing":
            update_data["started_at"] = datetime.now(
                timezone.utc
            ).isoformat()

        response = (
            supabase.table("inspections")
            .update(update_data)
            .eq("id", str(inspection_id))
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=400,
                detail="Inspection could not be updated"
            )

        return {
            "message": "Inspection updated successfully",
            "inspection": response.data[0]
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("UPDATE INSPECTION ERROR:", repr(exc))
        raise HTTPException(
            status_code=400,
            detail="Could not update inspection. Check backend terminal."
        )


# -----------------------------------------
# ADD INSPECTION RESULT
# -----------------------------------------

@router.post("/{inspection_id}/results")
def add_inspection_result(
    inspection_id: UUID,
    data: InspectionResultCreate,
    user=Depends(get_current_user)
):
    try:
        require_officer_or_admin(user)

        inspection = get_inspection_record(
            inspection_id,
            user
        )

        if (
            user["role"] == "customs_officer"
            and inspection.get("inspected_by") not in (None, user["id"])
        ):
            raise HTTPException(
                status_code=403,
                detail="You can add results only to your own inspections"
            )

        result_data = data.model_dump(mode="json")
        result_data["inspection_id"] = str(inspection_id)

        response = (
            supabase.table("inspection_results")
            .insert(result_data)
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=400,
                detail="Inspection result could not be saved"
            )

        return {
            "message": "Inspection result added successfully",
            "result": response.data[0]
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("ADD INSPECTION RESULT ERROR:", repr(exc))
        raise HTTPException(
            status_code=400,
            detail="Could not add inspection result. Check backend terminal."
        )


# -----------------------------------------
# GET INSPECTION RESULTS
# -----------------------------------------

@router.get("/{inspection_id}/results")
def get_inspection_results(
    inspection_id: UUID,
    user=Depends(get_current_user)
):
    try:
        get_inspection_record(inspection_id, user)

        response = (
            supabase.table("inspection_results")
            .select("*")
            .eq("inspection_id", str(inspection_id))
            .order("created_at", desc=False)
            .execute()
        )

        return {
            "total": len(response.data),
            "results": response.data
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("GET INSPECTION RESULTS ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve inspection results"
        )


# -----------------------------------------
# DOWNLOAD INSPECTION PDF REPORT
# -----------------------------------------

@router.get("/{inspection_id}/report")
def download_inspection_report(
    inspection_id: UUID,
    user=Depends(get_current_user)
):
    try:
        inspection = get_inspection_record(inspection_id, user)

        product_response = (
            supabase.table("products")
            .select("*")
            .eq("id", inspection["product_id"])
            .execute()
        )

        if not product_response.data:
            raise HTTPException(
                status_code=404,
                detail="Product associated with this inspection was not found"
            )

        product = product_response.data[0]

        results_response = (
            supabase.table("inspection_results")
            .select("*")
            .eq("inspection_id", str(inspection_id))
            .order("created_at", desc=False)
            .execute()
        )

        generate_inspection_pdf = _get_pdf_generator()
        pdf_bytes = generate_inspection_pdf(
            inspection,
            product,
            results_response.data or []
        )

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f'attachment; filename="inspection-{inspection_id}.pdf"'
            }
        )

    except HTTPException:
        raise

    except Exception as exc:
        print("PDF REPORT GENERATION ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Could not generate inspection PDF report"
        )


# -----------------------------------------
# RUN AI COMPLIANCE CHECK
# -----------------------------------------

@router.post("/{inspection_id}/run-compliance")
def run_compliance_check(
    inspection_id: UUID,
    user=Depends(get_current_user)
):
    try:
        require_officer_or_admin(user)

        inspection = get_inspection_record(
            inspection_id,
            user
        )

        if (
            user["role"] == "customs_officer"
            and inspection.get("inspected_by") not in (None, user["id"])
        ):
            raise HTTPException(
                status_code=403,
                detail="You can run compliance checks only on your own inspections"
            )

        product_id = inspection.get("product_id")
        if not product_id:
            raise HTTPException(
                status_code=400,
                detail="No product is linked to this inspection"
            )

        product_response = (
            supabase.table("products")
            .select("*")
            .eq("id", str(product_id))
            .execute()
        )

        if not product_response.data:
            raise HTTPException(
                status_code=404,
                detail="Linked product was not found"
            )

        product_data = product_response.data[0]

        pipeline_result = run_integrated_compliance(
            raw_ocr_text=inspection.get("raw_ocr_text"),
            ocr_extracted_data=inspection.get("extracted_data"),
            product_data=product_data,
            include_ai_explanations=True,
        )

        compliance_status = pipeline_result.get("pipeline_status", "needs_review")
        persisted_results = persist_compliance_findings(
            supabase,
            str(inspection_id),
            pipeline_result,
        )

        extracted_data = dict(inspection.get("extracted_data") or {})
        extracted_data["compliance_report"] = pipeline_result.get("compliance_report")
        extracted_data["preliminary_assessment"] = pipeline_result.get("preliminary_assessment")

        update_data = {
            "status": "completed",
            "compliance_status": compliance_status,
            "extracted_data": extracted_data,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }

        update_response = (
            supabase.table("inspections")
            .update(update_data)
            .eq("id", str(inspection_id))
            .execute()
        )

        return {
            "message": "Compliance check completed",
            "inspection_id": str(inspection_id),
            "compliance": pipeline_result.get("compliance_report"),
            "pipeline_status": compliance_status,
            "results": persisted_results,
            "inspection_update": update_response.data,
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("RUN COMPLIANCE ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Could not run compliance check. Check backend terminal."
        )
