
from pathlib import Path

import numpy as np
from ultralytics import YOLO


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[3]

MODEL_PATH = (
    PROJECT_ROOT
    / "runs"
    / "detect"
    / "runs"
    / "smartpack"
    / "legal_metrology_baseline_v1-2"
    / "weights"
    / "best.pt"
)
# Load the model only once
_yolo_model = None


def get_yolo_model():
    global _yolo_model

    if _yolo_model is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"YOLO model not found: {MODEL_PATH}"
            )

        _yolo_model = YOLO(str(MODEL_PATH))

    return _yolo_model


def detect_fields(
    image: np.ndarray,
    confidence_threshold: float = 0.25
) -> dict:
    """
    Detect labelled product-information regions.

    Input:
        OpenCV image (BGR format)

    Output:
        Image dimensions and detected field regions.

    All detections require manual verification because
    the current model is still experimental.
    """

    if image is None or not isinstance(image, np.ndarray):
        raise ValueError("A valid OpenCV image is required.")

    if image.size == 0:
        raise ValueError("The input image is empty.")

    height, width = image.shape[:2]

    model = get_yolo_model()

    results = model.predict(
        source=image,
        conf=confidence_threshold,
        imgsz=640,
        device="cpu",
        verbose=False
    )

    detections = []

    if results and results[0].boxes is not None:
        result = results[0]

        for box in result.boxes:
            coordinates = box.xyxy[0].cpu().tolist()

            class_id = int(box.cls[0].item())
            confidence = float(box.conf[0].item())

            class_name = result.names[class_id]

            x1, y1, x2, y2 = [
                int(round(value)) for value in coordinates
            ]

            detections.append({
                "class_id": class_id,
                "field_name": class_name,
                "confidence": confidence,
                "bounding_box": [x1, y1, x2, y2]
            })

    return {
        "image_width": width,
        "image_height": height,
        "total_detections": len(detections),
        "detections": detections,
        "review_required": True
    }
