
from datetime import datetime, timezone
from typing import Literal, Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from pydantic import BaseModel, Field, ConfigDict

from app.auth.client import supabase
from app.routes.products import get_current_user
from app.services.pdf_report_service import generate_inspection_pdf
from app.services.ocr_service import extract_text
from app.services.product_extraction import extract_product_information
from app.services.compliance_engine import check_compliance


router = APIRouter(prefix="/inspections", tags=["Inspections"])


# -----------------------------------------
# REQUEST SCHEMAS
# -----------------------------------------

class InspectionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: UUID
    image_id: Optional[UUID] = None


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

    # Shopkeepers can access inspections of their own products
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


# -----------------------------------------
# CREATE INSPECTION
# -----------------------------------------

@router.post("/")
def create_inspection(
    data: InspectionCreate,
    user=Depends(get_current_user)
):
    try:
        require_officer_or_admin(user)

        # Verify that the product exists
        product = (
            supabase.table("products")
            .select("id")
            .eq("id", str(data.product_id))
            .execute()
        )

        if not product.data:
            raise HTTPException(status_code=404, detail="Product not found")

        # Find the requested image, or use the latest uploaded image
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
            # Preserve the original behaviour when no image was uploaded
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
                    "status": "pending"
                })
                .execute()
            )

            if not pending_response.data:
                raise HTTPException(
                    status_code=400,
                    detail="Inspection could not be created"
                )

            return {
                "message": "Inspection created successfully",
                "inspection": pending_response.data[0]
            }

        image_record = image_response.data[0]

        # Create the inspection in processing state
        started_at = datetime.now(timezone.utc).isoformat()

        inspection_data = {
            "product_id": str(data.product_id),
            "inspected_by": user["id"],
            "status": "processing",
            "started_at": started_at
        }

        created = (
            supabase.table("inspections")
            .insert(inspection_data)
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
            # Download the selected image from private Supabase Storage
            image_bytes = supabase.storage.from_("product-images").download(
                image_record["storage_path"]
            )

            if not image_bytes:
                raise ValueError("The stored product image is empty")

            # Run YOLO field detection and PaddleOCR
            ocr_result = extract_text(image_bytes)

            # Convert OCR output into structured product information
            extracted_data = extract_product_information(ocr_result)

            # Keep the full-image OCR text for the inspection report
            text_lines = ocr_result.get("extracted_text", [])
            raw_ocr_text = "\n".join(
                str(line.get("text", "")).strip()
                for line in text_lines
                if line.get("text")
            )

            # Calculate average full-image OCR confidence
            confidence_scores = [
                float(line["confidence"])
                for line in text_lines
                if line.get("confidence") is not None
            ]

            ocr_confidence = (
                round(sum(confidence_scores) / len(confidence_scores), 4)
                if confidence_scores else 0.0
            )

            # Preserve information about the source image and OCR run
            extracted_data["ocr_metadata"] = {
                "image_id": image_record["id"],
                "original_filename": image_record.get("original_filename"),
                "image_type": image_record.get("image_type"),
                "image_width": ocr_result.get("image_width"),
                "image_height": ocr_result.get("image_height"),
                "total_text_lines": ocr_result.get("total_text_lines", 0),
                "total_detections": ocr_result.get("total_detections", 0),
                "total_crop_text_lines": ocr_result.get("total_crop_text_lines", 0)
            }

            extracted_data["review_required"] = True

            completed_at = datetime.now(timezone.utc).isoformat()

            updated = (
                supabase.table("inspections")
                .update({
                    "status": "completed",
                    "raw_ocr_text": raw_ocr_text,
                    "extracted_data": extracted_data,
                    "ocr_confidence": ocr_confidence,
                    "completed_at": completed_at
                })
                .eq("id", inspection_id)
                .execute()
            )

            if not updated.data:
                raise RuntimeError("Inspection OCR results could not be saved")

            return {
                "message": "Inspection created and OCR processing completed",
                "inspection": updated.data[0]
            }

        except Exception as exc:
            print("INSPECTION OCR ERROR:", repr(exc))

            # Do not leave an inspection stuck in processing state
            try:
                supabase.table("inspections").update({
                    "status": "failed",
                    "extracted_data": {
                        "review_required": True,
                        "error": "OCR processing failed"
                    },
                    "completed_at": datetime.now(timezone.utc).isoformat()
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
            inspections = response.data

        elif user["role"] == "shopkeeper":
            # Find this shopkeeper's product IDs
            products = (
                supabase.table("products")
                .select("id")
                .eq("created_by", user["id"])
                .execute()
            )

            product_ids = [
                item["id"] for item in products.data
            ]

            inspections = []

            # Inspections related to their products
            if product_ids:
                product_inspections = (
                    supabase.table("inspections")
                    .select("*")
                    .in_("product_id", product_ids)
                    .execute()
                )
                inspections.extend(product_inspections.data)

            # Inspections created by this user
            own_inspections = (
                supabase.table("inspections")
                .select("*")
                .eq("inspected_by", user["id"])
                .execute()
            )
            inspections.extend(own_inspections.data)

            # Remove duplicate inspection records
            inspections = list({
                item["id"]: item for item in inspections
            }.values())

            inspections.sort(
                key=lambda item: item["created_at"],
                reverse=True
            )

        else:
            raise HTTPException(
                status_code=403,
                detail="Access denied"
            )

        return {
            "total": len(inspections),
            "inspections": inspections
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
        return get_inspection_record(inspection_id, user)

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

        # Officers can update only their own inspections
        if (
            user["role"] == "customs_officer"
            and existing.get("inspected_by") != user["id"]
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
            and inspection.get("inspected_by") != user["id"]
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
        # 1. Check officer/admin permission
        require_officer_or_admin(user)

        # 2. Retrieve inspection
        inspection = get_inspection_record(
            inspection_id,
            user
        )

        if (
            user["role"] == "customs_officer"
            and inspection.get("inspected_by") != user["id"]
        ):
            raise HTTPException(
                status_code=403,
                detail="You can run compliance checks only on your own inspections"
            )

        # 3. Get product ID from inspection
        product_id = inspection.get("product_id")

        if not product_id:
            raise HTTPException(
                status_code=400,
                detail="No product is linked to this inspection"
            )

        # 4. Fetch product details from database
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

        # 5. Run compliance engine
        engine_output = check_compliance(product_data)

        # 6. Update inspection status
        update_data = {
            "status": "completed",
            "compliance_status": engine_output["compliance_status"]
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
            "compliance": engine_output,
            "inspection_update": update_response.data
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("RUN COMPLIANCE ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Could not run compliance check. Check backend terminal."
        )
