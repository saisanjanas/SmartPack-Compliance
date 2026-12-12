
import cv2
import numpy as np
from paddleocr import PaddleOCR

from app.services.image_preprocessing import preprocess_image
from app.services.yolo_detection_service import detect_fields


# Load the OCR model only once
_ocr_engine = None


def get_ocr_engine():
    global _ocr_engine

    if _ocr_engine is None:
        _ocr_engine = PaddleOCR(
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            engine="paddle"
        )

    return _ocr_engine


def run_ocr(image: np.ndarray) -> list:
    """Run PaddleOCR on an OpenCV image."""

    ocr = get_ocr_engine()
    results = ocr.predict(image)

    extracted_fields = []

    if results:
        result = results[0]

        texts = result.get("rec_texts", [])
        scores = result.get("rec_scores", [])
        boxes = result.get("rec_boxes", [])

        for text, score, box in zip(texts, scores, boxes):

            if not str(text).strip():
                continue

            extracted_fields.append({
                "text": str(text),
                "confidence": float(score),
                "bounding_box": np.asarray(box).tolist()
            })

    return extracted_fields


def extract_crop_text(
    image: np.ndarray,
    bounding_box: list
) -> dict:
    """Enlarge a YOLO-detected region and run OCR on it."""

    height, width = image.shape[:2]

    x1, y1, x2, y2 = bounding_box

    # Add surrounding context
    x1 = max(0, x1 - 20)
    y1 = max(0, y1 - 40)
    x2 = min(width, x2 + 20)
    y2 = min(height, y2 + 40)

    crop = image[y1:y2, x1:x2]

    if crop.size == 0:
        return {
            "total_text_lines": 0,
            "extracted_text": []
        }

    crop_height, crop_width = crop.shape[:2]

    # Add enough padding for small detected regions
    pad_x = max(20, (100 - crop_width + 1) // 2)
    pad_y = max(20, (100 - crop_height + 1) // 2)

    padded = cv2.copyMakeBorder(
        crop,
        pad_y, pad_y,
        pad_x, pad_x,
        cv2.BORDER_REPLICATE
    )

    # Enlarge the crop
    scale = 2

    resized = cv2.resize(
        padded,
        None,
        fx=scale,
        fy=scale,
        interpolation=cv2.INTER_CUBIC
    )

    extracted_fields = run_ocr(resized)

    # Convert crop coordinates back to original image coordinates
    for item in extracted_fields:
        box = item["bounding_box"]

        original_box = [
            int(round(x1 + box[0] / scale - pad_x)),
            int(round(y1 + box[1] / scale - pad_y)),
            int(round(x1 + box[2] / scale - pad_x)),
            int(round(y1 + box[3] / scale - pad_y))
        ]

        # Keep coordinates inside the original image
        original_box[0] = max(0, min(width, original_box[0]))
        original_box[1] = max(0, min(height, original_box[1]))
        original_box[2] = max(0, min(width, original_box[2]))
        original_box[3] = max(0, min(height, original_box[3]))

        item["bounding_box"] = original_box

    return {
        "total_text_lines": len(extracted_fields),
        "extracted_text": extracted_fields
    }


def extract_text(image_bytes: bytes) -> dict:
    """
    Extract text using full-image PaddleOCR and
    YOLO-guided crop OCR.

    Full-image OCR remains the primary OCR output.
    YOLO crop results are stored separately.
    Manual verification is always required.
    """

    if not image_bytes:
        raise ValueError("Image is empty.")

    # Step 1: Preprocess the complete image
    processed = preprocess_image(image_bytes)

    image_array = np.frombuffer(
        processed["enhanced"],
        dtype=np.uint8
    )

    image = cv2.imdecode(
        image_array,
        cv2.IMREAD_COLOR
    )

    if image is None:
        raise ValueError("Could not decode the processed image.")

    # Step 2: Run OCR on the complete image
    full_image_text = run_ocr(image)

    # Step 3: Detect product information regions using YOLO
    yolo_result = detect_fields(image)

    # Step 4: Run OCR separately on each detected region
    detected_fields = []

    for detection in yolo_result["detections"]:

        crop_result = extract_crop_text(
            image,
            detection["bounding_box"]
        )

        detected_fields.append({
            "field_name": detection["field_name"],
            "class_id": detection["class_id"],
            "yolo_confidence": detection["confidence"],
            "bounding_box": detection["bounding_box"],
            "total_text_lines": crop_result["total_text_lines"],
            "extracted_text": crop_result["extracted_text"],
            "review_required": True
        })

    # Step 5: Return both OCR results
    return {
        "image_width": processed["width"],
        "image_height": processed["height"],

        # Existing full-image OCR output
        "total_text_lines": len(full_image_text),
        "extracted_text": full_image_text,

        # New YOLO-guided crop OCR output
        "total_detections": yolo_result["total_detections"],
        "detected_fields": detected_fields,
        "total_crop_text_lines": sum(
            field["total_text_lines"]
            for field in detected_fields
        ),

        "review_required": True
    }
